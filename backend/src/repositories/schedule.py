"""
Schedule Repository - Database operations for Schedule model.

WHAT:
    Repository class for schedule database operations.
    Handles all direct database interactions for schedules.

WHY:
    - Encapsulation: All schedule queries in one place
    - Organization Scope: All queries respect org boundaries
    - Performance: Optimized queries for scheduler worker
    - Run History: Track execution outcomes

WHAT IT DOES:
    - CRUD operations (inherited from BaseRepository)
    - Get due schedules for execution
    - Record run history
    - Update next_run_at
"""

from datetime import datetime, timezone
from typing import Optional, Sequence
from uuid import UUID

from croniter import croniter
import pytz
from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models.schedule import Schedule, ScheduleRun, ScheduleStatus, ScheduleRunStatus
from src.repositories.base import BaseRepository


class ScheduleRepository(BaseRepository[Schedule]):
    """
    Repository for Schedule model database operations.
    
    Provides:
    - Standard CRUD operations (inherited)
    - Organization-scoped queries
    - Due schedule queries for worker
    - Next run calculation
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize Schedule repository."""
        super().__init__(Schedule, db)
    
    # =========================================================================
    # ORGANIZATION QUERIES
    # =========================================================================
    
    async def get_by_org(
        self,
        org_id: UUID,
        *,
        skip: int = 0,
        limit: int = 100,
        status: Optional[ScheduleStatus] = None,
        agent_id: Optional[UUID] = None,
        is_enabled: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> Sequence[Schedule]:
        """
        Get schedules for an organization with filtering.
        
        Args:
            org_id: Organization ID
            skip: Pagination offset
            limit: Max results
            status: Filter by status
            agent_id: Filter by agent
            is_enabled: Filter by enabled state
            search: Search in name/description
            
        Returns:
            List of schedules
        """
        query = (
            select(Schedule)
            .options(selectinload(Schedule.agent))
            .where(
                Schedule.organization_id == org_id,
                Schedule.deleted_at.is_(None),
            )
        )
        
        if status:
            query = query.where(Schedule.status == status)
        
        if agent_id:
            query = query.where(Schedule.agent_id == agent_id)
        
        if is_enabled is not None:
            query = query.where(Schedule.is_enabled == is_enabled)
        
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    Schedule.name.ilike(search_term),
                    Schedule.description.ilike(search_term),
                )
            )
        
        query = query.order_by(Schedule.created_at.desc()).offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def count_by_org(
        self,
        org_id: UUID,
        *,
        status: Optional[ScheduleStatus] = None,
        agent_id: Optional[UUID] = None,
        is_enabled: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> int:
        """Count schedules with filtering."""
        query = select(func.count()).select_from(Schedule).where(
            Schedule.organization_id == org_id,
            Schedule.deleted_at.is_(None),
        )
        
        if status:
            query = query.where(Schedule.status == status)
        
        if agent_id:
            query = query.where(Schedule.agent_id == agent_id)
        
        if is_enabled is not None:
            query = query.where(Schedule.is_enabled == is_enabled)
        
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    Schedule.name.ilike(search_term),
                    Schedule.description.ilike(search_term),
                )
            )
        
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    # =========================================================================
    # SCHEDULER WORKER QUERIES
    # =========================================================================
    
    async def get_due_schedules(
        self,
        current_time: Optional[datetime] = None,
    ) -> Sequence[Schedule]:
        """
        Get all schedules that are due to run.
        
        Used by the scheduler worker to find schedules
        whose next_run_at has passed.
        
        Args:
            current_time: Time to check against (default: now)
            
        Returns:
            List of due schedules
        """
        if current_time is None:
            current_time = datetime.now(timezone.utc)
        
        query = (
            select(Schedule)
            .options(selectinload(Schedule.agent))
            .where(
                Schedule.status == ScheduleStatus.ACTIVE,
                Schedule.is_enabled == True,
                Schedule.deleted_at.is_(None),
                Schedule.next_run_at.is_not(None),
                Schedule.next_run_at <= current_time,
            )
        )
        
        # Exclude schedules past their end_date
        query = query.where(
            or_(
                Schedule.end_date.is_(None),
                Schedule.end_date > current_time,
            )
        )
        
        # Exclude schedules that haven't started yet
        query = query.where(
            or_(
                Schedule.start_date.is_(None),
                Schedule.start_date <= current_time,
            )
        )
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_active_schedules(self) -> Sequence[Schedule]:
        """
        Get all active schedules (for next_run recalculation).
        
        Returns:
            List of active schedules
        """
        query = select(Schedule).where(
            Schedule.status == ScheduleStatus.ACTIVE,
            Schedule.is_enabled == True,
            Schedule.deleted_at.is_(None),
        )
        result = await self.db.execute(query)
        return result.scalars().all()
    
    # =========================================================================
    # NEXT RUN CALCULATION
    # =========================================================================
    
    def calculate_next_run(
        self,
        cron_expression: str,
        tz: str = "UTC",
        from_time: Optional[datetime] = None,
    ) -> datetime:
        """
        Calculate next run time from cron expression.
        
        Args:
            cron_expression: Cron expression
            tz: Timezone name
            from_time: Calculate next run after this time
            
        Returns:
            Next run datetime (UTC)
        """
        if from_time is None:
            from_time = datetime.now(timezone.utc)
        
        # Convert to schedule's timezone for cron evaluation
        schedule_tz = pytz.timezone(tz)
        local_time = from_time.astimezone(schedule_tz)
        
        # Get next run in local timezone
        cron = croniter(cron_expression, local_time)
        next_local = cron.get_next(datetime)
        
        # Convert back to UTC
        next_utc = next_local.astimezone(pytz.UTC)
        return next_utc.replace(tzinfo=timezone.utc)
    
    async def update_next_run(
        self,
        schedule_id: UUID,
        from_time: Optional[datetime] = None,
    ) -> Optional[Schedule]:
        """
        Update a schedule's next_run_at.
        
        Args:
            schedule_id: Schedule ID
            from_time: Calculate from this time
            
        Returns:
            Updated schedule
        """
        schedule = await self.get(schedule_id)
        if not schedule:
            return None
        
        # Check if max runs reached
        if schedule.has_reached_max_runs:
            schedule.status = ScheduleStatus.DISABLED
            schedule.next_run_at = None
        else:
            next_run = self.calculate_next_run(
                schedule.cron_expression,
                schedule.timezone,
                from_time,
            )
            
            # Check if past end_date
            if schedule.end_date and next_run > schedule.end_date:
                schedule.status = ScheduleStatus.EXPIRED
                schedule.next_run_at = None
            else:
                schedule.next_run_at = next_run
        
        await self.db.commit()
        await self.db.refresh(schedule)
        return schedule
    
    # =========================================================================
    # STATUS MANAGEMENT
    # =========================================================================
    
    async def enable(self, schedule_id: UUID) -> Optional[Schedule]:
        """Enable a schedule."""
        schedule = await self.get(schedule_id)
        if not schedule:
            return None
        
        schedule.is_enabled = True
        if schedule.status == ScheduleStatus.PAUSED:
            schedule.status = ScheduleStatus.ACTIVE
        
        # Recalculate next run
        if schedule.status == ScheduleStatus.ACTIVE:
            next_run = self.calculate_next_run(
                schedule.cron_expression,
                schedule.timezone,
            )
            schedule.next_run_at = next_run
        
        await self.db.commit()
        await self.db.refresh(schedule)
        return schedule
    
    async def disable(self, schedule_id: UUID) -> Optional[Schedule]:
        """Disable a schedule."""
        schedule = await self.get(schedule_id)
        if not schedule:
            return None
        
        schedule.is_enabled = False
        schedule.status = ScheduleStatus.DISABLED
        schedule.next_run_at = None
        
        await self.db.commit()
        await self.db.refresh(schedule)
        return schedule
    
    async def pause(self, schedule_id: UUID) -> Optional[Schedule]:
        """Pause a schedule."""
        schedule = await self.get(schedule_id)
        if not schedule:
            return None
        
        schedule.status = ScheduleStatus.PAUSED
        schedule.next_run_at = None
        
        await self.db.commit()
        await self.db.refresh(schedule)
        return schedule
    
    # =========================================================================
    # RUN TRACKING
    # =========================================================================
    
    async def record_run(
        self,
        schedule_id: UUID,
        status: ScheduleRunStatus,
        scheduled_time: datetime,
        task_id: Optional[UUID] = None,
        error_message: Optional[str] = None,
        error_details: Optional[dict] = None,
    ) -> None:
        """
        Record a schedule run and update counters.
        
        Args:
            schedule_id: Schedule ID
            status: Run status
            scheduled_time: When it was scheduled for
            task_id: Created task ID (if successful)
            error_message: Error message (if failed)
            error_details: Error details
        """
        schedule = await self.get(schedule_id)
        if not schedule:
            return
        
        # Update counters
        schedule.total_runs += 1
        schedule.last_run_at = datetime.now(timezone.utc)
        
        if status == ScheduleRunStatus.SUCCESS:
            schedule.successful_runs += 1
        elif status == ScheduleRunStatus.FAILED:
            schedule.failed_runs += 1
        
        await self.db.commit()


class ScheduleRunRepository(BaseRepository[ScheduleRun]):
    """
    Repository for ScheduleRun model.
    
    Handles run history for schedules.
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize ScheduleRun repository."""
        super().__init__(ScheduleRun, db)
    
    async def get_by_schedule(
        self,
        schedule_id: UUID,
        *,
        skip: int = 0,
        limit: int = 50,
        status: Optional[ScheduleRunStatus] = None,
    ) -> Sequence[ScheduleRun]:
        """
        Get run history for a schedule.
        
        Args:
            schedule_id: Schedule ID
            skip: Pagination offset
            limit: Max results
            status: Filter by status
            
        Returns:
            List of runs (newest first)
        """
        query = select(ScheduleRun).where(ScheduleRun.schedule_id == schedule_id)
        
        if status:
            query = query.where(ScheduleRun.status == status)
        
        query = query.order_by(ScheduleRun.created_at.desc()).offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def count_by_schedule(
        self,
        schedule_id: UUID,
        status: Optional[ScheduleRunStatus] = None,
    ) -> int:
        """Count runs for a schedule."""
        query = select(func.count()).select_from(ScheduleRun).where(
            ScheduleRun.schedule_id == schedule_id
        )
        
        if status:
            query = query.where(ScheduleRun.status == status)
        
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    async def create_run(
        self,
        schedule_id: UUID,
        status: ScheduleRunStatus,
        scheduled_time: datetime,
        task_id: Optional[UUID] = None,
        error_message: Optional[str] = None,
        error_details: Optional[dict] = None,
    ) -> ScheduleRun:
        """
        Create a new run record.
        
        Args:
            schedule_id: Schedule ID
            status: Run status
            scheduled_time: When it was scheduled for
            task_id: Created task ID
            error_message: Error message
            error_details: Error details
            
        Returns:
            Created run record
        """
        run = ScheduleRun(
            schedule_id=schedule_id,
            status=status,
            scheduled_time=scheduled_time,
            executed_at=datetime.now(timezone.utc),
            task_id=task_id,
            error_message=error_message,
            error_details=error_details,
        )
        
        self.db.add(run)
        await self.db.commit()
        await self.db.refresh(run)
        return run
