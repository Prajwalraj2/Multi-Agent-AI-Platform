"""
Notification API Routes - HTTP endpoints for notification management.

WHAT:
    FastAPI router for all notification-related HTTP endpoints.
    Handles notification listing, read status, and preferences.

WHY:
    - User Alerts: Deliver important event notifications
    - Control: Let users manage their notifications
    - Preferences: Allow customization of notification behavior

ENDPOINTS:
    GET    /notifications           - List notifications
    GET    /notifications/count     - Get unread count
    POST   /notifications/read      - Mark as read
    POST   /notifications/read-all  - Mark all as read
    POST   /notifications/dismiss   - Dismiss notifications
    GET    /notifications/preferences       - Get preferences
    PUT    /notifications/preferences       - Update preferences
    GET    /notifications/{id}      - Get notification (MUST BE LAST - dynamic route)
"""

from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.core.dependencies import CurrentUser
from src.core.exceptions import NotFoundException
from src.models.notification import NotificationType, NotificationPriority
from src.schemas.notification import (
    NotificationResponse,
    NotificationListResponse,
    NotificationCountResponse,
    NotificationMarkRead,
    NotificationMarkAllRead,
    NotificationDismiss,
    NotificationPreferenceResponse,
    NotificationPreferenceUpdate,
    NotificationPreferenceBulkUpdate,
)
from src.schemas.base import MessageResponse
from src.services.notification import NotificationService

router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"],
    responses={
        401: {"description": "Not authenticated"},
    },
)


# =============================================================================
# NOTIFICATION LISTING
# =============================================================================

@router.get(
    "",
    response_model=NotificationListResponse,
    summary="List notifications",
    description="Get the current user's notifications.",
)
async def list_notifications(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    is_read: Annotated[Optional[bool], Query()] = None,
    notification_type: Annotated[Optional[NotificationType], Query()] = None,
    priority: Annotated[Optional[NotificationPriority], Query()] = None,
    organization_id: Annotated[Optional[UUID], Query()] = None,
):
    """
    List notifications for the current user.
    
    Returns notifications in reverse chronological order.
    Dismissed notifications are excluded by default.
    """
    notification_service = NotificationService(db)
    
    notifications, total = await notification_service.get_notifications(
        current_user,
        page=page,
        page_size=page_size,
        is_read=is_read,
        notification_type=notification_type,
        priority=priority,
        organization_id=organization_id,
    )
    
    items = [NotificationResponse.model_validate(n) for n in notifications]
    total_pages = (total + page_size - 1) // page_size
    
    return NotificationListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/count",
    response_model=NotificationCountResponse,
    summary="Get unread count",
    description="Get the count of unread notifications.",
)
async def get_unread_count(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
):
    """
    Get unread notification counts.
    
    Returns total unread count plus breakdowns by priority and type.
    Useful for notification badges.
    """
    notification_service = NotificationService(db)
    counts = await notification_service.get_unread_count(current_user)
    return NotificationCountResponse(**counts)


# =============================================================================
# MARK AS READ
# =============================================================================

@router.post(
    "/read",
    response_model=MessageResponse,
    summary="Mark as read",
    description="Mark specific notifications as read.",
)
async def mark_read(
    data: NotificationMarkRead,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
):
    """
    Mark specific notifications as read.
    
    Accepts a list of notification IDs (max 100).
    Only marks notifications owned by the current user.
    """
    notification_service = NotificationService(db)
    count = await notification_service.mark_read(data.notification_ids, current_user)
    
    return MessageResponse(message=f"Marked {count} notifications as read")


@router.post(
    "/read-all",
    response_model=MessageResponse,
    summary="Mark all as read",
    description="Mark all notifications as read.",
)
async def mark_all_read(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    data: Optional[NotificationMarkAllRead] = None,
):
    """
    Mark all notifications as read.
    
    Optionally filter by notification type or date.
    """
    notification_service = NotificationService(db)
    
    notification_type = data.notification_type if data else None
    before = data.before if data else None
    
    count = await notification_service.mark_all_read(
        current_user,
        notification_type=notification_type,
        before=before,
    )
    
    return MessageResponse(message=f"Marked {count} notifications as read")


# =============================================================================
# DISMISS
# =============================================================================

@router.post(
    "/dismiss",
    response_model=MessageResponse,
    summary="Dismiss notifications",
    description="Dismiss (archive) notifications.",
)
async def dismiss_notifications(
    data: NotificationDismiss,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
):
    """
    Dismiss (archive) notifications.
    
    Dismissed notifications are hidden from the default list
    but can still be retrieved with include_dismissed=true.
    """
    notification_service = NotificationService(db)
    count = await notification_service.dismiss(data.notification_ids, current_user)
    
    return MessageResponse(message=f"Dismissed {count} notifications")


# =============================================================================
# PREFERENCES
# =============================================================================

@router.get(
    "/preferences",
    response_model=list[NotificationPreferenceResponse],
    summary="Get preferences",
    description="Get the user's notification preferences.",
)
async def get_preferences(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
):
    """
    Get all notification preferences.
    
    Returns preferences for each notification type.
    Missing types use default settings.
    """
    notification_service = NotificationService(db)
    preferences = await notification_service.get_preferences(current_user)
    return [NotificationPreferenceResponse.model_validate(p) for p in preferences]


@router.put(
    "/preferences",
    response_model=list[NotificationPreferenceResponse],
    summary="Update preferences",
    description="Update notification preferences.",
)
async def update_preferences(
    data: NotificationPreferenceBulkUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
):
    """
    Update notification preferences.
    
    Updates multiple preferences in a single request.
    Creates preferences if they don't exist.
    """
    notification_service = NotificationService(db)
    
    # Convert Pydantic models to dicts
    prefs_data = [p.model_dump(exclude_unset=True) for p in data.preferences]
    
    preferences = await notification_service.bulk_update_preferences(
        current_user, prefs_data
    )
    
    return [NotificationPreferenceResponse.model_validate(p) for p in preferences]


# =============================================================================
# GET SINGLE NOTIFICATION (DYNAMIC ROUTE - MUST BE LAST)
# =============================================================================

@router.get(
    "/{notification_id}",
    response_model=NotificationResponse,
    summary="Get notification",
    description="Get a specific notification by ID.",
)
async def get_notification(
    notification_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
):
    """
    Get a specific notification.
    
    Only the notification owner can access it.
    """
    notification_service = NotificationService(db)
    notification = await notification_service.get_notification(
        notification_id, current_user
    )
    
    if not notification:
        raise NotFoundException(resource="Notification", resource_id=str(notification_id))
    
    return notification
