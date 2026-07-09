"""
Task Service - Business logic for task management.

WHAT:
    Service class containing all task business logic.
    Handles task CRUD, lifecycle, and execution control.

WHY:
    - Work Tracking: Tasks are the unit of agent work
    - Lifecycle Management: Handle create, cancel, retry
    - Statistics: Gather task metrics
    - Integration: Connect with agent execution

WHAT IT DOES:
    - create_task(): Create new task for an agent
    - cancel_task(): Cancel a pending/running task
    - retry_task(): Retry a failed task
    - get_stats(): Get task statistics
"""

import structlog
from datetime import datetime, timezone
from typing import Optional, Sequence, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import (
    BadRequestException,
    ForbiddenException,
    NotFoundException,
)
from src.models.agent import AgentStatus
from src.models.task import Task, TaskLog, TaskLogLevel, TaskPriority, TaskStatus, TaskType
from src.models.user import User
from src.repositories.agent import AgentRepository
from src.repositories.organization import MembershipRepository
from src.repositories.task import TaskLogRepository, TaskRepository
from src.schemas.task import TaskCreate, TaskUpdate
from src.services.base import BaseService

logger = structlog.get_logger()


class TaskService(BaseService[Task, TaskRepository]):
    """
    Service for task management operations.
    
    Handles:
    - Task CRUD with organization scoping
    - Lifecycle management (queue, cancel, retry)
    - Statistics and metrics
    - Log management
    """
    
    def __init__(self, db: AsyncSession):
        """
        Initialize task service.
        
        Args:
            db: Async database session
        """
        super().__init__(TaskRepository(db))
        self.task_repo = self.repository
        self.log_repo = TaskLogRepository(db)
        self.agent_repo = AgentRepository(db)
        self.membership_repo = MembershipRepository(db)
    
    # =========================================================================
    # TASK CRUD
    # =========================================================================
    
    async def create_task(
        self,
        org_id: UUID,
        data: TaskCreate,
        user: Optional[User] = None,
    ) -> Task:
        """
        Create a new task.
        
        Flow:
        1. Validate user membership (if user provided)
        2. Validate agent exists and belongs to org
        3. Create task
        4. Queue task if immediate
        
        Args:
            org_id: Organization ID
            data: Task creation data
            user: User creating task (null for automated)
            
        Returns:
            Created task
            
        Raises:
            ForbiddenException: If user is not member
            NotFoundException: If agent not found
            BadRequestException: If agent is disabled
        """
        # Validate membership
        if user and not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        # Validate agent
        agent = await self.agent_repo.get(data.agent_id)
        if not agent or agent.deleted_at:
            raise NotFoundException(resource="Agent", resource_id=str(data.agent_id))
        
        if agent.organization_id != org_id:
            raise NotFoundException(resource="Agent", resource_id=str(data.agent_id))
        
        if agent.status == AgentStatus.DISABLED:
            raise BadRequestException("Cannot create task for a disabled agent")
        
        # Create task
        task = await self.task_repo.create({
            "title": data.title,
            "description": data.description,
            "task_type": data.task_type,
            "priority": data.priority,
            "input_data": data.input_data,
            "max_retries": data.max_retries,
            "timeout_seconds": data.timeout_seconds,
            "scheduled_at": data.scheduled_at,
            "metadata_": data.metadata,
            "organization_id": org_id,
            "agent_id": data.agent_id,
            "created_by_id": user.id if user else None,
        })
        
        # Queue immediately if no schedule
        if not data.scheduled_at:
            task = await self.task_repo.queue_task(task.id)
        
        # Add initial log
        await self.log_repo.add_log(
            task.id,
            f"Task created: {task.title}",
            level=TaskLogLevel.INFO,
        )
        
        logger.info(
            "task_created",
            task_id=str(task.id),
            agent_id=str(data.agent_id),
            org_id=str(org_id),
            created_by=str(user.id) if user else "system",
        )
        
        return task
    
    async def get_task(
        self,
        task_id: UUID,
        org_id: UUID,
        user: Optional[User] = None,
    ) -> Optional[Task]:
        """
        Get task by ID with org validation.
        
        Args:
            task_id: Task ID
            org_id: Organization ID
            user: Optional user for access check
            
        Returns:
            Task if found and accessible
        """
        task = await self.task_repo.get(task_id)
        
        if not task:
            return None
        
        # Verify org ownership
        if task.organization_id != org_id:
            return None
        
        # Verify user membership
        if user and not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        return task
    
    async def update_task(
        self,
        task_id: UUID,
        org_id: UUID,
        data: TaskUpdate,
        user: User,
    ) -> Optional[Task]:
        """
        Update task (limited fields).
        
        Only allows updating title, description, priority, metadata
        for pending/queued tasks.
        
        Args:
            task_id: Task ID
            org_id: Organization ID
            data: Update data
            user: User making update
            
        Returns:
            Updated task
        """
        task = await self.get_task(task_id, org_id, user)
        if not task:
            return None
        
        # Only allow updates for pending/queued tasks
        if task.status not in (TaskStatus.PENDING, TaskStatus.QUEUED):
            raise BadRequestException("Can only update pending or queued tasks")
        
        update_data = {}
        if data.title is not None:
            update_data["title"] = data.title
        if data.description is not None:
            update_data["description"] = data.description
        if data.priority is not None:
            update_data["priority"] = data.priority
        if data.metadata is not None:
            update_data["metadata_"] = data.metadata
        
        if not update_data:
            return task
        
        return await self.task_repo.update(db_obj=task, obj_in=update_data)
    
    # =========================================================================
    # LISTING
    # =========================================================================
    
    async def list_tasks(
        self,
        org_id: UUID,
        user: User,
        *,
        page: int = 1,
        page_size: int = 20,
        status: Optional[TaskStatus] = None,
        priority: Optional[TaskPriority] = None,
        task_type: Optional[TaskType] = None,
        agent_id: Optional[UUID] = None,
        created_by_id: Optional[UUID] = None,
        search: Optional[str] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
    ) -> Tuple[Sequence[Task], int]:
        """
        List tasks for an organization.
        
        Args:
            org_id: Organization ID
            user: User requesting
            + filtering options
            
        Returns:
            Tuple of (tasks, total count)
        """
        # Verify membership
        if not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        skip = (page - 1) * page_size
        
        tasks = await self.task_repo.get_by_org(
            org_id,
            skip=skip,
            limit=page_size,
            status=status,
            priority=priority,
            task_type=task_type,
            agent_id=agent_id,
            created_by_id=created_by_id,
            search=search,
            from_date=from_date,
            to_date=to_date,
        )
        
        total = await self.task_repo.count_by_org(
            org_id,
            status=status,
            priority=priority,
            task_type=task_type,
            agent_id=agent_id,
            created_by_id=created_by_id,
            search=search,
            from_date=from_date,
            to_date=to_date,
        )
        
        return tasks, total
    
    async def list_agent_tasks(
        self,
        agent_id: UUID,
        org_id: UUID,
        user: User,
        *,
        page: int = 1,
        page_size: int = 20,
        status: Optional[TaskStatus] = None,
    ) -> Tuple[Sequence[Task], int]:
        """
        List tasks for a specific agent.
        
        Args:
            agent_id: Agent ID
            org_id: Organization ID
            user: User requesting
            page: Page number
            page_size: Items per page
            status: Filter by status
            
        Returns:
            Tuple of (tasks, total count)
        """
        # Verify membership
        if not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        # Verify agent belongs to org
        agent = await self.agent_repo.get(agent_id)
        if not agent or agent.organization_id != org_id:
            raise NotFoundException(resource="Agent", resource_id=str(agent_id))
        
        skip = (page - 1) * page_size
        
        tasks = await self.task_repo.get_by_agent(
            agent_id,
            skip=skip,
            limit=page_size,
            status=status,
        )
        
        total = await self.task_repo.count_by_org(
            org_id,
            agent_id=agent_id,
            status=status,
        )
        
        return tasks, total
    
    # =========================================================================
    # LIFECYCLE MANAGEMENT
    # =========================================================================
    
    async def cancel_task(
        self,
        task_id: UUID,
        org_id: UUID,
        user: User,
        reason: Optional[str] = None,
    ) -> Optional[Task]:
        """
        Cancel a task.
        
        Args:
            task_id: Task ID
            org_id: Organization ID
            user: User cancelling
            reason: Cancellation reason
            
        Returns:
            Cancelled task
        """
        task = await self.get_task(task_id, org_id, user)
        if not task:
            return None
        
        if task.status in (TaskStatus.COMPLETED, TaskStatus.CANCELLED):
            raise BadRequestException(f"Task is already {task.status.value}")
        
        cancelled = await self.task_repo.cancel_task(task_id, reason)
        
        if cancelled:
            await self.log_repo.add_log(
                task_id,
                f"Task cancelled by user: {reason or 'No reason provided'}",
                level=TaskLogLevel.WARNING,
            )
            
            logger.info(
                "task_cancelled",
                task_id=str(task_id),
                cancelled_by=str(user.id),
                reason=reason,
            )
        
        return cancelled
    
    async def retry_task(
        self,
        task_id: UUID,
        org_id: UUID,
        user: User,
        reset_retries: bool = False,
        new_input: Optional[dict] = None,
    ) -> Optional[Task]:
        """
        Retry a failed task.
        
        Args:
            task_id: Task ID
            org_id: Organization ID
            user: User retrying
            reset_retries: Reset retry counter
            new_input: Optional new input data
            
        Returns:
            Retried task (back to queued)
        """
        task = await self.get_task(task_id, org_id, user)
        if not task:
            return None
        
        if task.status != TaskStatus.FAILED:
            raise BadRequestException("Can only retry failed tasks")
        
        if not task.can_retry and not reset_retries:
            raise BadRequestException(
                f"Task has exceeded max retries ({task.max_retries}). "
                "Set reset_retries=true to retry anyway."
            )
        
        # Update task
        update_data = {
            "status": TaskStatus.QUEUED,
            "queued_at": datetime.now(timezone.utc),
            "error_message": None,
            "error_details": None,
        }
        
        if reset_retries:
            update_data["retries"] = 0
        
        if new_input:
            update_data["input_data"] = new_input
        
        retried = await self.task_repo.update(db_obj=task, obj_in=update_data)
        
        await self.log_repo.add_log(
            task_id,
            f"Task retried by user (retry #{task.retries + 1})",
            level=TaskLogLevel.INFO,
        )
        
        logger.info(
            "task_retried",
            task_id=str(task_id),
            retried_by=str(user.id),
            retry_count=task.retries,
        )
        
        return retried
    
    async def execute_task(
        self,
        task_id: UUID,
        org_id: UUID,
        user: User,
        sync_mode: bool = True,  # Run synchronously for testing
    ) -> Optional[Task]:
        """
        Execute a task with its assigned agent.
        
        Args:
            task_id: Task ID
            org_id: Organization ID
            user: User triggering execution
            sync_mode: If True, run inline (for testing). If False, queue to worker.
            
        Returns:
            Task with updated status
            
        Raises:
            BadRequestException: If task is not in queued status
        """
        task = await self.get_task(task_id, org_id, user)
        if not task:
            return None
        
        # Only queued tasks can be executed
        if task.status != TaskStatus.QUEUED:
            raise BadRequestException(
                f"Cannot execute task with status '{task.status.value}'. "
                "Task must be in 'queued' status."
            )
        
        # Get agent for context
        agent = await self.agent_repo.get(task.agent_id)
        if not agent:
            raise NotFoundException(resource="Agent", resource_id=str(task.agent_id))
        
        if agent.status == AgentStatus.DISABLED:
            raise BadRequestException("Cannot execute task: agent is disabled")
        
        # Prepare task input for agent
        task_input = {
            "title": task.title,
            "description": task.description,
            "input_data": task.input_data or {},
            "task_type": task.task_type.value,
            "priority": task.priority.value,
        }
        
        # Update task status to running
        task = await self.task_repo.update(
            db_obj=task,
            obj_in={
                "status": TaskStatus.RUNNING,
                "started_at": datetime.now(timezone.utc),
            }
        )
        
        await self.log_repo.add_log(
            task_id,
            f"Task execution started by {user.email}",
            level=TaskLogLevel.INFO,
        )
        
        logger.info(
            "task_execution_started",
            task_id=str(task_id),
            agent_id=str(agent.id),
            triggered_by=str(user.id),
        )
        
        if sync_mode:
            # Run synchronously (inline) for testing
            try:
                from src.agents import AgentOrchestrator, ExecutionStatus
                
                orchestrator = AgentOrchestrator(self.task_repo.db)
                result = await orchestrator.run_task(
                    task_id=str(task.id),
                    agent_id=str(agent.id),
                    org_id=str(org_id),
                    task_input=task_input,
                    task_type=task.task_type.value,
                )
                
                # Map agent status to task status
                status = result.get("status")
                if status == ExecutionStatus.COMPLETED:
                    task_status = TaskStatus.COMPLETED
                elif status == ExecutionStatus.WAITING_APPROVAL:
                    task_status = TaskStatus.WAITING_APPROVAL
                else:
                    task_status = TaskStatus.FAILED
                
                # Update task with result
                task = await self.task_repo.update(
                    db_obj=task,
                    obj_in={
                        "status": task_status,
                        "output_data": result.get("final_output"),
                        "error_message": result.get("error"),
                        "tokens_used": result.get("tokens_used", 0),
                        "completed_at": datetime.now(timezone.utc) if status != ExecutionStatus.WAITING_APPROVAL else None,
                        "thread_id": str(task.id),  # LangGraph thread ID
                        "current_step": result.get("current_step"),
                    }
                )
                
                await self.log_repo.add_log(
                    task_id,
                    f"Task completed with status: {task_status.value}",
                    level=TaskLogLevel.INFO if task_status == TaskStatus.COMPLETED else TaskLogLevel.WARNING,
                )
                
                logger.info(
                    "task_execution_completed",
                    task_id=str(task_id),
                    status=task_status.value,
                    tokens_used=result.get("tokens_used", 0),
                )
                
            except Exception as e:
                logger.error(
                    "Task execution failed",
                    task_id=str(task_id),
                    error=str(e),
                )
                
                task = await self.task_repo.update(
                    db_obj=task,
                    obj_in={
                        "status": TaskStatus.FAILED,
                        "error_message": str(e),
                        "completed_at": datetime.now(timezone.utc),
                    }
                )
                
                await self.log_repo.add_log(
                    task_id,
                    f"Task failed: {str(e)}",
                    level=TaskLogLevel.ERROR,
                )
        else:
            # Queue for background execution via ARQ
            from arq import create_pool
            from arq.connections import RedisSettings
            from src.config.settings import get_settings
            
            settings = get_settings()
            
            # Parse Redis URL for ARQ
            redis_url = settings.redis_url
            host = "localhost"
            port = 6379
            database = 0
            
            if redis_url.startswith("redis://"):
                parts = redis_url[8:].split("/")
                host_port = parts[0]
                if ":" in host_port:
                    host, port_str = host_port.split(":")
                    port = int(port_str)
                if len(parts) > 1:
                    database = int(parts[1])
            
            try:
                redis = await create_pool(
                    RedisSettings(host=host, port=port, database=database)
                )
                
                await redis.enqueue_job(
                    "run_agent_task",
                    str(task.id),
                    str(agent.id),
                    str(org_id),
                    task_input,
                    task.task_type.value,
                )
                
                await redis.close()
                
            except Exception as e:
                logger.error(
                    "Failed to queue task for execution",
                    task_id=str(task_id),
                    error=str(e),
                )
                raise BadRequestException(f"Failed to queue task: {str(e)}")
        
        return task
    
    # =========================================================================
    # LOGS
    # =========================================================================
    
    async def get_logs(
        self,
        task_id: UUID,
        org_id: UUID,
        user: User,
        *,
        page: int = 1,
        page_size: int = 100,
        level: Optional[TaskLogLevel] = None,
    ) -> Tuple[Sequence[TaskLog], int]:
        """
        Get execution logs for a task.
        
        Args:
            task_id: Task ID
            org_id: Organization ID
            user: User requesting
            page: Page number
            page_size: Items per page
            level: Filter by log level
            
        Returns:
            Tuple of (logs, total count)
        """
        task = await self.get_task(task_id, org_id, user)
        if not task:
            raise NotFoundException(resource="Task", resource_id=str(task_id))
        
        skip = (page - 1) * page_size
        
        logs = await self.log_repo.get_by_task(
            task_id,
            skip=skip,
            limit=page_size,
            level=level,
        )
        
        total = await self.log_repo.count_by_task(task_id, level=level)
        
        return logs, total
    
    # =========================================================================
    # STATISTICS
    # =========================================================================
    
    async def get_stats(
        self,
        org_id: UUID,
        user: User,
        agent_id: Optional[UUID] = None,
    ) -> dict:
        """
        Get task statistics.
        
        Args:
            org_id: Organization ID
            user: User requesting
            agent_id: Optional agent filter
            
        Returns:
            Statistics dictionary
        """
        # Verify membership
        if not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        return await self.task_repo.get_stats(org_id, agent_id)
