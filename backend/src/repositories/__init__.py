"""
Repositories Package - Database access layer.

This package contains repository classes that handle all direct database
operations. Repositories abstract the SQLAlchemy queries from the service
layer, providing a clean interface for data access.

Pattern:
    - BaseRepository: Generic CRUD operations
    - ModelRepository: Model-specific operations extending BaseRepository

Usage:
    from src.repositories import UserRepository, OrganizationRepository
    
    async def get_user_service(db: AsyncSession):
        repo = UserRepository(db)
        user = await repo.get_by_email("user@example.com")
"""

from src.repositories.base import BaseRepository
from src.repositories.user import UserRepository
from src.repositories.organization import OrganizationRepository, MembershipRepository
from src.repositories.agent import AgentRepository, AgentVersionRepository
from src.repositories.task import TaskRepository, TaskLogRepository
from src.repositories.approval import ApprovalRepository
from src.repositories.schedule import ScheduleRepository, ScheduleRunRepository
from src.repositories.notification import (
    NotificationRepository,
    NotificationPreferenceRepository,
)
from src.repositories.analytics import AnalyticsRepository

__all__ = [
    "BaseRepository",
    "UserRepository",
    "OrganizationRepository",
    "MembershipRepository",
    "AgentRepository",
    "AgentVersionRepository",
    "TaskRepository",
    "TaskLogRepository",
    "ApprovalRepository",
    "ScheduleRepository",
    "ScheduleRunRepository",
    "NotificationRepository",
    "NotificationPreferenceRepository",
    "AnalyticsRepository",
]
