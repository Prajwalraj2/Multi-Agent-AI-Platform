"""
Notification Service - Business logic for notification management.

WHAT:
    Service class containing all notification business logic.
    Handles creating, delivering, and managing notifications.

WHY:
    - User Awareness: Keep users informed of events
    - Multi-Channel: Deliver via in-app, email, Slack
    - Preferences: Respect user notification settings

WHAT IT DOES:
    - notify(): Create and deliver notification
    - get_notifications(): Get user's notification feed
    - mark_read/dismiss(): Update notification status
    - update_preferences(): Manage user preferences
"""

import structlog
from datetime import datetime, timezone
from typing import Optional, Sequence, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import NotFoundException, ForbiddenException
from src.models.notification import (
    Notification,
    NotificationPreference,
    NotificationType,
    NotificationPriority,
    NotificationChannel,
)
from src.models.user import User
from src.repositories.notification import (
    NotificationRepository,
    NotificationPreferenceRepository,
)
from src.schemas.notification import NotificationCreate
from src.services.base import BaseService

logger = structlog.get_logger()


class NotificationService(BaseService[Notification, NotificationRepository]):
    """
    Service for notification management operations.
    
    Handles:
    - Creating notifications with preference checks
    - Retrieving user notifications
    - Managing read/dismissed status
    - User preference management
    """
    
    def __init__(self, db: AsyncSession):
        """
        Initialize notification service.
        
        Args:
            db: Async database session
        """
        super().__init__(NotificationRepository(db))
        self.notification_repo = self.repository
        self.preference_repo = NotificationPreferenceRepository(db)
    
    # =========================================================================
    # CREATE NOTIFICATIONS
    # =========================================================================
    
    async def notify(
        self,
        data: NotificationCreate,
    ) -> Optional[Notification]:
        """
        Create and deliver a notification.
        
        Flow:
        1. Check user preferences
        2. Create notification record
        3. Queue delivery (email, Slack, etc.)
        
        Args:
            data: Notification data
            
        Returns:
            Created notification (if allowed by preferences)
        """
        # Check if user wants this notification via in_app
        should_notify_in_app = await self.preference_repo.should_notify(
            data.user_id,
            data.notification_type,
            data.priority,
            "in_app",
        )
        
        if not should_notify_in_app:
            logger.debug(
                "notification_skipped_by_preference",
                user_id=str(data.user_id),
                type=data.notification_type.value,
            )
            return None
        
        # Determine channels to use
        channels_to_deliver = [NotificationChannel.IN_APP]
        
        # Check email preference
        if NotificationChannel.EMAIL in data.channels:
            if await self.preference_repo.should_notify(
                data.user_id, data.notification_type, data.priority, "email"
            ):
                channels_to_deliver.append(NotificationChannel.EMAIL)
        
        # Check Slack preference
        if NotificationChannel.SLACK in data.channels:
            if await self.preference_repo.should_notify(
                data.user_id, data.notification_type, data.priority, "slack"
            ):
                channels_to_deliver.append(NotificationChannel.SLACK)
        
        # Create notification
        notification = await self.notification_repo.create({
            "title": data.title,
            "message": data.message,
            "notification_type": data.notification_type,
            "priority": data.priority,
            "user_id": data.user_id,
            "organization_id": data.organization_id,
            "action_url": data.action_url,
            "action_label": data.action_label,
            "related_entity_type": data.related_entity_type,
            "related_entity_id": data.related_entity_id,
            "channels": [c.value for c in channels_to_deliver],
            "metadata_": data.metadata,
        })
        
        logger.info(
            "notification_created",
            notification_id=str(notification.id),
            user_id=str(data.user_id),
            type=data.notification_type.value,
            channels=[c.value for c in channels_to_deliver],
        )
        
        # Queue email/Slack delivery (async workers would handle this)
        # TODO: Integrate with email service and Slack integration
        
        return notification
    
    async def notify_task_completed(
        self,
        user_id: UUID,
        task_id: UUID,
        task_title: str,
        org_id: Optional[UUID] = None,
    ) -> Optional[Notification]:
        """Helper: Create task completed notification."""
        return await self.notify(NotificationCreate(
            title="Task Completed",
            message=f"Task '{task_title}' has completed successfully.",
            notification_type=NotificationType.TASK_COMPLETED,
            priority=NotificationPriority.NORMAL,
            user_id=user_id,
            organization_id=org_id,
            action_url=f"/tasks/{task_id}",
            action_label="View Task",
            related_entity_type="task",
            related_entity_id=task_id,
        ))
    
    async def notify_task_failed(
        self,
        user_id: UUID,
        task_id: UUID,
        task_title: str,
        error: str,
        org_id: Optional[UUID] = None,
    ) -> Optional[Notification]:
        """Helper: Create task failed notification."""
        return await self.notify(NotificationCreate(
            title="Task Failed",
            message=f"Task '{task_title}' has failed: {error[:100]}",
            notification_type=NotificationType.TASK_FAILED,
            priority=NotificationPriority.HIGH,
            user_id=user_id,
            organization_id=org_id,
            action_url=f"/tasks/{task_id}",
            action_label="View Details",
            related_entity_type="task",
            related_entity_id=task_id,
            channels=[NotificationChannel.IN_APP, NotificationChannel.EMAIL],
        ))
    
    async def notify_approval_requested(
        self,
        user_id: UUID,
        approval_id: UUID,
        title: str,
        urgency: str,
        org_id: Optional[UUID] = None,
    ) -> Optional[Notification]:
        """Helper: Create approval requested notification."""
        priority = NotificationPriority.URGENT if urgency == "critical" else NotificationPriority.HIGH
        
        return await self.notify(NotificationCreate(
            title="Approval Required",
            message=f"Your approval is needed for: {title}",
            notification_type=NotificationType.APPROVAL_REQUESTED,
            priority=priority,
            user_id=user_id,
            organization_id=org_id,
            action_url=f"/approvals/{approval_id}",
            action_label="Review",
            related_entity_type="approval",
            related_entity_id=approval_id,
            channels=[NotificationChannel.IN_APP, NotificationChannel.EMAIL],
        ))
    
    # =========================================================================
    # GET NOTIFICATIONS
    # =========================================================================
    
    async def get_notifications(
        self,
        user: User,
        *,
        page: int = 1,
        page_size: int = 20,
        is_read: Optional[bool] = None,
        notification_type: Optional[NotificationType] = None,
        priority: Optional[NotificationPriority] = None,
        organization_id: Optional[UUID] = None,
    ) -> Tuple[Sequence[Notification], int]:
        """
        Get user's notifications.
        
        Args:
            user: Current user
            + filtering options
            
        Returns:
            Tuple of (notifications, total count)
        """
        skip = (page - 1) * page_size
        
        notifications = await self.notification_repo.get_user_notifications(
            user.id,
            skip=skip,
            limit=page_size,
            is_read=is_read,
            notification_type=notification_type,
            priority=priority,
            organization_id=organization_id,
        )
        
        total = await self.notification_repo.count_user_notifications(
            user.id,
            is_read=is_read,
            notification_type=notification_type,
            priority=priority,
        )
        
        return notifications, total
    
    async def get_notification(
        self,
        notification_id: UUID,
        user: User,
    ) -> Optional[Notification]:
        """Get a specific notification (with ownership check)."""
        notification = await self.notification_repo.get(notification_id)
        
        if not notification:
            return None
        
        if notification.user_id != user.id:
            raise ForbiddenException("Cannot access another user's notification")
        
        return notification
    
    async def get_unread_count(
        self,
        user: User,
    ) -> dict:
        """
        Get unread notification counts.
        
        Returns:
            Dict with total, by_priority, by_type counts
        """
        total = await self.notification_repo.count_unread(user.id)
        by_priority = await self.notification_repo.count_unread_by_priority(user.id)
        by_type = await self.notification_repo.count_unread_by_type(user.id)
        
        return {
            "total_unread": total,
            "by_priority": by_priority,
            "by_type": by_type,
        }
    
    # =========================================================================
    # MARK AS READ
    # =========================================================================
    
    async def mark_read(
        self,
        notification_ids: list[UUID],
        user: User,
    ) -> int:
        """
        Mark notifications as read.
        
        Args:
            notification_ids: IDs to mark
            user: Current user
            
        Returns:
            Number of notifications updated
        """
        count = await self.notification_repo.mark_read(user.id, notification_ids)
        
        if count > 0:
            logger.info(
                "notifications_marked_read",
                user_id=str(user.id),
                count=count,
            )
        
        return count
    
    async def mark_all_read(
        self,
        user: User,
        *,
        notification_type: Optional[NotificationType] = None,
        before: Optional[datetime] = None,
    ) -> int:
        """
        Mark all notifications as read.
        
        Args:
            user: Current user
            notification_type: Optionally filter by type
            before: Optionally filter by time
            
        Returns:
            Number of notifications updated
        """
        count = await self.notification_repo.mark_all_read(
            user.id,
            notification_type=notification_type,
            before=before,
        )
        
        if count > 0:
            logger.info(
                "all_notifications_marked_read",
                user_id=str(user.id),
                count=count,
            )
        
        return count
    
    # =========================================================================
    # DISMISS
    # =========================================================================
    
    async def dismiss(
        self,
        notification_ids: list[UUID],
        user: User,
    ) -> int:
        """
        Dismiss (archive) notifications.
        
        Args:
            notification_ids: IDs to dismiss
            user: Current user
            
        Returns:
            Number of notifications dismissed
        """
        count = await self.notification_repo.dismiss(user.id, notification_ids)
        
        if count > 0:
            logger.info(
                "notifications_dismissed",
                user_id=str(user.id),
                count=count,
            )
        
        return count
    
    # =========================================================================
    # PREFERENCES
    # =========================================================================
    
    async def get_preferences(
        self,
        user: User,
    ) -> Sequence[NotificationPreference]:
        """Get all notification preferences for user."""
        return await self.preference_repo.get_user_preferences(user.id)
    
    async def update_preference(
        self,
        user: User,
        notification_type: NotificationType,
        *,
        in_app_enabled: Optional[bool] = None,
        email_enabled: Optional[bool] = None,
        slack_enabled: Optional[bool] = None,
        minimum_priority: Optional[NotificationPriority] = None,
    ) -> NotificationPreference:
        """Update a notification preference."""
        pref = await self.preference_repo.set_preference(
            user.id,
            notification_type,
            in_app_enabled=in_app_enabled,
            email_enabled=email_enabled,
            slack_enabled=slack_enabled,
            minimum_priority=minimum_priority,
        )
        
        logger.info(
            "notification_preference_updated",
            user_id=str(user.id),
            type=notification_type.value,
        )
        
        return pref
    
    async def bulk_update_preferences(
        self,
        user: User,
        preferences: list[dict],
    ) -> list[NotificationPreference]:
        """Bulk update notification preferences."""
        results = []
        
        for pref_data in preferences:
            pref = await self.update_preference(
                user,
                pref_data["notification_type"],
                in_app_enabled=pref_data.get("in_app_enabled"),
                email_enabled=pref_data.get("email_enabled"),
                slack_enabled=pref_data.get("slack_enabled"),
                minimum_priority=pref_data.get("minimum_priority"),
            )
            results.append(pref)
        
        return results
