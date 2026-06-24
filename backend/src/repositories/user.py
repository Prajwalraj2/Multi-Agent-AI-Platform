"""
User Repository - Database operations for User model.

WHAT:
    Repository class that extends BaseRepository with User-specific database
    operations. Handles all direct database interactions for user data.

WHY:
    - Encapsulation: All user database queries in one place
    - Reusability: Same queries used by multiple services
    - Security: Centralized handling of sensitive user data queries
    - Testing: Easy to mock for unit testing

WHAT IT DOES:
    - get_by_email(): Essential for login - find user by email
    - get_by_verification_token(): Email verification flow
    - get_by_reset_token(): Password reset flow
    - email_exists(): Registration duplicate check
    - update_last_login(): Track user activity
    - search_users(): Admin user search with text matching
"""

from datetime import datetime, timezone
from typing import Any, Optional, Sequence
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.user import User
from src.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """
    Repository for User model database operations.
    
    Extends BaseRepository with user-specific queries needed for:
    - Authentication (email lookup, password reset)
    - Email verification flow
    - User search and listing
    - Activity tracking
    """
    
    def __init__(self, db: AsyncSession):
        """
        Initialize User repository.
        
        Args:
            db: Async database session
        """
        super().__init__(User, db)
    
    # =========================================================================
    # AUTHENTICATION QUERIES
    # =========================================================================
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Fetch user by email address (case-insensitive).
        
        Primary method for user lookup during login.
        
        Args:
            email: The email address to search for
            
        Returns:
            User if found, None otherwise
        """
        query = select(User).where(func.lower(User.email) == email.lower())
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def email_exists(self, email: str) -> bool:
        """
        Check if an email address is already registered.
        
        Used during registration to prevent duplicate accounts.
        More efficient than get_by_email when you just need existence check.
        
        Args:
            email: The email address to check
            
        Returns:
            True if email is already registered
        """
        query = (
            select(func.count())
            .select_from(User)
            .where(func.lower(User.email) == email.lower())
        )
        result = await self.db.execute(query)
        count = result.scalar()
        return count > 0
    
    async def update_last_login(self, user_id: UUID) -> None:
        """
        Update the last_login_at timestamp for a user.
        
        Called after successful authentication to track user activity.
        
        Args:
            user_id: The ID of the user who logged in
        """
        user = await self.get(user_id)
        if user:
            user.last_login_at = datetime.now(timezone.utc)
            await self.db.commit()
    
    # =========================================================================
    # EMAIL VERIFICATION QUERIES
    # =========================================================================
    
    async def get_by_verification_token(self, token: str) -> Optional[User]:
        """
        Fetch user by email verification token.
        
        Used during email verification flow to find the user
        associated with a verification link.
        
        Args:
            token: The verification token from the email link
            
        Returns:
            User if token is valid and found, None otherwise
        """
        query = select(User).where(User.email_verification_token == token)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def set_email_verified(self, user_id: UUID) -> Optional[User]:
        """
        Mark a user's email as verified and clear the verification token.
        
        Called after successful email verification.
        
        Args:
            user_id: The ID of the user to verify
            
        Returns:
            Updated user if found, None otherwise
        """
        user = await self.get(user_id)
        if user:
            user.is_verified = True
            user.email_verification_token = None
            user.email_verification_sent_at = None
            await self.db.commit()
            await self.db.refresh(user)
        return user
    
    async def set_verification_token(
        self,
        user_id: UUID,
        token: str,
    ) -> Optional[User]:
        """
        Set email verification token for a user.
        
        Called when sending (or resending) verification email.
        
        Args:
            user_id: The ID of the user
            token: The generated verification token
            
        Returns:
            Updated user if found, None otherwise
        """
        user = await self.get(user_id)
        if user:
            user.email_verification_token = token
            user.email_verification_sent_at = datetime.now(timezone.utc)
            await self.db.commit()
            await self.db.refresh(user)
        return user
    
    # =========================================================================
    # PASSWORD RESET QUERIES
    # =========================================================================
    
    async def get_by_reset_token(self, token: str) -> Optional[User]:
        """
        Fetch user by password reset token.
        
        Used during password reset flow. Also checks that the token
        hasn't expired.
        
        Args:
            token: The reset token from the email link
            
        Returns:
            User if token is valid and not expired, None otherwise
        """
        query = select(User).where(
            User.password_reset_token == token,
            User.password_reset_expires_at > datetime.now(timezone.utc),
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def set_reset_token(
        self,
        user_id: UUID,
        token: str,
        expires_at: datetime,
    ) -> Optional[User]:
        """
        Set password reset token and expiry for a user.
        
        Called when user requests password reset.
        
        Args:
            user_id: The ID of the user
            token: The generated reset token
            expires_at: When the token expires (typically 1 hour)
            
        Returns:
            Updated user if found, None otherwise
        """
        user = await self.get(user_id)
        if user:
            user.password_reset_token = token
            user.password_reset_expires_at = expires_at
            await self.db.commit()
            await self.db.refresh(user)
        return user
    
    async def clear_reset_token(self, user_id: UUID) -> Optional[User]:
        """
        Clear password reset token after successful reset.
        
        Important security measure - tokens should be single-use.
        
        Args:
            user_id: The ID of the user
            
        Returns:
            Updated user if found, None otherwise
        """
        user = await self.get(user_id)
        if user:
            user.password_reset_token = None
            user.password_reset_expires_at = None
            await self.db.commit()
            await self.db.refresh(user)
        return user
    
    # =========================================================================
    # SEARCH AND LISTING QUERIES
    # =========================================================================
    
    async def search_users(
        self,
        *,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
        is_verified: Optional[bool] = None,
        is_superuser: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[User]:
        """
        Search and filter users with pagination.
        
        Used by admin user listing with search and filters.
        
        Args:
            search: Text to search in email and full_name
            is_active: Filter by active status
            is_verified: Filter by email verification status
            is_superuser: Filter by superuser status
            skip: Pagination offset
            limit: Maximum results to return
            
        Returns:
            Sequence of matching users
        """
        query = select(User)
        
        # Text search in email and full_name
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    User.email.ilike(search_term),
                    User.full_name.ilike(search_term),
                )
            )
        
        # Apply boolean filters
        if is_active is not None:
            query = query.where(User.is_active == is_active)
        
        if is_verified is not None:
            query = query.where(User.is_verified == is_verified)
        
        if is_superuser is not None:
            query = query.where(User.is_superuser == is_superuser)
        
        # Exclude soft-deleted users
        query = query.where(User.deleted_at.is_(None))
        
        # Order by creation date (newest first)
        query = query.order_by(User.created_at.desc())
        
        # Pagination
        query = query.offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def count_users(
        self,
        *,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
        is_verified: Optional[bool] = None,
        is_superuser: Optional[bool] = None,
    ) -> int:
        """
        Count users matching the given criteria.
        
        Used for pagination metadata.
        
        Args:
            search: Text to search in email and full_name
            is_active: Filter by active status
            is_verified: Filter by email verification status
            is_superuser: Filter by superuser status
            
        Returns:
            Number of matching users
        """
        query = select(func.count()).select_from(User)
        
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    User.email.ilike(search_term),
                    User.full_name.ilike(search_term),
                )
            )
        
        if is_active is not None:
            query = query.where(User.is_active == is_active)
        
        if is_verified is not None:
            query = query.where(User.is_verified == is_verified)
        
        if is_superuser is not None:
            query = query.where(User.is_superuser == is_superuser)
        
        query = query.where(User.deleted_at.is_(None))
        
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    # =========================================================================
    # UTILITY QUERIES
    # =========================================================================
    
    async def get_active_user(self, user_id: UUID) -> Optional[User]:
        """
        Fetch a user only if they are active and not deleted.
        
        Used when you need to verify the user can perform actions.
        
        Args:
            user_id: The ID of the user
            
        Returns:
            User if found, active, and not deleted; None otherwise
        """
        query = select(User).where(
            User.id == user_id,
            User.is_active == True,  # noqa: E712
            User.deleted_at.is_(None),
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
