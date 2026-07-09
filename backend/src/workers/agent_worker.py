"""
Agent Worker - Background task processing for agent execution.

WHAT:
    Worker functions that run agent tasks asynchronously
    via ARQ (Redis-based task queue).

WHY:
    - Non-blocking: API returns immediately
    - Reliable: Tasks survive server restarts
    - Scalable: Multiple workers can process tasks
    - Recoverable: Failed tasks can be retried

WHAT IT DOES:
    - Picks up tasks from Redis queue
    - Runs agent orchestrator
    - Updates task status in database
    - Handles errors and retries
"""

from typing import Optional, Any
from datetime import datetime
import structlog

from arq import ArqRedis
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import get_settings
from src.config.database import async_session_factory
from src.agents import AgentOrchestrator, ExecutionStatus, state_to_dict
from src.models import TaskStatus

logger = structlog.get_logger()
settings = get_settings()


async def run_agent_task(
    ctx: dict,
    task_id: str,
    agent_id: str,
    org_id: str,
    task_input: dict[str, Any],
    task_type: str = "manual",
) -> dict:
    """
    Worker function to run an agent task.
    
    This is called by ARQ when a task is dequeued.
    
    Args:
        ctx: ARQ context (contains redis connection)
        task_id: Task to execute
        agent_id: Agent configuration to use
        org_id: Organization context
        task_input: Input data for the task
        task_type: How task was triggered
        
    Returns:
        Task result dict
    """
    logger.info(
        "Worker starting task",
        task_id=task_id,
        agent_id=agent_id,
    )
    
    async with async_session_factory() as db:
        try:
            # Update task status to running
            await _update_task_status(
                db, task_id, TaskStatus.RUNNING,
                started_at=datetime.utcnow()
            )
            
            # Create orchestrator and run
            orchestrator = AgentOrchestrator(db)
            result = await orchestrator.run_task(
                task_id=task_id,
                agent_id=agent_id,
                org_id=org_id,
                task_input=task_input,
                task_type=task_type,
            )
            
            # Map agent status to task status
            status = result.get("status")
            if status == ExecutionStatus.COMPLETED:
                task_status = TaskStatus.COMPLETED
            elif status == ExecutionStatus.WAITING_APPROVAL:
                task_status = TaskStatus.WAITING_APPROVAL
            elif status == ExecutionStatus.FAILED:
                task_status = TaskStatus.FAILED
            else:
                task_status = TaskStatus.FAILED
            
            # Update task with result
            await _update_task_status(
                db, task_id, task_status,
                output=result.get("final_output"),
                error=result.get("error"),
                tokens_used=result.get("tokens_used", 0),
                completed_at=datetime.utcnow() if status != ExecutionStatus.WAITING_APPROVAL else None,
            )
            
            logger.info(
                "Worker completed task",
                task_id=task_id,
                status=task_status.value,
            )
            
            return state_to_dict(result)
            
        except Exception as e:
            logger.error(
                "Worker task failed",
                task_id=task_id,
                error=str(e),
            )
            
            # Update task as failed
            await _update_task_status(
                db, task_id, TaskStatus.FAILED,
                error=str(e),
            )
            
            raise


async def resume_agent_task(
    ctx: dict,
    task_id: str,
    agent_id: str,
    approval_decision: str,
    approval_feedback: Optional[str] = None,
) -> dict:
    """
    Worker function to resume a paused agent task.
    
    Called when a user approves/rejects an action.
    
    Args:
        ctx: ARQ context
        task_id: Task to resume
        agent_id: Agent configuration
        approval_decision: "approve", "reject", or "modify"
        approval_feedback: User's feedback
        
    Returns:
        Task result dict
    """
    logger.info(
        "Worker resuming task",
        task_id=task_id,
        decision=approval_decision,
    )
    
    async with async_session_factory() as db:
        try:
            # Update task status back to running
            await _update_task_status(db, task_id, TaskStatus.RUNNING)
            
            # Build approval response
            approval_response = {
                "approved": approval_decision == "approve",
                "decision": approval_decision,
                "feedback": approval_feedback,
                "modified_data": None,
            }
            
            # Resume execution
            orchestrator = AgentOrchestrator(db)
            result = await orchestrator.resume_task(
                task_id=task_id,
                agent_id=agent_id,
                approval_response=approval_response,
            )
            
            # Update task status
            status = result.get("status")
            if status == ExecutionStatus.COMPLETED:
                task_status = TaskStatus.COMPLETED
            elif status == ExecutionStatus.WAITING_APPROVAL:
                task_status = TaskStatus.WAITING_APPROVAL
            else:
                task_status = TaskStatus.FAILED
            
            await _update_task_status(
                db, task_id, task_status,
                output=result.get("final_output"),
                error=result.get("error"),
                completed_at=datetime.utcnow() if status == ExecutionStatus.COMPLETED else None,
            )
            
            return state_to_dict(result)
            
        except Exception as e:
            logger.error(
                "Worker resume failed",
                task_id=task_id,
                error=str(e),
            )
            
            await _update_task_status(
                db, task_id, TaskStatus.FAILED,
                error=str(e),
            )
            
            raise


async def _update_task_status(
    db: AsyncSession,
    task_id: str,
    status: TaskStatus,
    started_at: Optional[datetime] = None,
    completed_at: Optional[datetime] = None,
    output: Optional[dict] = None,
    error: Optional[str] = None,
    tokens_used: int = 0,
) -> None:
    """
    Update task status in the database.
    
    Args:
        db: Database session
        task_id: Task to update
        status: New status
        started_at: When task started
        completed_at: When task completed
        output: Task output
        error: Error message if failed
        tokens_used: LLM tokens consumed
    """
    from src.repositories import TaskRepository
    
    repo = TaskRepository(db)
    
    update_data = {"status": status}
    
    if started_at:
        update_data["started_at"] = started_at
    if completed_at:
        update_data["completed_at"] = completed_at
    if output is not None:
        update_data["output_data"] = output
    if error:
        update_data["error_message"] = error
    if tokens_used:
        update_data["tokens_used"] = tokens_used
    
    await repo.update_by_id(task_id, update_data)
    await db.commit()


# ARQ Worker Settings
class WorkerSettings:
    """ARQ Worker configuration."""
    
    functions = [run_agent_task, resume_agent_task]
    
    @staticmethod
    async def on_startup(ctx):
        """Called when worker starts."""
        logger.info("Agent worker starting")
    
    @staticmethod
    async def on_shutdown(ctx):
        """Called when worker stops."""
        logger.info("Agent worker stopping")
    
    # Redis connection
    redis_settings = None  # Will be set from settings
    
    # Job settings
    max_jobs = 10
    job_timeout = 600  # 10 minutes default
    keep_result = 3600  # Keep results for 1 hour
