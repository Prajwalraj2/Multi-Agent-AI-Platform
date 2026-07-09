"""
Notification Schemas - Request/Response DTOs for notification operations.

WHAT:
    Pydantic models for notification API operations.
    Handles validation, serialization, and documentation.

WHY:
    - Type Safety: Validated request/response data
    - User Experience: Rich notification data for UI
    - Preferences: Allow users to control notifications

WHAT IT DOES:
    - NotificationResponse: Full notification details
    - NotificationCreate: Internal notification creation
    - NotificationPreferenceUpdate: User preference updates
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from src.models.notification import (
    NotificationType,
    NotificationPriority,
    NotificationChannel,
)
from src.schemas.base import BaseSchema, PaginatedResponse


# =============================================================================
# NOTIFICATION RESPONSES
# =============================================================================

class NotificationResponse(BaseSchema):
    """
    Full notification details for API responses.
    
    Used by: GET /notifications/{id}, notification list items
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    title: str
    message: str
    notification_type: NotificationType
    priority: NotificationPriority
    
    # Status
    is_read: bool
    read_at: Optional[datetime] = None
    is_dismissed: bool
    dismissed_at: Optional[datetime] = None
    
    # Action
    action_url: Optional[str] = None
    action_label: Optional[str] = None
    
    # Related entity
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[UUID] = None
    
    # Context
    organization_id: Optional[UUID] = None
    
    # Timestamps
    created_at: datetime


class NotificationBriefResponse(BaseSchema):
    """Minimal notification info for lists and badges."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    title: str
    notification_type: NotificationType
    priority: NotificationPriority
    is_read: bool
    action_url: Optional[str] = None
    created_at: datetime


class NotificationCountResponse(BaseSchema):
    """Notification count for badge display."""
    
    total_unread: int = Field(description="Total unread notifications")
    by_priority: dict[str, int] = Field(
        default_factory=dict,
        description="Unread count by priority",
    )
    by_type: dict[str, int] = Field(
        default_factory=dict,
        description="Unread count by type",
    )


# =============================================================================
# CREATE/UPDATE SCHEMAS
# =============================================================================

class NotificationCreate(BaseModel):
    """
    Internal schema for creating notifications.
    
    Used by services to create notifications programmatically.
    """
    
    title: str = Field(..., max_length=255)
    message: str = Field(..., max_length=5000)
    notification_type: NotificationType
    priority: NotificationPriority = NotificationPriority.NORMAL
    
    # Target user
    user_id: UUID
    organization_id: Optional[UUID] = None
    
    # Action
    action_url: Optional[str] = Field(default=None, max_length=500)
    action_label: Optional[str] = Field(default=None, max_length=100)
    
    # Related entity
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[UUID] = None
    
    # Delivery
    channels: list[NotificationChannel] = Field(
        default_factory=lambda: [NotificationChannel.IN_APP]
    )
    
    # Metadata
    metadata: dict[str, Any] = Field(default_factory=dict)


class NotificationMarkRead(BaseModel):
    """Schema for marking notifications as read."""
    
    notification_ids: list[UUID] = Field(
        ...,
        min_length=1,
        max_length=100,
        description="IDs of notifications to mark as read",
    )


class NotificationMarkAllRead(BaseModel):
    """Schema for marking all notifications as read."""
    
    notification_type: Optional[NotificationType] = Field(
        default=None,
        description="Only mark notifications of this type",
    )
    before: Optional[datetime] = Field(
        default=None,
        description="Only mark notifications before this time",
    )


class NotificationDismiss(BaseModel):
    """Schema for dismissing notifications."""
    
    notification_ids: list[UUID] = Field(
        ...,
        min_length=1,
        max_length=100,
    )


# =============================================================================
# PREFERENCE SCHEMAS
# =============================================================================

class NotificationPreferenceResponse(BaseSchema):
    """User notification preference."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    notification_type: NotificationType
    in_app_enabled: bool
    email_enabled: bool
    slack_enabled: bool
    minimum_priority: NotificationPriority


class NotificationPreferenceUpdate(BaseModel):
    """Update notification preferences."""
    
    notification_type: NotificationType
    in_app_enabled: Optional[bool] = None
    email_enabled: Optional[bool] = None
    slack_enabled: Optional[bool] = None
    minimum_priority: Optional[NotificationPriority] = None


class NotificationPreferenceBulkUpdate(BaseModel):
    """Bulk update notification preferences."""
    
    preferences: list[NotificationPreferenceUpdate] = Field(
        ...,
        min_length=1,
        max_length=50,
    )


class AllPreferencesResponse(BaseSchema):
    """All notification preferences for a user."""
    
    preferences: list[NotificationPreferenceResponse]
    
    # Global settings
    email_enabled_global: bool = True
    slack_enabled_global: bool = False
    quiet_hours_start: Optional[str] = None  # e.g., "22:00"
    quiet_hours_end: Optional[str] = None    # e.g., "08:00"


# =============================================================================
# LIST SCHEMAS
# =============================================================================

class NotificationListResponse(PaginatedResponse):
    """Paginated list of notifications."""
    
    items: list[NotificationResponse]


class NotificationFilterParams(BaseModel):
    """Query parameters for filtering notifications."""
    
    is_read: Optional[bool] = None
    notification_type: Optional[NotificationType] = None
    priority: Optional[NotificationPriority] = None
    organization_id: Optional[UUID] = None
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[UUID] = None
