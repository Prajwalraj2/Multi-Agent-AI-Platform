"""
Repositories Package - Database access layer.

This package contains repository classes that handle all direct database
operations. Repositories abstract the SQLAlchemy queries from the service
layer, providing a clean interface for data access.

Pattern:
    - BaseRepository: Generic CRUD operations
    - ModelRepository: Model-specific operations extending BaseRepository

Usage:
    from src.repositories import UserRepository
    
    async def get_user_service(db: AsyncSession):
        repo = UserRepository(db)
        user = await repo.get_by_email("user@example.com")
"""

from src.repositories.base import BaseRepository
from src.repositories.user import UserRepository

__all__ = [
    "BaseRepository",
    "UserRepository",
]
