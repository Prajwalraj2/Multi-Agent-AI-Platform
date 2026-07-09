"""
Notification Model - User alerts and event notifications.

WHAT:
    SQLAlchemy ORM model for Notifications. Notifications inform users
    about important events like task completions, approvals needed,
    agent failures, and system events.

WHY:
    - Awareness: Keep users informed of important events
    - Urgency: Different priority levels for different events
    - History: Track what users have been notified about
    - Channels: Support multiple delivery methods (in-app, email, etc.)

WHAT IT DOES:
    - Notification: Main notification entity
    - NotificationType: Categorization of notifications
    - NotificationChannel: How notification was delivered
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import BaseModel

if TYPE_CHECKING:
    from src.models.organization import Organization
    from src.models.user import User


class NotificationType(str, Enum):
    """
    Types of notifications.
    
    Determines the notification icon, color, and behavior.
    """
    # Task related
    TASK_COMPLETED = "task_completed"
    TASK_FAILED = "task_failed"
    TASK_WAITING = "task_waiting"
    
    # Approval related
    APPROVAL_REQUESTED = "approval_requested"
    APPROVAL_APPROVED = "approval_approved"
    APPROVAL_REJECTED = "approval_rejected"
    APPROVAL_EXPIRED = "approval_expired"
    
    # Agent related
    AGENT_ERROR = "agent_error"
    AGENT_STARTED = "agent_started"
    AGENT_COMPLETED = "agent_completed"
    
    # Schedule related
    SCHEDULE_RUN = "schedule_run"
    SCHEDULE_FAILED = "schedule_failed"
    
    # System
    SYSTEM_ALERT = "system_alert"
    SYSTEM_UPDATE = "system_update"
    
    # Organization
    MEMBER_INVITED = "member_invited"
    MEMBER_JOINED = "member_joined"
    MEMBER_LEFT = "member_left"
    ROLE_CHANGED = "role_changed"


class NotificationPriority(str, Enum):
    """
    Notification urgency level.
    
    Affects display prominence and delivery timing.
    """
    LOW = "low"            # Background info
    NORMAL = "normal"      # Standard notification
    HIGH = "high"          # Important, should see soon
    URGENT = "urgent"      # Requires immediate attention


class NotificationChannel(str, Enum):
    """
    Channels through which notification can be delivered.
    """
    IN_APP = "in_app"      # In-app notification bell
    EMAIL = "email"        # Email delivery
    SLACK = "slack"        # Slack message
    WEBHOOK = "webhook"    # Webhook callback


class Notification(BaseModel):
    """
    Notification model.
    
    Represents a single notification to a user:
    - Has a type and priority
    - Contains a title, message, and optional link
    - Tracks read/unread status
    - Can reference related entities (task, agent, etc.)
    
    Notifications are personal to each user.
    """

    __tablename__ = "notifications"

    # =========================================================================
    # Content
    # =========================================================================
    
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Notification title",
    )
    
    message: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Notification message body",
    )
    
    notification_type: Mapped[NotificationType] = mapped_column(
        SQLEnum(NotificationType),
        nullable=False,
        comment="Type of notification",
    )
    
    priority: Mapped[NotificationPriority] = mapped_column(
        SQLEnum(NotificationPriority),
        default=NotificationPriority.NORMAL,
        nullable=False,
        comment="Notification priority/urgency",
    )

    # =========================================================================
    # Status
    # =========================================================================
    
    is_read: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        comment="Whether user has read this notification",
    )
    
    read_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When notification was marked as read",
    )
    
    is_dismissed: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="Whether user dismissed/archived this notification",
    )
    
    dismissed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When notification was dismissed",
    )

    # =========================================================================
    # Delivery
    # =========================================================================
    
    channels: Mapped[list] = mapped_column(
        JSONB,
        default=list,
        nullable=False,
        comment="Channels this notification was delivered through",
    )
    
    email_sent: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="Whether email was sent",
    )
    
    email_sent_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When email was sent",
    )

    # =========================================================================
    # Action/Navigation
    # =========================================================================
    
    action_url: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="URL to navigate when clicked (e.g., /tasks/{id})",
    )
    
    action_label: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="Label for the action button (e.g., 'View Task')",
    )

    # =========================================================================
    # Related Entities
    # =========================================================================
    
    related_entity_type: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Type of related entity (task, agent, approval, etc.)",
    )
    
    related_entity_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        comment="ID of related entity",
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
    
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        comment="User this notification is for",
    )
    
    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=True,
        comment="Organization context (optional)",
    )

    # =========================================================================
    # Relationships
    # =========================================================================
    
    user: Mapped["User"] = relationship(
        "User",
        lazy="joined",
    )
    
    organization: Mapped[Optional["Organization"]] = relationship(
        "Organization",
        lazy="joined",
    )

    # =========================================================================
    # Indexes
    # =========================================================================
    
    __table_args__ = (
        Index("ix_notifications_user_unread", "user_id", "is_read"),
        Index("ix_notifications_user_created", "user_id", "created_at"),
        Index("ix_notifications_org_type", "organization_id", "notification_type"),
    )

    def __repr__(self) -> str:
        return f"<Notification(id={self.id}, type={self.notification_type}, user_id={self.user_id})>"
    
    def mark_read(self) -> None:
        """Mark notification as read."""
        if not self.is_read:
            self.is_read = True
            self.read_at = datetime.utcnow()
    
    def mark_dismissed(self) -> None:
        """Dismiss/archive notification."""
        if not self.is_dismissed:
            self.is_dismissed = True
            self.dismissed_at = datetime.utcnow()
            if not self.is_read:
                self.mark_read()


class NotificationPreference(BaseModel):
    """
    User notification preferences.
    
    Stores per-user settings for how they want to receive
    different types of notifications.
    """

    __tablename__ = "notification_preferences"

    # =========================================================================
    # Preference Settings
    # =========================================================================
    
    notification_type: Mapped[NotificationType] = mapped_column(
        SQLEnum(NotificationType),
        nullable=False,
        comment="Type of notification this preference is for",
    )
    
    in_app_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="Receive in-app notifications",
    )
    
    email_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="Receive email notifications",
    )
    
    slack_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="Receive Slack notifications",
    )
    
    minimum_priority: Mapped[NotificationPriority] = mapped_column(
        SQLEnum(NotificationPriority),
        default=NotificationPriority.LOW,
        nullable=False,
        comment="Only notify for this priority and above",
    )

    # =========================================================================
    # Foreign Keys
    # =========================================================================
    
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    # =========================================================================
    # Relationships
    # =========================================================================
    
    user: Mapped["User"] = relationship(
        "User",
        lazy="joined",
    )

    # =========================================================================
    # Indexes
    # =========================================================================
    
    __table_args__ = (
        Index(
            "ix_notification_prefs_user_type",
            "user_id",
            "notification_type",
            unique=True,
        ),
    )

    def __repr__(self) -> str:
        return f"<NotificationPreference(user_id={self.user_id}, type={self.notification_type})>"
