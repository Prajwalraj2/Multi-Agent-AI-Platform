"""
Base Repository - Generic CRUD operations for database models.

WHAT:
    A generic repository class that provides common database operations
    (Create, Read, Update, Delete) for any SQLAlchemy model. Uses Python
    generics to ensure type safety across all model-specific repositories.

WHY:
    - DRY Principle: Avoid repeating the same CRUD code in every repository
    - Type Safety: Generic types ensure correct model usage at compile time
    - Consistency: All repositories have the same interface and behavior
    - Testability: Easy to mock for unit testing services
    - Maintainability: Fix bugs in one place, benefit everywhere

WHAT IT DOES:
    - get(): Fetch a single record by ID
    - get_multi(): Fetch multiple records with filtering and pagination
    - create(): Insert a new record
    - update(): Update an existing record (partial update support)
    - delete(): Remove a record (supports soft delete)
    - exists(): Check if a record exists
    - count(): Count records matching filters
"""

from typing import Any, Generic, Optional, Sequence, Type, TypeVar
from uuid import UUID

from sqlalchemy import func, select, update as sa_update, delete as sa_delete
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.base import Base

# Type variable for SQLAlchemy models - must be a subclass of Base
ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """
    Generic repository for CRUD operations.
    
    This class should be subclassed for each model, providing the model
    class as a type argument. Example:
    
        class UserRepository(BaseRepository[User]):
            def __init__(self, db: AsyncSession):
                super().__init__(User, db)
    
    Attributes:
        model: The SQLAlchemy model class
        db: The async database session
    """
    
    def __init__(self, model: Type[ModelType], db: AsyncSession):
        """
        Initialize the repository.
        
        Args:
            model: The SQLAlchemy model class to operate on
            db: The async database session for queries
        """
        self.model = model
        self.db = db
    
    # =========================================================================
    # READ OPERATIONS
    # =========================================================================
    
    async def get(self, id: UUID) -> Optional[ModelType]:
        """
        Fetch a single record by its ID.
        
        Args:
            id: The UUID primary key of the record
            
        Returns:
            The model instance if found, None otherwise
        """
        query = select(self.model).where(self.model.id == id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_multi(
        self,
        *,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[dict[str, Any]] = None,
        order_by: Optional[str] = None,
        order_desc: bool = False,
    ) -> Sequence[ModelType]:
        """
        Fetch multiple records with optional filtering and pagination.
        
        Args:
            skip: Number of records to skip (for pagination)
            limit: Maximum number of records to return
            filters: Dictionary of field=value filters to apply
            order_by: Field name to order results by
            order_desc: If True, order descending
            
        Returns:
            Sequence of model instances matching the criteria
        """
        query = select(self.model)
        
        # Apply filters if provided
        if filters:
            for field, value in filters.items():
                if hasattr(self.model, field) and value is not None:
                    query = query.where(getattr(self.model, field) == value)
        
        # Apply ordering
        if order_by and hasattr(self.model, order_by):
            order_column = getattr(self.model, order_by)
            query = query.order_by(order_column.desc() if order_desc else order_column)
        else:
            # Default ordering by created_at descending (newest first)
            if hasattr(self.model, "created_at"):
                query = query.order_by(self.model.created_at.desc())
        
        # Apply pagination
        query = query.offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_by_field(
        self,
        field: str,
        value: Any,
    ) -> Optional[ModelType]:
        """
        Fetch a single record by any field value.
        
        Args:
            field: The field name to filter on
            value: The value to match
            
        Returns:
            The model instance if found, None otherwise
        """
        if not hasattr(self.model, field):
            raise ValueError(f"Model {self.model.__name__} has no field '{field}'")
        
        query = select(self.model).where(getattr(self.model, field) == value)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def exists(self, id: UUID) -> bool:
        """
        Check if a record exists by ID.
        
        More efficient than get() when you only need to check existence.
        
        Args:
            id: The UUID primary key to check
            
        Returns:
            True if record exists, False otherwise
        """
        query = select(func.count()).select_from(self.model).where(self.model.id == id)
        result = await self.db.execute(query)
        count = result.scalar()
        return count > 0
    
    async def count(
        self,
        filters: Optional[dict[str, Any]] = None,
    ) -> int:
        """
        Count records matching the given filters.
        
        Args:
            filters: Dictionary of field=value filters to apply
            
        Returns:
            Number of matching records
        """
        query = select(func.count()).select_from(self.model)
        
        if filters:
            for field, value in filters.items():
                if hasattr(self.model, field) and value is not None:
                    query = query.where(getattr(self.model, field) == value)
        
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    # =========================================================================
    # WRITE OPERATIONS
    # =========================================================================
    
    async def create(
        self,
        obj_in: dict[str, Any] | ModelType,
    ) -> ModelType:
        """
        Create a new record in the database.
        
        Args:
            obj_in: Either a dictionary of field values or a model instance
            
        Returns:
            The created model instance with generated ID and timestamps
        """
        if isinstance(obj_in, dict):
            db_obj = self.model(**obj_in)
        else:
            db_obj = obj_in
        
        self.db.add(db_obj)
        await self.db.commit()
        await self.db.refresh(db_obj)
        return db_obj
    
    async def update(
        self,
        *,
        db_obj: ModelType,
        obj_in: dict[str, Any],
    ) -> ModelType:
        """
        Update an existing record.
        
        Only fields present in obj_in will be updated (partial update).
        
        Args:
            db_obj: The existing model instance to update
            obj_in: Dictionary of fields to update
            
        Returns:
            The updated model instance
        """
        # Update only provided fields
        for field, value in obj_in.items():
            if hasattr(db_obj, field):
                setattr(db_obj, field, value)
        
        self.db.add(db_obj)
        await self.db.commit()
        await self.db.refresh(db_obj)
        return db_obj
    
    async def update_by_id(
        self,
        id: UUID,
        obj_in: dict[str, Any],
    ) -> Optional[ModelType]:
        """
        Update a record by ID without fetching first.
        
        More efficient when you don't need the object before update.
        
        Args:
            id: The UUID primary key of the record
            obj_in: Dictionary of fields to update
            
        Returns:
            The updated model instance, or None if not found
        """
        # Execute bulk update
        stmt = (
            sa_update(self.model)
            .where(self.model.id == id)
            .values(**obj_in)
            .returning(self.model)
        )
        result = await self.db.execute(stmt)
        await self.db.commit()
        return result.scalar_one_or_none()
    
    async def delete(self, id: UUID) -> bool:
        """
        Delete a record by ID.
        
        If the model has a 'deleted_at' field (soft delete), this will
        set that field instead of actually deleting the record.
        
        Args:
            id: The UUID primary key of the record to delete
            
        Returns:
            True if a record was deleted, False if not found
        """
        db_obj = await self.get(id)
        if not db_obj:
            return False
        
        # Check if model supports soft delete
        if hasattr(db_obj, "deleted_at"):
            from datetime import datetime, timezone
            db_obj.deleted_at = datetime.now(timezone.utc)
            await self.db.commit()
        else:
            await self.db.delete(db_obj)
            await self.db.commit()
        
        return True
    
    async def hard_delete(self, id: UUID) -> bool:
        """
        Permanently delete a record by ID.
        
        This always performs a real delete, even if soft delete is available.
        Use with caution - data cannot be recovered.
        
        Args:
            id: The UUID primary key of the record to delete
            
        Returns:
            True if a record was deleted, False if not found
        """
        stmt = sa_delete(self.model).where(self.model.id == id)
        result = await self.db.execute(stmt)
        await self.db.commit()
        return result.rowcount > 0
