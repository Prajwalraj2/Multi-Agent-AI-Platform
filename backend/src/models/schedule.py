"""
Schedule Model - Cron-based recurring task triggers.

WHAT:
    SQLAlchemy ORM model for Schedules. Schedules enable automatic,
    recurring execution of agent tasks based on cron expressions.

WHY:
    - Automation: Run agents on a schedule without manual intervention
    - Reliability: Consistent execution at specified times
    - Flexibility: Support cron syntax for complex schedules
    - Audit Trail: Track schedule runs and outcomes

WHAT IT DOES:
    - Schedule: Defines when and how to trigger agent tasks
    - ScheduleRun: History of schedule executions
    - Supports: Cron expressions, timezone, enable/disable, retry config
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import BaseModel, SoftDeleteMixin

if TYPE_CHECKING:
    from src.models.agent import Agent
    from src.models.organization import Organization
    from src.models.task import Task
    from src.models.user import User


class ScheduleStatus(str, Enum):
    """
    Status of a schedule.
    """
    ACTIVE = "active"        # Schedule is enabled and running
    PAUSED = "paused"        # Temporarily paused
    DISABLED = "disabled"    # Manually disabled
    EXPIRED = "expired"      # Past end_date


class ScheduleRunStatus(str, Enum):
    """
    Status of a schedule run (execution).
    """
    SUCCESS = "success"      # Task created and queued successfully
    FAILED = "failed"        # Failed to create task
    SKIPPED = "skipped"      # Skipped (agent busy, conditions not met)


class Schedule(BaseModel, SoftDeleteMixin):
    """
    Schedule model for recurring agent task triggers.
    
    A schedule defines:
    - When: Cron expression + timezone
    - What: Which agent to trigger
    - How: Task input data and configuration
    - Constraints: Start/end dates, max runs
    
    Schedules are processed by a background worker that:
    1. Evaluates cron expressions
    2. Creates tasks for due schedules
    3. Records run history
    """

    __tablename__ = "schedules"

    # =========================================================================
    # Identity
    # =========================================================================
    
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Display name for the schedule",
    )
    
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Schedule description",
    )

    # =========================================================================
    # Timing Configuration
    # =========================================================================
    
    cron_expression: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Cron expression (e.g., '0 9 * * 1-5' for weekdays 9am)",
    )
    
    timezone: Mapped[str] = mapped_column(
        String(50),
        default="UTC",
        nullable=False,
        comment="Timezone for cron evaluation (e.g., 'America/New_York')",
    )
    
    start_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Schedule becomes active after this date",
    )
    
    end_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Schedule expires after this date",
    )

    # =========================================================================
    # Status
    # =========================================================================
    
    status: Mapped[ScheduleStatus] = mapped_column(
        SQLEnum(ScheduleStatus),
        default=ScheduleStatus.ACTIVE,
        nullable=False,
        index=True,
        comment="Current schedule status",
    )
    
    is_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="Quick enable/disable toggle",
    )

    # =========================================================================
    # Task Configuration
    # =========================================================================
    
    task_title_template: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="Title template for created tasks (supports {date}, {time} placeholders)",
    )
    
    task_description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Description for created tasks",
    )
    
    task_input: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
        comment="Input data for created tasks",
    )
    
    task_priority: Mapped[str] = mapped_column(
        String(20),
        default="medium",
        nullable=False,
        comment="Priority for created tasks (low, medium, high, critical)",
    )
    
    task_timeout_seconds: Mapped[int] = mapped_column(
        Integer,
        default=300,
        nullable=False,
        comment="Timeout for created tasks",
    )

    # =========================================================================
    # Execution Tracking
    # =========================================================================
    
    last_run_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When schedule last triggered",
    )
    
    next_run_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="When schedule will next trigger",
    )
    
    total_runs: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Total number of runs",
    )
    
    successful_runs: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Number of successful runs",
    )
    
    failed_runs: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Number of failed runs",
    )
    
    max_runs: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Maximum runs (null = unlimited)",
    )

    # =========================================================================
    # Metadata
    # =========================================================================
    
    metadata_: Mapped[dict] = mapped_column(
        "metadata",
        JSONB,
        default=dict,
        nullable=False,
        comment="Additional metadata",
    )

    # =========================================================================
    # Foreign Keys
    # =========================================================================
    
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        comment="Organization this schedule belongs to",
    )
    
    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False,
        comment="Agent to trigger",
    )
    
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        comment="User who created this schedule",
    )

    # =========================================================================
    # Relationships
    # =========================================================================
    
    organization: Mapped["Organization"] = relationship(
        "Organization",
        lazy="joined",
    )
    
    agent: Mapped["Agent"] = relationship(
        "Agent",
        lazy="joined",
    )
    
    created_by: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[created_by_id],
        lazy="joined",
    )
    
    runs: Mapped[list["ScheduleRun"]] = relationship(
        "ScheduleRun",
        back_populates="schedule",
        lazy="selectin",
        order_by="desc(ScheduleRun.created_at)",
    )

    # =========================================================================
    # Indexes
    # =========================================================================
    
    __table_args__ = (
        Index("ix_schedules_org_status", "organization_id", "status"),
        Index("ix_schedules_agent", "agent_id"),
        Index("ix_schedules_next_run", "next_run_at", postgresql_where="status = 'ACTIVE'"),
    )

    def __repr__(self) -> str:
        return f"<Schedule(id={self.id}, name={self.name}, cron={self.cron_expression})>"
    
    @property
    def is_active(self) -> bool:
        """Check if schedule is active and enabled."""
        return self.status == ScheduleStatus.ACTIVE and self.is_enabled
    
    @property
    def has_reached_max_runs(self) -> bool:
        """Check if schedule has reached max runs."""
        if self.max_runs is None:
            return False
        return self.total_runs >= self.max_runs
    
    @property
    def success_rate(self) -> float:
        """Calculate run success rate."""
        if self.total_runs == 0:
            return 0.0
        return (self.successful_runs / self.total_runs) * 100


class ScheduleRun(BaseModel):
    """
    Schedule run history entry.
    
    Records each execution of a schedule:
    - When it ran
    - Whether it succeeded
    - The task it created (if successful)
    - Error details (if failed)
    """

    __tablename__ = "schedule_runs"

    # =========================================================================
    # Run Details
    # =========================================================================
    
    status: Mapped[ScheduleRunStatus] = mapped_column(
        SQLEnum(ScheduleRunStatus),
        default=ScheduleRunStatus.SUCCESS,
        nullable=False,
        comment="Run outcome status",
    )
    
    scheduled_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        comment="When run was scheduled for",
    )
    
    executed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        comment="When run actually executed",
    )
    
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Error message if failed",
    )
    
    error_details: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Detailed error info",
    )

    # =========================================================================
    # Foreign Keys
    # =========================================================================
    
    schedule_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("schedules.id", ondelete="CASCADE"),
        nullable=False,
    )
    
    task_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tasks.id", ondelete="SET NULL"),
        nullable=True,
        comment="Task created by this run (if successful)",
    )

    # =========================================================================
    # Relationships
    # =========================================================================
    
    schedule: Mapped["Schedule"] = relationship(
        "Schedule",
        back_populates="runs",
    )
    
    task: Mapped[Optional["Task"]] = relationship(
        "Task",
        lazy="joined",
    )

    # =========================================================================
    # Indexes
    # =========================================================================
    
    __table_args__ = (
        Index("ix_schedule_runs_schedule_created", "schedule_id", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<ScheduleRun(schedule_id={self.schedule_id}, status={self.status})>"
