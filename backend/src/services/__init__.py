"""
Services Package - Business logic layer.

This package contains service classes that implement business logic.
Services sit between the API layer (routes) and the data layer (repositories),
orchestrating operations and enforcing business rules.

Pattern:
    API Route -> Service -> Repository -> Database

Usage:
    from src.services import AuthService, UserService, OrganizationService
    
    async def login_user(db: AsyncSession, email: str, password: str):
        auth_service = AuthService(db)
        user, tokens = await auth_service.login(email, password)
        return tokens
"""

from src.services.base import BaseService
from src.services.auth import AuthService
from src.services.user import UserService
from src.services.organization import OrganizationService
from src.services.agent import AgentService
from src.services.task import TaskService
from src.services.approval import ApprovalService
from src.services.schedule import ScheduleService
from src.services.notification import NotificationService
from src.services.analytics import AnalyticsService

__all__ = [
    "BaseService",
    "AuthService",
    "UserService",
    "OrganizationService",
    "AgentService",
    "TaskService",
    "ApprovalService",
    "ScheduleService",
    "NotificationService",
    "AnalyticsService",
]
