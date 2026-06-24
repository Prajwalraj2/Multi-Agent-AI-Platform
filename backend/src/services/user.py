"""
User Service - Business logic for user management.

WHAT:
    Service class for user management operations beyond authentication.
    Handles user CRUD, profile updates, and admin user management.

WHY:
    - Separation: User management separate from auth flows
    - Authorization: Enforce who can view/edit which users
    - Business Rules: Apply user-related constraints and validations
    - Admin Functions: Support admin panel user management

WHAT IT DOES:
    - get_user(): Fetch user with access checks
    - list_users(): Paginated user listing for admin
    - update_user(): Admin user updates
    - delete_user(): Soft-delete user account
    - update_profile(): Self-service profile updates
"""

import structlog
from typing import Optional, Sequence, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import (
    BadRequestException,
    NotFoundException,
    ForbiddenException,
    ConflictException,
)
from src.core.security import hash_password
from src.models.user import User
from src.repositories.user import UserRepository
from src.schemas.user import (
    UserCreate,
    UserUpdate,
    ProfileUpdate,
    UserResponse,
    UserFilterParams,
)
from src.services.base import BaseService

logger = structlog.get_logger()


class UserService(BaseService[User, UserRepository]):
    """
    Service for user management operations.
    
    Provides:
    - User listing with search and filters (admin)
    - User CRUD operations (admin)
    - Profile self-service updates
    - User deactivation/deletion
    """
    
    def __init__(self, db: AsyncSession):
        """
        Initialize user service.
        
        Args:
            db: Async database session
        """
        super().__init__(UserRepository(db))
        self.user_repo = self.repository
    
    # =========================================================================
    # READ OPERATIONS
    # =========================================================================
    
    async def get_user(
        self,
        user_id: UUID,
        requesting_user: Optional[User] = None,
    ) -> Optional[User]:
        """
        Get user by ID with optional access check.
        
        Args:
            user_id: The UUID of the user to fetch
            requesting_user: The user making the request (for auth checks)
            
        Returns:
            User if found and accessible, None otherwise
        """
        user = await self.user_repo.get(user_id)
        
        if not user:
            return None
        
        # If requesting user is provided, check access
        if requesting_user:
            # Users can view themselves, superusers can view anyone
            if requesting_user.id != user_id and not requesting_user.is_superuser:
                # In a full implementation, you might check organization membership
                return None
        
        return user
    
    async def list_users(
        self,
        *,
        filters: Optional[UserFilterParams] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[Sequence[User], int]:
        """
        List users with filtering and pagination.
        
        Admin-only operation for user management.
        
        Args:
            filters: Filter parameters (search, status filters)
            page: Page number (1-indexed)
            page_size: Number of users per page
            
        Returns:
            Tuple of (users list, total count)
        """
        skip = (page - 1) * page_size
        
        # Build filter kwargs
        filter_kwargs = {}
        if filters:
            if filters.search:
                filter_kwargs["search"] = filters.search
            if filters.is_active is not None:
                filter_kwargs["is_active"] = filters.is_active
            if filters.is_verified is not None:
                filter_kwargs["is_verified"] = filters.is_verified
            if filters.is_superuser is not None:
                filter_kwargs["is_superuser"] = filters.is_superuser
        
        # Fetch users and count
        users = await self.user_repo.search_users(
            skip=skip,
            limit=page_size,
            **filter_kwargs,
        )
        
        total = await self.user_repo.count_users(**filter_kwargs)
        
        return users, total
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email address.
        
        Args:
            email: Email address to search for
            
        Returns:
            User if found, None otherwise
        """
        return await self.user_repo.get_by_email(email)
    
    # =========================================================================
    # CREATE OPERATIONS (Admin)
    # =========================================================================
    
    async def create_user(
        self,
        data: UserCreate,
        created_by: Optional[User] = None,
    ) -> User:
        """
        Create a new user (admin operation).
        
        Unlike registration, this allows setting all user fields including
        status flags. Use for admin user creation or bulk imports.
        
        Args:
            data: User creation data
            created_by: Admin user creating the account (for audit)
            
        Returns:
            Created user instance
            
        Raises:
            ConflictException: If email is already registered
        """
        # Check for existing email
        if await self.user_repo.email_exists(data.email):
            raise ConflictException("Email is already registered")
        
        # Create user
        user = await self.user_repo.create({
            "email": data.email.lower(),
            "hashed_password": hash_password(data.password),
            "full_name": data.full_name,
            "is_active": data.is_active,
            "is_verified": data.is_verified,
            "is_superuser": data.is_superuser,
        })
        
        logger.info(
            "user_created_by_admin",
            user_id=str(user.id),
            created_by=str(created_by.id) if created_by else None,
        )
        
        return user
    
    # =========================================================================
    # UPDATE OPERATIONS
    # =========================================================================
    
    async def update_user(
        self,
        user_id: UUID,
        data: UserUpdate,
        updated_by: Optional[User] = None,
    ) -> Optional[User]:
        """
        Update user fields (admin operation).
        
        Allows updating any user field including status flags.
        Only non-None fields in data will be updated.
        
        Args:
            user_id: ID of user to update
            data: Update data (partial)
            updated_by: Admin user making the update (for audit)
            
        Returns:
            Updated user if found, None otherwise
            
        Raises:
            ConflictException: If changing email to one that exists
        """
        user = await self.user_repo.get(user_id)
        if not user:
            return None
        
        # Build update dict from provided fields
        update_data = {}
        
        if data.email is not None and data.email.lower() != user.email.lower():
            # Check new email doesn't exist
            if await self.user_repo.email_exists(data.email):
                raise ConflictException("Email is already registered")
            update_data["email"] = data.email.lower()
        
        if data.password is not None:
            update_data["hashed_password"] = hash_password(data.password)
        
        if data.full_name is not None:
            update_data["full_name"] = data.full_name
        
        if data.avatar_url is not None:
            update_data["avatar_url"] = data.avatar_url
        
        if data.bio is not None:
            update_data["bio"] = data.bio
        
        if data.is_active is not None:
            update_data["is_active"] = data.is_active
        
        if data.is_verified is not None:
            update_data["is_verified"] = data.is_verified
        
        if data.is_superuser is not None:
            update_data["is_superuser"] = data.is_superuser
        
        if not update_data:
            return user  # Nothing to update
        
        updated_user = await self.user_repo.update(
            db_obj=user,
            obj_in=update_data,
        )
        
        logger.info(
            "user_updated_by_admin",
            user_id=str(user_id),
            updated_by=str(updated_by.id) if updated_by else None,
            fields=list(update_data.keys()),
        )
        
        return updated_user
    
    async def update_profile(
        self,
        user: User,
        data: ProfileUpdate,
    ) -> User:
        """
        Update user's own profile (self-service).
        
        Limited to profile fields only - cannot change email, password,
        or status flags through this method.
        
        Args:
            user: The user updating their profile
            data: Profile update data
            
        Returns:
            Updated user instance
        """
        update_data = {}
        
        if data.full_name is not None:
            update_data["full_name"] = data.full_name
        
        if data.avatar_url is not None:
            update_data["avatar_url"] = data.avatar_url
        
        if data.bio is not None:
            update_data["bio"] = data.bio
        
        if not update_data:
            return user  # Nothing to update
        
        updated_user = await self.user_repo.update(
            db_obj=user,
            obj_in=update_data,
        )
        
        logger.info("profile_updated", user_id=str(user.id))
        
        return updated_user
    
    # =========================================================================
    # DELETE OPERATIONS
    # =========================================================================
    
    async def delete_user(
        self,
        user_id: UUID,
        deleted_by: Optional[User] = None,
        hard_delete: bool = False,
    ) -> bool:
        """
        Delete a user account.
        
        By default performs soft-delete (sets deleted_at). Use hard_delete=True
        for permanent deletion (use with caution).
        
        Args:
            user_id: ID of user to delete
            deleted_by: Admin user performing deletion (for audit)
            hard_delete: If True, permanently delete the record
            
        Returns:
            True if user was deleted, False if not found
        """
        if hard_delete:
            result = await self.user_repo.hard_delete(user_id)
        else:
            result = await self.user_repo.delete(user_id)
        
        if result:
            logger.info(
                "user_deleted",
                user_id=str(user_id),
                deleted_by=str(deleted_by.id) if deleted_by else None,
                hard_delete=hard_delete,
            )
        
        return result
    
    async def deactivate_user(
        self,
        user_id: UUID,
        deactivated_by: Optional[User] = None,
    ) -> Optional[User]:
        """
        Deactivate a user account (soft disable).
        
        Sets is_active=False, preventing login but keeping data.
        
        Args:
            user_id: ID of user to deactivate
            deactivated_by: Admin user performing deactivation
            
        Returns:
            Updated user if found, None otherwise
        """
        user = await self.user_repo.get(user_id)
        if not user:
            return None
        
        updated_user = await self.user_repo.update(
            db_obj=user,
            obj_in={"is_active": False},
        )
        
        logger.info(
            "user_deactivated",
            user_id=str(user_id),
            deactivated_by=str(deactivated_by.id) if deactivated_by else None,
        )
        
        return updated_user
    
    async def activate_user(
        self,
        user_id: UUID,
        activated_by: Optional[User] = None,
    ) -> Optional[User]:
        """
        Reactivate a deactivated user account.
        
        Args:
            user_id: ID of user to activate
            activated_by: Admin user performing activation
            
        Returns:
            Updated user if found, None otherwise
        """
        user = await self.user_repo.get(user_id)
        if not user:
            return None
        
        updated_user = await self.user_repo.update(
            db_obj=user,
            obj_in={"is_active": True},
        )
        
        logger.info(
            "user_activated",
            user_id=str(user_id),
            activated_by=str(activated_by.id) if activated_by else None,
        )
        
        return updated_user
