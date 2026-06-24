"""
Services Package - Business logic layer.

This package contains service classes that implement business logic.
Services sit between the API layer (routes) and the data layer (repositories),
orchestrating operations and enforcing business rules.

Pattern:
    API Route -> Service -> Repository -> Database

Usage:
    from src.services import AuthService, UserService
    
    async def login_user(db: AsyncSession, email: str, password: str):
        auth_service = AuthService(db)
        user, tokens = await auth_service.login(email, password)
        return tokens
"""

from src.services.base import BaseService
from src.services.auth import AuthService
from src.services.user import UserService

__all__ = [
    "BaseService",
    "AuthService",
    "UserService",
]
