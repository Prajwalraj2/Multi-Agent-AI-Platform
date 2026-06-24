"""
Base Service - Common business logic patterns.

WHAT:
    Base class for service layer that wraps repositories and adds
    business logic. Services are the heart of the application where
    business rules are enforced.

WHY:
    - Separation of Concerns: Business logic separate from data access and API
    - Single Responsibility: Each service handles one domain
    - Testability: Easy to test business logic in isolation
    - Reusability: Same logic can be used by API, workers, CLI, etc.

WHAT IT DOES:
    - Provides common CRUD operations that delegate to repositories
    - Defines interface for consistent service implementation
    - Handles cross-cutting concerns like logging
"""

from typing import Any, Generic, Optional, Sequence, TypeVar
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.repositories.base import BaseRepository

# Type variables for generic service
ModelType = TypeVar("ModelType")
RepositoryType = TypeVar("RepositoryType", bound=BaseRepository)


class BaseService(Generic[ModelType, RepositoryType]):
    """
    Base service class with common CRUD operations.
    
    This class should be subclassed for each domain, providing the
    model and repository types. Example:
    
        class UserService(BaseService[User, UserRepository]):
            def __init__(self, db: AsyncSession):
                super().__init__(UserRepository(db))
    
    Services should add domain-specific business logic as additional methods.
    The base methods provide simple pass-through to the repository.
    
    Attributes:
        repository: The repository instance for database operations
    """
    
    def __init__(self, repository: RepositoryType):
        """
        Initialize the service with a repository.
        
        Args:
            repository: The repository instance for data access
        """
        self.repository = repository
    
    @property
    def db(self) -> AsyncSession:
        """Get the database session from the repository."""
        return self.repository.db
    
    # =========================================================================
    # READ OPERATIONS
    # =========================================================================
    
    async def get(self, id: UUID) -> Optional[ModelType]:
        """
        Get a single record by ID.
        
        Override this method to add business logic checks like:
        - Access control validation
        - Soft delete filtering
        - Related data loading
        
        Args:
            id: The UUID of the record
            
        Returns:
            The model instance if found, None otherwise
        """
        return await self.repository.get(id)
    
    async def get_multi(
        self,
        *,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[dict[str, Any]] = None,
    ) -> Sequence[ModelType]:
        """
        Get multiple records with pagination and filtering.
        
        Override to add default filters (e.g., organization context).
        
        Args:
            skip: Number of records to skip
            limit: Maximum records to return
            filters: Filter criteria as field=value dict
            
        Returns:
            Sequence of matching model instances
        """
        return await self.repository.get_multi(
            skip=skip,
            limit=limit,
            filters=filters,
        )
    
    async def exists(self, id: UUID) -> bool:
        """
        Check if a record exists.
        
        Args:
            id: The UUID to check
            
        Returns:
            True if record exists, False otherwise
        """
        return await self.repository.exists(id)
    
    async def count(
        self,
        filters: Optional[dict[str, Any]] = None,
    ) -> int:
        """
        Count records matching criteria.
        
        Args:
            filters: Filter criteria as field=value dict
            
        Returns:
            Number of matching records
        """
        return await self.repository.count(filters=filters)
    
    # =========================================================================
    # WRITE OPERATIONS
    # =========================================================================
    
    async def create(self, obj_in: dict[str, Any]) -> ModelType:
        """
        Create a new record.
        
        Override to add:
        - Data transformation
        - Validation
        - Side effects (events, notifications, etc.)
        
        Args:
            obj_in: Dictionary of field values
            
        Returns:
            The created model instance
        """
        return await self.repository.create(obj_in)
    
    async def update(
        self,
        *,
        id: UUID,
        obj_in: dict[str, Any],
    ) -> Optional[ModelType]:
        """
        Update an existing record.
        
        Override to add:
        - Permission checks
        - Validation
        - Audit logging
        
        Args:
            id: The UUID of the record to update
            obj_in: Dictionary of fields to update
            
        Returns:
            The updated model instance, or None if not found
        """
        db_obj = await self.repository.get(id)
        if not db_obj:
            return None
        return await self.repository.update(db_obj=db_obj, obj_in=obj_in)
    
    async def delete(self, id: UUID) -> bool:
        """
        Delete a record.
        
        Override to add:
        - Permission checks
        - Cascade handling
        - Audit logging
        
        Args:
            id: The UUID of the record to delete
            
        Returns:
            True if deleted, False if not found
        """
        return await self.repository.delete(id)
