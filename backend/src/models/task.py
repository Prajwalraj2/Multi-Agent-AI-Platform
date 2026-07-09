"""
Task Model - Work items for AI Agents.

WHAT:
    SQLAlchemy ORM models for Tasks. A Task represents a unit of work
    assigned to an Agent, tracking its execution from start to completion.

WHY:
    - Work Tracking: Know what agents are doing
    - Execution History: Audit trail of all agent actions
    - State Management: Handle retries, approvals, failures
    - Analytics: Track performance and success rates

WHAT IT DOES:
    - Task: Main task entity with input, output, status
    - TaskLog: Detailed execution logs for debugging
    - TaskStatus/Priority/Type: Enums for classification
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import BaseModel

if TYPE_CHECKING:
    from src.models.agent import Agent
    from src.models.organization import Organization
    from src.models.schedule import Schedule
    from src.models.user import User


class TaskStatus(str, Enum):
    """
    Lifecycle status of a task.
    
    State transitions:
    PENDING -> QUEUED -> RUNNING -> COMPLETED/FAILED/CANCELLED
                                 -> WAITING_APPROVAL -> COMPLETED/FAILED
    """
    PENDING = "pending"                    # Created, not yet queued
    QUEUED = "queued"                      # In queue, waiting for agent
    RUNNING = "running"                    # Agent is executing
    WAITING_APPROVAL = "waiting_approval"  # Paused for human approval
    COMPLETED = "completed"                # Successfully finished
    FAILED = "failed"                      # Failed after all retries
    CANCELLED = "cancelled"                # Manually cancelled


class TaskPriority(str, Enum):
    """
    Task priority for queue ordering.
    
    Higher priority tasks are processed first.
    """
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TaskType(str, Enum):
    """
    How the task was triggered.
    
    Affects retry behavior and logging.
    """
    MANUAL = "manual"          # User-initiated via UI/API
    SCHEDULED = "scheduled"    # Triggered by schedule/cron
    WEBHOOK = "webhook"        # Triggered by external webhook
    DELEGATED = "delegated"    # Created by another agent


class Task(BaseModel):
    """
    Task execution model.
    
    A task represents a single unit of work for an agent:
    - Has input data (what to do)
    - Produces output (result) or error
    - Tracks execution status and timing
    - Supports retries on failure
    - Can require human approval
    
    Tasks are scoped to organizations and assigned to agents.
    """

    __tablename__ = "tasks"

    # =========================================================================
    # Identity
    # =========================================================================
    
    title: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="Human-readable task title",
    )
    
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Detailed task description",
    )

    # =========================================================================
    # Classification
    # =========================================================================
    
    task_type: Mapped[TaskType] = mapped_column(
        SQLEnum(TaskType),
        default=TaskType.MANUAL,
        nullable=False,
        comment="How the task was triggered",
    )
    
    priority: Mapped[TaskPriority] = mapped_column(
        SQLEnum(TaskPriority),
        default=TaskPriority.MEDIUM,
        nullable=False,
        comment="Execution priority",
    )
    
    status: Mapped[TaskStatus] = mapped_column(
        SQLEnum(TaskStatus),
        default=TaskStatus.PENDING,
        nullable=False,
        index=True,
        comment="Current execution status",
    )

    # =========================================================================
    # Input/Output
    # =========================================================================
    
    input_data: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
        comment="Task input data/parameters",
    )
    
    output_data: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Task result/output data",
    )
    
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Error message if task failed",
    )
    
    error_details: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Detailed error info (stack trace, etc.)",
    )

    # =========================================================================
    # Execution Tracking
    # =========================================================================
    
    retries: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Number of retry attempts so far",
    )
    
    max_retries: Mapped[int] = mapped_column(
        Integer,
        default=3,
        nullable=False,
        comment="Maximum retry attempts allowed",
    )
    
    timeout_seconds: Mapped[int] = mapped_column(
        Integer,
        default=300,
        nullable=False,
        comment="Task timeout in seconds (default 5 min)",
    )

    # =========================================================================
    # Timestamps
    # =========================================================================
    
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When to start (for scheduled tasks)",
    )
    
    queued_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When task entered the queue",
    )
    
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When execution started",
    )
    
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When execution completed",
    )

    # =========================================================================
    # LangGraph State
    # =========================================================================
    
    thread_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="LangGraph thread ID for state persistence",
    )
    
    checkpoint_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Last LangGraph checkpoint ID",
    )
    
    current_step: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Current step in the agent graph",
    )

    # =========================================================================
    # Metadata
    # =========================================================================
    
    metadata_: Mapped[dict] = mapped_column(
        "metadata",
        JSONB,
        default=dict,
        nullable=False,
        comment="Additional metadata (tags, source, etc.)",
    )
    
    tokens_used: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Total LLM tokens consumed",
    )
    
    cost_usd: Mapped[float] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Estimated cost in USD cents",
    )

    # =========================================================================
    # Foreign Keys
    # =========================================================================
    
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        comment="Organization this task belongs to",
    )
    
    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False,
        comment="Agent assigned to execute this task",
    )
    
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        comment="User who created this task (null for automated)",
    )
    
    parent_task_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tasks.id", ondelete="SET NULL"),
        nullable=True,
        comment="Parent task (for delegated/sub-tasks)",
    )
    
    schedule_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("schedules.id", ondelete="SET NULL"),
        nullable=True,
        comment="Schedule that triggered this task (if scheduled)",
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
        back_populates="tasks",
        lazy="joined",
    )
    
    created_by: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[created_by_id],
        lazy="joined",
    )
    
    parent_task: Mapped[Optional["Task"]] = relationship(
        "Task",
        remote_side="Task.id",
        foreign_keys=[parent_task_id],
        backref="subtasks",
    )
    
    schedule: Mapped[Optional["Schedule"]] = relationship(
        "Schedule",
        lazy="joined",
    )
    
    logs: Mapped[list["TaskLog"]] = relationship(
        "TaskLog",
        back_populates="task",
        lazy="selectin",
        order_by="TaskLog.created_at",
    )

    # =========================================================================
    # Indexes
    # =========================================================================
    
    __table_args__ = (
        Index("ix_tasks_org_status", "organization_id", "status"),
        Index("ix_tasks_agent_status", "agent_id", "status"),
        Index("ix_tasks_org_created", "organization_id", "created_at"),
        Index("ix_tasks_scheduled", "scheduled_at", postgresql_where="scheduled_at IS NOT NULL"),
    )

    def __repr__(self) -> str:
        return f"<Task(id={self.id}, title={self.title[:30]}, status={self.status})>"
    
    @property
    def is_running(self) -> bool:
        """Check if task is currently executing."""
        return self.status in (TaskStatus.RUNNING, TaskStatus.WAITING_APPROVAL)
    
    @property
    def is_finished(self) -> bool:
        """Check if task has finished (success or failure)."""
        return self.status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED)
    
    @property
    def can_retry(self) -> bool:
        """Check if task can be retried."""
        return self.status == TaskStatus.FAILED and self.retries < self.max_retries
    
    @property
    def duration_seconds(self) -> Optional[float]:
        """Calculate task execution duration."""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None


class TaskLogLevel(str, Enum):
    """Log level for task logs."""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class TaskLog(BaseModel):
    """
    Task execution log entry.
    
    Stores detailed logs during task execution:
    - LLM calls and responses
    - Tool executions
    - State transitions
    - Errors and warnings
    
    Used for debugging and audit trails.
    """

    __tablename__ = "task_logs"

    # =========================================================================
    # Log Entry
    # =========================================================================
    
    level: Mapped[TaskLogLevel] = mapped_column(
        SQLEnum(TaskLogLevel),
        default=TaskLogLevel.INFO,
        nullable=False,
        comment="Log level",
    )
    
    message: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Log message",
    )
    
    step: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Agent graph step that generated this log",
    )
    
    data: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Structured log data (tool calls, LLM responses, etc.)",
    )

    # =========================================================================
    # Foreign Keys
    # =========================================================================
    
    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tasks.id", ondelete="CASCADE"),
        nullable=False,
    )

    # =========================================================================
    # Relationships
    # =========================================================================
    
    task: Mapped["Task"] = relationship(
        "Task",
        back_populates="logs",
    )

    # =========================================================================
    # Indexes
    # =========================================================================
    
    __table_args__ = (
        Index("ix_task_logs_task_created", "task_id", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<TaskLog(task_id={self.task_id}, level={self.level})>"
