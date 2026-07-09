"""
Task Repository - Database operations for Task model.

WHAT:
    Repository class for task database operations.
    Handles all direct database interactions for tasks.

WHY:
    - Encapsulation: All task queries in one place
    - Organization Scope: All queries respect org boundaries
    - Performance: Optimized queries for common operations
    - Analytics: Aggregate queries for statistics

WHAT IT DOES:
    - CRUD operations (inherited from BaseRepository)
    - Filter by status, priority, agent, date range
    - Queue management (next task, pending tasks)
    - Statistics aggregation
    - Log management
"""

from datetime import datetime, timezone
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import and_, case, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models.task import Task, TaskLog, TaskLogLevel, TaskPriority, TaskStatus, TaskType
from src.repositories.base import BaseRepository


class TaskRepository(BaseRepository[Task]):
    """
    Repository for Task model database operations.
    
    Provides:
    - Standard CRUD operations (inherited)
    - Organization-scoped queries
    - Agent-scoped queries
    - Status transitions
    - Queue management
    - Statistics
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize Task repository."""
        super().__init__(Task, db)
    
    # =========================================================================
    # ORGANIZATION QUERIES
    # =========================================================================
    
    async def get_by_org(
        self,
        org_id: UUID,
        *,
        skip: int = 0,
        limit: int = 100,
        status: Optional[TaskStatus] = None,
        priority: Optional[TaskPriority] = None,
        task_type: Optional[TaskType] = None,
        agent_id: Optional[UUID] = None,
        created_by_id: Optional[UUID] = None,
        search: Optional[str] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
    ) -> Sequence[Task]:
        """
        Get tasks for an organization with filtering.
        
        Args:
            org_id: Organization ID
            skip: Pagination offset
            limit: Max results
            status: Filter by status
            priority: Filter by priority
            task_type: Filter by type
            agent_id: Filter by agent
            created_by_id: Filter by creator
            search: Search in title
            from_date: Filter created after
            to_date: Filter created before
            
        Returns:
            List of tasks
        """
        query = (
            select(Task)
            .options(selectinload(Task.agent))
            .where(Task.organization_id == org_id)
        )
        
        if status:
            query = query.where(Task.status == status)
        
        if priority:
            query = query.where(Task.priority == priority)
        
        if task_type:
            query = query.where(Task.task_type == task_type)
        
        if agent_id:
            query = query.where(Task.agent_id == agent_id)
        
        if created_by_id:
            query = query.where(Task.created_by_id == created_by_id)
        
        if search:
            query = query.where(Task.title.ilike(f"%{search}%"))
        
        if from_date:
            query = query.where(Task.created_at >= from_date)
        
        if to_date:
            query = query.where(Task.created_at <= to_date)
        
        query = query.order_by(Task.created_at.desc()).offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def count_by_org(
        self,
        org_id: UUID,
        *,
        status: Optional[TaskStatus] = None,
        priority: Optional[TaskPriority] = None,
        task_type: Optional[TaskType] = None,
        agent_id: Optional[UUID] = None,
        created_by_id: Optional[UUID] = None,
        search: Optional[str] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
    ) -> int:
        """
        Count tasks for an organization with filtering.
        
        Args match get_by_org.
        """
        query = select(func.count()).select_from(Task).where(
            Task.organization_id == org_id
        )
        
        if status:
            query = query.where(Task.status == status)
        
        if priority:
            query = query.where(Task.priority == priority)
        
        if task_type:
            query = query.where(Task.task_type == task_type)
        
        if agent_id:
            query = query.where(Task.agent_id == agent_id)
        
        if created_by_id:
            query = query.where(Task.created_by_id == created_by_id)
        
        if search:
            query = query.where(Task.title.ilike(f"%{search}%"))
        
        if from_date:
            query = query.where(Task.created_at >= from_date)
        
        if to_date:
            query = query.where(Task.created_at <= to_date)
        
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    # =========================================================================
    # AGENT QUERIES
    # =========================================================================
    
    async def get_by_agent(
        self,
        agent_id: UUID,
        *,
        skip: int = 0,
        limit: int = 100,
        status: Optional[TaskStatus] = None,
    ) -> Sequence[Task]:
        """
        Get tasks for a specific agent.
        
        Args:
            agent_id: Agent ID
            skip: Pagination offset
            limit: Max results
            status: Filter by status
            
        Returns:
            List of tasks
        """
        query = select(Task).where(Task.agent_id == agent_id)
        
        if status:
            query = query.where(Task.status == status)
        
        query = query.order_by(Task.created_at.desc()).offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_running_task(
        self,
        agent_id: UUID,
    ) -> Optional[Task]:
        """
        Get currently running task for an agent.
        
        Args:
            agent_id: Agent ID
            
        Returns:
            Running task if exists
        """
        query = select(Task).where(
            Task.agent_id == agent_id,
            Task.status.in_([TaskStatus.RUNNING, TaskStatus.WAITING_APPROVAL]),
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    # =========================================================================
    # QUEUE MANAGEMENT
    # =========================================================================
    
    async def get_next_pending(
        self,
        agent_id: UUID,
    ) -> Optional[Task]:
        """
        Get next pending task for an agent (by priority then age).
        
        Args:
            agent_id: Agent ID
            
        Returns:
            Next task to process
        """
        # Priority order: CRITICAL > HIGH > MEDIUM > LOW
        priority_order = case(
            (Task.priority == TaskPriority.CRITICAL, 1),
            (Task.priority == TaskPriority.HIGH, 2),
            (Task.priority == TaskPriority.MEDIUM, 3),
            (Task.priority == TaskPriority.LOW, 4),
            else_=5,
        )
        
        query = (
            select(Task)
            .where(
                Task.agent_id == agent_id,
                Task.status == TaskStatus.QUEUED,
                or_(
                    Task.scheduled_at.is_(None),
                    Task.scheduled_at <= datetime.now(timezone.utc),
                ),
            )
            .order_by(priority_order, Task.created_at)
            .limit(1)
        )
        
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_pending_count(
        self,
        agent_id: UUID,
    ) -> int:
        """
        Count pending tasks for an agent.
        
        Args:
            agent_id: Agent ID
            
        Returns:
            Number of pending tasks
        """
        query = select(func.count()).select_from(Task).where(
            Task.agent_id == agent_id,
            Task.status.in_([TaskStatus.PENDING, TaskStatus.QUEUED]),
        )
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    # =========================================================================
    # STATUS TRANSITIONS
    # =========================================================================
    
    async def queue_task(
        self,
        task_id: UUID,
    ) -> Optional[Task]:
        """
        Move task from PENDING to QUEUED.
        
        Args:
            task_id: Task ID
            
        Returns:
            Updated task
        """
        task = await self.get(task_id)
        if not task or task.status != TaskStatus.PENDING:
            return None
        
        task.status = TaskStatus.QUEUED
        task.queued_at = datetime.now(timezone.utc)
        await self.db.commit()
        await self.db.refresh(task)
        return task
    
    async def start_task(
        self,
        task_id: UUID,
        thread_id: Optional[str] = None,
    ) -> Optional[Task]:
        """
        Move task to RUNNING status.
        
        Args:
            task_id: Task ID
            thread_id: LangGraph thread ID
            
        Returns:
            Updated task
        """
        task = await self.get(task_id)
        if not task or task.status not in (TaskStatus.PENDING, TaskStatus.QUEUED):
            return None
        
        task.status = TaskStatus.RUNNING
        task.started_at = datetime.now(timezone.utc)
        if thread_id:
            task.thread_id = thread_id
        
        await self.db.commit()
        await self.db.refresh(task)
        return task
    
    async def complete_task(
        self,
        task_id: UUID,
        output_data: Optional[dict] = None,
        tokens_used: int = 0,
        cost_usd: float = 0.0,
    ) -> Optional[Task]:
        """
        Mark task as completed.
        
        Args:
            task_id: Task ID
            output_data: Task result
            tokens_used: LLM tokens consumed
            cost_usd: Estimated cost
            
        Returns:
            Updated task
        """
        task = await self.get(task_id)
        if not task:
            return None
        
        task.status = TaskStatus.COMPLETED
        task.completed_at = datetime.now(timezone.utc)
        if output_data:
            task.output_data = output_data
        task.tokens_used = tokens_used
        task.cost_usd = cost_usd
        
        await self.db.commit()
        await self.db.refresh(task)
        return task
    
    async def fail_task(
        self,
        task_id: UUID,
        error_message: str,
        error_details: Optional[dict] = None,
    ) -> Optional[Task]:
        """
        Mark task as failed.
        
        Args:
            task_id: Task ID
            error_message: Error message
            error_details: Additional error info
            
        Returns:
            Updated task
        """
        task = await self.get(task_id)
        if not task:
            return None
        
        task.status = TaskStatus.FAILED
        task.completed_at = datetime.now(timezone.utc)
        task.error_message = error_message
        task.error_details = error_details
        task.retries += 1
        
        await self.db.commit()
        await self.db.refresh(task)
        return task
    
    async def cancel_task(
        self,
        task_id: UUID,
        reason: Optional[str] = None,
    ) -> Optional[Task]:
        """
        Cancel a task.
        
        Args:
            task_id: Task ID
            reason: Cancellation reason
            
        Returns:
            Updated task
        """
        task = await self.get(task_id)
        if not task or task.status in (TaskStatus.COMPLETED, TaskStatus.CANCELLED):
            return None
        
        task.status = TaskStatus.CANCELLED
        task.completed_at = datetime.now(timezone.utc)
        if reason:
            task.error_message = f"Cancelled: {reason}"
        
        await self.db.commit()
        await self.db.refresh(task)
        return task
    
    async def set_waiting_approval(
        self,
        task_id: UUID,
        checkpoint_id: str,
        current_step: str,
    ) -> Optional[Task]:
        """
        Mark task as waiting for human approval.
        
        Args:
            task_id: Task ID
            checkpoint_id: LangGraph checkpoint
            current_step: Current graph step
            
        Returns:
            Updated task
        """
        task = await self.get(task_id)
        if not task:
            return None
        
        task.status = TaskStatus.WAITING_APPROVAL
        task.checkpoint_id = checkpoint_id
        task.current_step = current_step
        
        await self.db.commit()
        await self.db.refresh(task)
        return task
    
    # =========================================================================
    # STATISTICS
    # =========================================================================
    
    async def get_stats(
        self,
        org_id: UUID,
        agent_id: Optional[UUID] = None,
    ) -> dict:
        """
        Get task statistics.
        
        Args:
            org_id: Organization ID
            agent_id: Optional agent filter
            
        Returns:
            Statistics dictionary
        """
        base_filter = [Task.organization_id == org_id]
        if agent_id:
            base_filter.append(Task.agent_id == agent_id)
        
        # Count by status
        status_query = (
            select(Task.status, func.count())
            .where(*base_filter)
            .group_by(Task.status)
        )
        status_result = await self.db.execute(status_query)
        status_counts = dict(status_result.all())
        
        # Average duration for completed tasks
        duration_query = (
            select(func.avg(
                func.extract('epoch', Task.completed_at - Task.started_at)
            ))
            .where(
                *base_filter,
                Task.status == TaskStatus.COMPLETED,
                Task.started_at.is_not(None),
                Task.completed_at.is_not(None),
            )
        )
        duration_result = await self.db.execute(duration_query)
        avg_duration = duration_result.scalar()
        
        # Total tokens and cost
        totals_query = (
            select(
                func.sum(Task.tokens_used),
                func.sum(Task.cost_usd),
            )
            .where(*base_filter)
        )
        totals_result = await self.db.execute(totals_query)
        tokens, cost = totals_result.one()
        
        total = sum(status_counts.values())
        completed = status_counts.get(TaskStatus.COMPLETED, 0)
        failed = status_counts.get(TaskStatus.FAILED, 0)
        
        return {
            "total": total,
            "pending": status_counts.get(TaskStatus.PENDING, 0),
            "queued": status_counts.get(TaskStatus.QUEUED, 0),
            "running": status_counts.get(TaskStatus.RUNNING, 0),
            "waiting_approval": status_counts.get(TaskStatus.WAITING_APPROVAL, 0),
            "completed": completed,
            "failed": failed,
            "cancelled": status_counts.get(TaskStatus.CANCELLED, 0),
            "success_rate": (completed / (completed + failed) * 100) if (completed + failed) > 0 else 0,
            "avg_duration_seconds": float(avg_duration) if avg_duration else None,
            "total_tokens": tokens or 0,
            "total_cost_usd": float(cost or 0),
        }


class TaskLogRepository(BaseRepository[TaskLog]):
    """
    Repository for TaskLog model.
    
    Handles execution logs for tasks.
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize TaskLog repository."""
        super().__init__(TaskLog, db)
    
    async def get_by_task(
        self,
        task_id: UUID,
        *,
        skip: int = 0,
        limit: int = 100,
        level: Optional[TaskLogLevel] = None,
    ) -> Sequence[TaskLog]:
        """
        Get logs for a task.
        
        Args:
            task_id: Task ID
            skip: Pagination offset
            limit: Max results
            level: Filter by log level
            
        Returns:
            List of logs
        """
        query = select(TaskLog).where(TaskLog.task_id == task_id)
        
        if level:
            query = query.where(TaskLog.level == level)
        
        query = query.order_by(TaskLog.created_at).offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def count_by_task(
        self,
        task_id: UUID,
        level: Optional[TaskLogLevel] = None,
    ) -> int:
        """Count logs for a task."""
        query = select(func.count()).select_from(TaskLog).where(
            TaskLog.task_id == task_id
        )
        
        if level:
            query = query.where(TaskLog.level == level)
        
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    async def add_log(
        self,
        task_id: UUID,
        message: str,
        level: TaskLogLevel = TaskLogLevel.INFO,
        step: Optional[str] = None,
        data: Optional[dict] = None,
    ) -> TaskLog:
        """
        Add a log entry.
        
        Args:
            task_id: Task ID
            message: Log message
            level: Log level
            step: Graph step name
            data: Structured data
            
        Returns:
            Created log entry
        """
        log = TaskLog(
            task_id=task_id,
            level=level,
            message=message,
            step=step,
            data=data,
        )
        
        self.db.add(log)
        await self.db.commit()
        await self.db.refresh(log)
        return log
