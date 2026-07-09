"""
Approval Model - Human-in-the-loop approval requests.

WHAT:
    SQLAlchemy ORM model for Approval requests. Approvals enable human oversight
    of agent actions, allowing users to review and approve/reject before execution.

WHY:
    - Safety: Prevent agents from taking irreversible actions without review
    - Control: Humans maintain oversight of critical operations
    - Audit Trail: Track who approved what and when
    - Compliance: Required for many business operations

WHAT IT DOES:
    - Approval: Request for human review of an agent action
    - ApprovalStatus: Pending, Approved, Rejected, Expired, Cancelled
    - ApprovalType: Categorize by action type (deploy, send, create, delete)
    - Links to Task: Approvals pause task execution until resolved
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
    from src.models.task import Task
    from src.models.user import User


class ApprovalStatus(str, Enum):
    """
    Lifecycle status of an approval request.
    
    State transitions:
    PENDING -> APPROVED/REJECTED/EXPIRED/CANCELLED
    """
    PENDING = "pending"        # Waiting for human review
    APPROVED = "approved"      # Human approved the action
    REJECTED = "rejected"      # Human rejected the action
    EXPIRED = "expired"        # Timed out without response
    CANCELLED = "cancelled"    # Task was cancelled


class ApprovalType(str, Enum):
    """
    Type of action requiring approval.
    
    Used to categorize and filter approvals.
    """
    # Code & Development
    CODE_COMMIT = "code_commit"          # Commit code changes
    CODE_DEPLOY = "code_deploy"          # Deploy to environment
    PR_CREATE = "pr_create"              # Create pull request
    PR_MERGE = "pr_merge"                # Merge pull request
    
    # Communication
    EMAIL_SEND = "email_send"            # Send email
    SLACK_MESSAGE = "slack_message"      # Send Slack message
    SOCIAL_POST = "social_post"          # Post to social media
    
    # Data Operations
    DATA_DELETE = "data_delete"          # Delete data
    DATA_EXPORT = "data_export"          # Export data
    DATA_MODIFY = "data_modify"          # Bulk data modification
    
    # Financial
    PAYMENT_PROCESS = "payment_process"  # Process payment
    INVOICE_SEND = "invoice_send"        # Send invoice
    
    # External Actions
    API_CALL = "api_call"                # External API call
    WEBHOOK_TRIGGER = "webhook_trigger"  # Trigger webhook
    
    # General
    HIGH_RISK = "high_risk"              # Generic high-risk action
    CUSTOM = "custom"                    # Custom approval type


class ApprovalUrgency(str, Enum):
    """
    Urgency level for the approval request.
    
    Affects notification behavior and expiry time.
    """
    LOW = "low"            # Can wait, no rush
    MEDIUM = "medium"      # Normal priority
    HIGH = "high"          # Needs attention soon
    CRITICAL = "critical"  # Immediate attention required


class Approval(BaseModel):
    """
    Human-in-the-loop approval request model.
    
    When an agent needs to perform a sensitive action, it creates
    an approval request and pauses execution. A human reviews the
    request and approves or rejects it, allowing the task to continue
    or fail gracefully.
    
    Approvals have:
    - Context: What action needs approval and why
    - Urgency: How quickly response is needed
    - Expiry: Auto-expire if not addressed in time
    - Resolution: Who approved/rejected and when
    """

    __tablename__ = "approvals"

    # =========================================================================
    # Request Details
    # =========================================================================
    
    title: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="Brief description of what needs approval",
    )
    
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Detailed explanation of the action",
    )
    
    approval_type: Mapped[ApprovalType] = mapped_column(
        SQLEnum(ApprovalType),
        default=ApprovalType.CUSTOM,
        nullable=False,
        comment="Category of action requiring approval",
    )
    
    urgency: Mapped[ApprovalUrgency] = mapped_column(
        SQLEnum(ApprovalUrgency),
        default=ApprovalUrgency.MEDIUM,
        nullable=False,
        comment="How urgently approval is needed",
    )
    
    status: Mapped[ApprovalStatus] = mapped_column(
        SQLEnum(ApprovalStatus),
        default=ApprovalStatus.PENDING,
        nullable=False,
        index=True,
        comment="Current approval status",
    )

    # =========================================================================
    # Action Context
    # =========================================================================
    
    action_data: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
        comment="Data about the action to be taken (e.g., email content, code diff)",
    )
    
    context: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
        comment="Additional context (task state, agent reasoning)",
    )
    
    impact_summary: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="AI-generated summary of potential impact",
    )

    # =========================================================================
    # Timing
    # =========================================================================
    
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When this approval expires if not addressed",
    )
    
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When approval was resolved (approved/rejected)",
    )

    # =========================================================================
    # Resolution
    # =========================================================================
    
    resolved_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        comment="User who resolved the approval",
    )
    
    resolution_note: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Note from reviewer explaining decision",
    )
    
    rejection_reason: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="Reason for rejection (if rejected)",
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
    
    notification_sent: Mapped[bool] = mapped_column(
        default=False,
        nullable=False,
        comment="Whether notification was sent to reviewers",
    )
    
    reminder_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Number of reminder notifications sent",
    )

    # =========================================================================
    # Foreign Keys
    # =========================================================================
    
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        comment="Organization this approval belongs to",
    )
    
    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tasks.id", ondelete="CASCADE"),
        nullable=False,
        comment="Task that is waiting for this approval",
    )
    
    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False,
        comment="Agent that requested the approval",
    )
    
    requested_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        comment="User who originally created the task (if any)",
    )

    # =========================================================================
    # Relationships
    # =========================================================================
    
    organization: Mapped["Organization"] = relationship(
        "Organization",
        lazy="joined",
    )
    
    task: Mapped["Task"] = relationship(
        "Task",
        lazy="joined",
    )
    
    agent: Mapped["Agent"] = relationship(
        "Agent",
        lazy="joined",
    )
    
    requested_by: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[requested_by_id],
        lazy="joined",
    )
    
    resolved_by: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[resolved_by_id],
        lazy="joined",
    )

    # =========================================================================
    # Indexes
    # =========================================================================
    
    __table_args__ = (
        Index("ix_approvals_org_status", "organization_id", "status"),
        Index("ix_approvals_task", "task_id"),
        Index("ix_approvals_agent_status", "agent_id", "status"),
        Index("ix_approvals_expires", "expires_at", postgresql_where="status = 'PENDING'"),
    )

    def __repr__(self) -> str:
        return f"<Approval(id={self.id}, type={self.approval_type}, status={self.status})>"
    
    @property
    def is_pending(self) -> bool:
        """Check if approval is still pending."""
        return self.status == ApprovalStatus.PENDING
    
    @property
    def is_resolved(self) -> bool:
        """Check if approval has been resolved."""
        return self.status in (
            ApprovalStatus.APPROVED,
            ApprovalStatus.REJECTED,
            ApprovalStatus.EXPIRED,
            ApprovalStatus.CANCELLED,
        )
    
    @property
    def is_expired(self) -> bool:
        """Check if approval has expired."""
        if self.status == ApprovalStatus.EXPIRED:
            return True
        if self.expires_at and self.status == ApprovalStatus.PENDING:
            from datetime import timezone
            return datetime.now(timezone.utc) > self.expires_at
        return False
