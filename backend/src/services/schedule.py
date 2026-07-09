"""
Schedule Service - Business logic for schedule management.

WHAT:
    Service class containing all schedule business logic.
    Handles schedule CRUD, execution, and run history.

WHY:
    - Automation: Enable recurring agent tasks
    - Reliability: Ensure schedules run correctly
    - Control: Enable/disable/pause schedules
    - Monitoring: Track run history and success rates

WHAT IT DOES:
    - create_schedule(): Create with cron validation
    - update_schedule(): Update with next_run recalculation
    - trigger(): Manually trigger a schedule
    - enable/disable/pause(): Control schedule state
    - get_history(): Get run history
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
from src.models.schedule import Schedule, ScheduleRun, ScheduleStatus, ScheduleRunStatus
from src.models.task import TaskStatus, TaskType, TaskPriority
from src.models.user import User
from src.repositories.schedule import ScheduleRepository, ScheduleRunRepository
from src.repositories.organization import MembershipRepository
from src.repositories.agent import AgentRepository
from src.repositories.task import TaskRepository
from src.schemas.schedule import ScheduleCreate, ScheduleUpdate
from src.services.base import BaseService

logger = structlog.get_logger()


class ScheduleService(BaseService[Schedule, ScheduleRepository]):
    """
    Service for schedule management operations.
    
    Handles:
    - Schedule CRUD with organization scoping
    - Cron expression validation
    - Manual triggering
    - Run history tracking
    """
    
    def __init__(self, db: AsyncSession):
        """
        Initialize schedule service.
        
        Args:
            db: Async database session
        """
        super().__init__(ScheduleRepository(db))
        self.schedule_repo = self.repository
        self.run_repo = ScheduleRunRepository(db)
        self.agent_repo = AgentRepository(db)
        self.task_repo = TaskRepository(db)
        self.membership_repo = MembershipRepository(db)
    
    # =========================================================================
    # SCHEDULE CRUD
    # =========================================================================
    
    async def create_schedule(
        self,
        org_id: UUID,
        data: ScheduleCreate,
        user: User,
    ) -> Schedule:
        """
        Create a new schedule.
        
        Flow:
        1. Validate user membership
        2. Validate agent exists and belongs to org
        3. Create schedule with calculated next_run
        
        Args:
            org_id: Organization ID
            data: Schedule creation data
            user: User creating the schedule
            
        Returns:
            Created schedule
            
        Raises:
            ForbiddenException: If user is not member
            NotFoundException: If agent not found
        """
        # Validate membership
        if not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        # Validate agent
        agent = await self.agent_repo.get(data.agent_id)
        if not agent or agent.deleted_at or agent.organization_id != org_id:
            raise NotFoundException(resource="Agent", resource_id=str(data.agent_id))
        
        # Calculate first next_run
        next_run = self.schedule_repo.calculate_next_run(
            data.cron_expression,
            data.timezone,
        )
        
        # Check start_date
        if data.start_date and next_run < data.start_date:
            next_run = self.schedule_repo.calculate_next_run(
                data.cron_expression,
                data.timezone,
                data.start_date,
            )
        
        # Create schedule
        schedule = await self.schedule_repo.create({
            "name": data.name,
            "description": data.description,
            "cron_expression": data.cron_expression,
            "timezone": data.timezone,
            "start_date": data.start_date,
            "end_date": data.end_date,
            "task_title_template": data.task_title_template,
            "task_description": data.task_description,
            "task_input": data.task_input,
            "task_priority": data.task_priority,
            "task_timeout_seconds": data.task_timeout_seconds,
            "max_runs": data.max_runs,
            "next_run_at": next_run,
            "organization_id": org_id,
            "agent_id": data.agent_id,
            "created_by_id": user.id,
        })
        
        logger.info(
            "schedule_created",
            schedule_id=str(schedule.id),
            org_id=str(org_id),
            cron=data.cron_expression,
            next_run=next_run.isoformat(),
            created_by=str(user.id),
        )
        
        return schedule
    
    async def get_schedule(
        self,
        schedule_id: UUID,
        org_id: UUID,
        user: User,
    ) -> Optional[Schedule]:
        """
        Get schedule by ID with org validation.
        
        Args:
            schedule_id: Schedule ID
            org_id: Organization ID
            user: User requesting
            
        Returns:
            Schedule if found and accessible
        """
        # Verify membership
        if not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        schedule = await self.schedule_repo.get(schedule_id)
        
        if not schedule or schedule.deleted_at or schedule.organization_id != org_id:
            return None
        
        return schedule
    
    async def update_schedule(
        self,
        schedule_id: UUID,
        org_id: UUID,
        data: ScheduleUpdate,
        user: User,
    ) -> Optional[Schedule]:
        """
        Update a schedule.
        
        Recalculates next_run if cron/timezone changes.
        
        Args:
            schedule_id: Schedule ID
            org_id: Organization ID
            data: Update data
            user: User updating
            
        Returns:
            Updated schedule
        """
        schedule = await self.get_schedule(schedule_id, org_id, user)
        if not schedule:
            return None
        
        # Build update dict
        update_data = {}
        recalc_next_run = False
        
        if data.name is not None:
            update_data["name"] = data.name
        if data.description is not None:
            update_data["description"] = data.description
        if data.cron_expression is not None:
            update_data["cron_expression"] = data.cron_expression
            recalc_next_run = True
        if data.timezone is not None:
            update_data["timezone"] = data.timezone
            recalc_next_run = True
        if data.start_date is not None:
            update_data["start_date"] = data.start_date
        if data.end_date is not None:
            update_data["end_date"] = data.end_date
        if data.task_title_template is not None:
            update_data["task_title_template"] = data.task_title_template
        if data.task_description is not None:
            update_data["task_description"] = data.task_description
        if data.task_input is not None:
            update_data["task_input"] = data.task_input
        if data.task_priority is not None:
            update_data["task_priority"] = data.task_priority
        if data.task_timeout_seconds is not None:
            update_data["task_timeout_seconds"] = data.task_timeout_seconds
        if data.max_runs is not None:
            update_data["max_runs"] = data.max_runs
        
        if not update_data:
            return schedule
        
        # Recalculate next_run if needed
        if recalc_next_run and schedule.is_active:
            cron = data.cron_expression or schedule.cron_expression
            tz = data.timezone or schedule.timezone
            update_data["next_run_at"] = self.schedule_repo.calculate_next_run(cron, tz)
        
        updated = await self.schedule_repo.update(db_obj=schedule, obj_in=update_data)
        
        logger.info(
            "schedule_updated",
            schedule_id=str(schedule_id),
            updated_by=str(user.id),
            fields=list(update_data.keys()),
        )
        
        return updated
    
    async def delete_schedule(
        self,
        schedule_id: UUID,
        org_id: UUID,
        user: User,
    ) -> bool:
        """
        Delete (soft-delete) a schedule.
        
        Args:
            schedule_id: Schedule ID
            org_id: Organization ID
            user: User deleting
            
        Returns:
            True if deleted
        """
        schedule = await self.get_schedule(schedule_id, org_id, user)
        if not schedule:
            return False
        
        result = await self.schedule_repo.delete(schedule_id)
        
        if result:
            logger.info(
                "schedule_deleted",
                schedule_id=str(schedule_id),
                deleted_by=str(user.id),
            )
        
        return result
    
    # =========================================================================
    # LISTING
    # =========================================================================
    
    async def list_schedules(
        self,
        org_id: UUID,
        user: User,
        *,
        page: int = 1,
        page_size: int = 20,
        status: Optional[ScheduleStatus] = None,
        agent_id: Optional[UUID] = None,
        is_enabled: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> Tuple[Sequence[Schedule], int]:
        """
        List schedules for an organization.
        
        Args:
            org_id: Organization ID
            user: User requesting
            + filtering options
            
        Returns:
            Tuple of (schedules, total count)
        """
        # Verify membership
        if not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        skip = (page - 1) * page_size
        
        schedules = await self.schedule_repo.get_by_org(
            org_id,
            skip=skip,
            limit=page_size,
            status=status,
            agent_id=agent_id,
            is_enabled=is_enabled,
            search=search,
        )
        
        total = await self.schedule_repo.count_by_org(
            org_id,
            status=status,
            agent_id=agent_id,
            is_enabled=is_enabled,
            search=search,
        )
        
        return schedules, total
    
    # =========================================================================
    # SCHEDULE ACTIONS
    # =========================================================================
    
    async def enable_schedule(
        self,
        schedule_id: UUID,
        org_id: UUID,
        user: User,
    ) -> Optional[Schedule]:
        """Enable a schedule."""
        schedule = await self.get_schedule(schedule_id, org_id, user)
        if not schedule:
            return None
        
        enabled = await self.schedule_repo.enable(schedule_id)
        
        if enabled:
            logger.info(
                "schedule_enabled",
                schedule_id=str(schedule_id),
                enabled_by=str(user.id),
            )
        
        return enabled
    
    async def disable_schedule(
        self,
        schedule_id: UUID,
        org_id: UUID,
        user: User,
    ) -> Optional[Schedule]:
        """Disable a schedule."""
        schedule = await self.get_schedule(schedule_id, org_id, user)
        if not schedule:
            return None
        
        disabled = await self.schedule_repo.disable(schedule_id)
        
        if disabled:
            logger.info(
                "schedule_disabled",
                schedule_id=str(schedule_id),
                disabled_by=str(user.id),
            )
        
        return disabled
    
    async def pause_schedule(
        self,
        schedule_id: UUID,
        org_id: UUID,
        user: User,
    ) -> Optional[Schedule]:
        """Pause a schedule."""
        schedule = await self.get_schedule(schedule_id, org_id, user)
        if not schedule:
            return None
        
        paused = await self.schedule_repo.pause(schedule_id)
        
        if paused:
            logger.info(
                "schedule_paused",
                schedule_id=str(schedule_id),
                paused_by=str(user.id),
            )
        
        return paused
    
    async def trigger_schedule(
        self,
        schedule_id: UUID,
        org_id: UUID,
        user: User,
    ) -> Tuple[Schedule, UUID]:
        """
        Manually trigger a schedule (create task immediately).
        
        Args:
            schedule_id: Schedule ID
            org_id: Organization ID
            user: User triggering
            
        Returns:
            Tuple of (schedule, task_id)
            
        Raises:
            BadRequestException: If schedule cannot be triggered
        """
        schedule = await self.get_schedule(schedule_id, org_id, user)
        if not schedule:
            raise NotFoundException(resource="Schedule", resource_id=str(schedule_id))
        
        # Create task
        task_id = await self._create_task_from_schedule(schedule, user)
        
        # Record manual run
        await self.run_repo.create_run(
            schedule_id=schedule.id,
            status=ScheduleRunStatus.SUCCESS,
            scheduled_time=datetime.now(timezone.utc),
            task_id=task_id,
        )
        
        # Update counters
        await self.schedule_repo.record_run(
            schedule.id,
            ScheduleRunStatus.SUCCESS,
            datetime.now(timezone.utc),
            task_id,
        )
        
        logger.info(
            "schedule_triggered",
            schedule_id=str(schedule_id),
            task_id=str(task_id),
            triggered_by=str(user.id),
        )
        
        return schedule, task_id
    
    # =========================================================================
    # RUN HISTORY
    # =========================================================================
    
    async def get_run_history(
        self,
        schedule_id: UUID,
        org_id: UUID,
        user: User,
        *,
        page: int = 1,
        page_size: int = 20,
        status: Optional[ScheduleRunStatus] = None,
    ) -> Tuple[Sequence[ScheduleRun], int]:
        """
        Get run history for a schedule.
        
        Args:
            schedule_id: Schedule ID
            org_id: Organization ID
            user: User requesting
            page: Page number
            page_size: Items per page
            status: Filter by run status
            
        Returns:
            Tuple of (runs, total count)
        """
        schedule = await self.get_schedule(schedule_id, org_id, user)
        if not schedule:
            raise NotFoundException(resource="Schedule", resource_id=str(schedule_id))
        
        skip = (page - 1) * page_size
        
        runs = await self.run_repo.get_by_schedule(
            schedule_id,
            skip=skip,
            limit=page_size,
            status=status,
        )
        
        total = await self.run_repo.count_by_schedule(schedule_id, status)
        
        return runs, total
    
    # =========================================================================
    # INTERNAL HELPERS
    # =========================================================================
    
    async def _create_task_from_schedule(
        self,
        schedule: Schedule,
        user: Optional[User] = None,
    ) -> UUID:
        """
        Create a task from a schedule.
        
        Args:
            schedule: Schedule to trigger
            user: User triggering (null for automated)
            
        Returns:
            Created task ID
        """
        now = datetime.now(timezone.utc)
        
        # Format title with placeholders
        title = schedule.task_title_template.format(
            date=now.strftime("%Y-%m-%d"),
            time=now.strftime("%H:%M"),
            run_number=schedule.total_runs + 1,
        )
        
        # Map priority
        priority_map = {
            "low": TaskPriority.LOW,
            "medium": TaskPriority.MEDIUM,
            "high": TaskPriority.HIGH,
            "critical": TaskPriority.CRITICAL,
        }
        priority = priority_map.get(schedule.task_priority, TaskPriority.MEDIUM)
        
        # Create task
        task = await self.task_repo.create({
            "title": title,
            "description": schedule.task_description,
            "task_type": TaskType.SCHEDULED,
            "priority": priority,
            "status": TaskStatus.QUEUED,
            "input_data": schedule.task_input,
            "timeout_seconds": schedule.task_timeout_seconds,
            "queued_at": now,
            "organization_id": schedule.organization_id,
            "agent_id": schedule.agent_id,
            "created_by_id": user.id if user else schedule.created_by_id,
            "schedule_id": schedule.id,
            "metadata_": {"triggered_by_schedule": str(schedule.id)},
        })
        
        return task.id
