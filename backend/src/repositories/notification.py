"""
Notification Repository - Database operations for Notification model.

WHAT:
    Repository class for notification database operations.
    Handles all direct database interactions for notifications.

WHY:
    - User Scoped: All queries filter by user
    - Performance: Optimized queries for notification feed
    - Batch Operations: Mark multiple as read efficiently

WHAT IT DOES:
    - CRUD operations (inherited from BaseRepository)
    - Get user's notifications with filtering
    - Count unread notifications
    - Batch mark as read/dismissed
"""

from datetime import datetime, timezone
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.notification import (
    Notification,
    NotificationPreference,
    NotificationType,
    NotificationPriority,
)
from src.repositories.base import BaseRepository


class NotificationRepository(BaseRepository[Notification]):
    """
    Repository for Notification model database operations.
    
    Provides:
    - Standard CRUD operations (inherited)
    - User-scoped queries
    - Unread counts
    - Batch operations
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize Notification repository."""
        super().__init__(Notification, db)
    
    # =========================================================================
    # USER QUERIES
    # =========================================================================
    
    async def get_user_notifications(
        self,
        user_id: UUID,
        *,
        skip: int = 0,
        limit: int = 50,
        is_read: Optional[bool] = None,
        notification_type: Optional[NotificationType] = None,
        priority: Optional[NotificationPriority] = None,
        organization_id: Optional[UUID] = None,
        include_dismissed: bool = False,
    ) -> Sequence[Notification]:
        """
        Get notifications for a user.
        
        Args:
            user_id: User ID
            skip: Pagination offset
            limit: Max results
            is_read: Filter by read status
            notification_type: Filter by type
            priority: Filter by priority
            organization_id: Filter by organization
            include_dismissed: Include dismissed notifications
            
        Returns:
            List of notifications (newest first)
        """
        query = select(Notification).where(Notification.user_id == user_id)
        
        if not include_dismissed:
            query = query.where(Notification.is_dismissed == False)
        
        if is_read is not None:
            query = query.where(Notification.is_read == is_read)
        
        if notification_type:
            query = query.where(Notification.notification_type == notification_type)
        
        if priority:
            query = query.where(Notification.priority == priority)
        
        if organization_id:
            query = query.where(Notification.organization_id == organization_id)
        
        query = query.order_by(Notification.created_at.desc()).offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def count_user_notifications(
        self,
        user_id: UUID,
        *,
        is_read: Optional[bool] = None,
        notification_type: Optional[NotificationType] = None,
        priority: Optional[NotificationPriority] = None,
        include_dismissed: bool = False,
    ) -> int:
        """Count notifications for a user."""
        query = select(func.count()).select_from(Notification).where(
            Notification.user_id == user_id
        )
        
        if not include_dismissed:
            query = query.where(Notification.is_dismissed == False)
        
        if is_read is not None:
            query = query.where(Notification.is_read == is_read)
        
        if notification_type:
            query = query.where(Notification.notification_type == notification_type)
        
        if priority:
            query = query.where(Notification.priority == priority)
        
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    # =========================================================================
    # UNREAD COUNTS
    # =========================================================================
    
    async def count_unread(self, user_id: UUID) -> int:
        """Count unread notifications for a user."""
        return await self.count_user_notifications(user_id, is_read=False)
    
    async def count_unread_by_priority(
        self,
        user_id: UUID,
    ) -> dict[str, int]:
        """Count unread notifications grouped by priority."""
        query = (
            select(Notification.priority, func.count())
            .where(
                Notification.user_id == user_id,
                Notification.is_read == False,
                Notification.is_dismissed == False,
            )
            .group_by(Notification.priority)
        )
        
        result = await self.db.execute(query)
        return {row[0].value: row[1] for row in result.all()}
    
    async def count_unread_by_type(
        self,
        user_id: UUID,
    ) -> dict[str, int]:
        """Count unread notifications grouped by type."""
        query = (
            select(Notification.notification_type, func.count())
            .where(
                Notification.user_id == user_id,
                Notification.is_read == False,
                Notification.is_dismissed == False,
            )
            .group_by(Notification.notification_type)
        )
        
        result = await self.db.execute(query)
        return {row[0].value: row[1] for row in result.all()}
    
    # =========================================================================
    # MARK AS READ
    # =========================================================================
    
    async def mark_read(
        self,
        user_id: UUID,
        notification_ids: list[UUID],
    ) -> int:
        """
        Mark specific notifications as read.
        
        Args:
            user_id: User ID (for security)
            notification_ids: IDs to mark
            
        Returns:
            Number of notifications updated
        """
        now = datetime.now(timezone.utc)
        
        stmt = (
            update(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.id.in_(notification_ids),
                Notification.is_read == False,
            )
            .values(is_read=True, read_at=now)
        )
        
        result = await self.db.execute(stmt)
        await self.db.commit()
        return result.rowcount
    
    async def mark_all_read(
        self,
        user_id: UUID,
        *,
        notification_type: Optional[NotificationType] = None,
        before: Optional[datetime] = None,
    ) -> int:
        """
        Mark all notifications as read.
        
        Args:
            user_id: User ID
            notification_type: Optionally filter by type
            before: Optionally filter by created_at
            
        Returns:
            Number of notifications updated
        """
        now = datetime.now(timezone.utc)
        
        conditions = [
            Notification.user_id == user_id,
            Notification.is_read == False,
        ]
        
        if notification_type:
            conditions.append(Notification.notification_type == notification_type)
        
        if before:
            conditions.append(Notification.created_at < before)
        
        stmt = (
            update(Notification)
            .where(and_(*conditions))
            .values(is_read=True, read_at=now)
        )
        
        result = await self.db.execute(stmt)
        await self.db.commit()
        return result.rowcount
    
    # =========================================================================
    # DISMISS
    # =========================================================================
    
    async def dismiss(
        self,
        user_id: UUID,
        notification_ids: list[UUID],
    ) -> int:
        """
        Dismiss (archive) specific notifications.
        
        Args:
            user_id: User ID
            notification_ids: IDs to dismiss
            
        Returns:
            Number of notifications updated
        """
        now = datetime.now(timezone.utc)
        
        stmt = (
            update(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.id.in_(notification_ids),
                Notification.is_dismissed == False,
            )
            .values(
                is_dismissed=True,
                dismissed_at=now,
                is_read=True,
                read_at=func.coalesce(Notification.read_at, now),
            )
        )
        
        result = await self.db.execute(stmt)
        await self.db.commit()
        return result.rowcount
    
    # =========================================================================
    # ENTITY QUERIES
    # =========================================================================
    
    async def get_by_entity(
        self,
        user_id: UUID,
        entity_type: str,
        entity_id: UUID,
    ) -> Sequence[Notification]:
        """Get notifications for a specific entity."""
        query = (
            select(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.related_entity_type == entity_type,
                Notification.related_entity_id == entity_id,
            )
            .order_by(Notification.created_at.desc())
        )
        
        result = await self.db.execute(query)
        return result.scalars().all()


class NotificationPreferenceRepository(BaseRepository[NotificationPreference]):
    """
    Repository for NotificationPreference model.
    
    Handles user notification preferences.
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize NotificationPreference repository."""
        super().__init__(NotificationPreference, db)
    
    async def get_user_preferences(
        self,
        user_id: UUID,
    ) -> Sequence[NotificationPreference]:
        """Get all preferences for a user."""
        query = (
            select(NotificationPreference)
            .where(NotificationPreference.user_id == user_id)
            .order_by(NotificationPreference.notification_type)
        )
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_preference(
        self,
        user_id: UUID,
        notification_type: NotificationType,
    ) -> Optional[NotificationPreference]:
        """Get specific preference for a user and type."""
        query = select(NotificationPreference).where(
            NotificationPreference.user_id == user_id,
            NotificationPreference.notification_type == notification_type,
        )
        
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def set_preference(
        self,
        user_id: UUID,
        notification_type: NotificationType,
        *,
        in_app_enabled: Optional[bool] = None,
        email_enabled: Optional[bool] = None,
        slack_enabled: Optional[bool] = None,
        minimum_priority: Optional[NotificationPriority] = None,
    ) -> NotificationPreference:
        """
        Set notification preference (upsert).
        
        Creates if doesn't exist, updates if exists.
        """
        existing = await self.get_preference(user_id, notification_type)
        
        if existing:
            if in_app_enabled is not None:
                existing.in_app_enabled = in_app_enabled
            if email_enabled is not None:
                existing.email_enabled = email_enabled
            if slack_enabled is not None:
                existing.slack_enabled = slack_enabled
            if minimum_priority is not None:
                existing.minimum_priority = minimum_priority
            
            await self.db.commit()
            await self.db.refresh(existing)
            return existing
        
        # Create new preference
        pref = NotificationPreference(
            user_id=user_id,
            notification_type=notification_type,
            in_app_enabled=in_app_enabled if in_app_enabled is not None else True,
            email_enabled=email_enabled if email_enabled is not None else True,
            slack_enabled=slack_enabled if slack_enabled is not None else False,
            minimum_priority=minimum_priority or NotificationPriority.LOW,
        )
        
        self.db.add(pref)
        await self.db.commit()
        await self.db.refresh(pref)
        return pref
    
    async def should_notify(
        self,
        user_id: UUID,
        notification_type: NotificationType,
        priority: NotificationPriority,
        channel: str,
    ) -> bool:
        """
        Check if user should receive notification via channel.
        
        Args:
            user_id: User ID
            notification_type: Type of notification
            priority: Priority level
            channel: Delivery channel (in_app, email, slack)
            
        Returns:
            True if notification should be sent
        """
        pref = await self.get_preference(user_id, notification_type)
        
        if not pref:
            # Default: allow in_app and email
            return channel in ("in_app", "email")
        
        # Check priority threshold
        priority_order = {
            NotificationPriority.LOW: 0,
            NotificationPriority.NORMAL: 1,
            NotificationPriority.HIGH: 2,
            NotificationPriority.URGENT: 3,
        }
        
        if priority_order[priority] < priority_order[pref.minimum_priority]:
            return False
        
        # Check channel setting
        if channel == "in_app":
            return pref.in_app_enabled
        elif channel == "email":
            return pref.email_enabled
        elif channel == "slack":
            return pref.slack_enabled
        
        return False
