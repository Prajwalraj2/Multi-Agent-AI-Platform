"""
FastAPI Dependencies - Dependency injection for routes.

WHAT:
    FastAPI dependency functions that provide common functionality to routes
    including authentication, database sessions, Redis clients, and
    authorization checks.

WHY:
    - DRY: Common operations extracted into reusable dependencies
    - Security: Centralized authentication logic
    - Testability: Easy to mock dependencies in tests
    - Clean Routes: Routes focus on business logic, not infrastructure

WHAT IT DOES:
    - get_current_user: Extract and validate JWT, return User model
    - get_current_org: Extract and validate organization context
    - require_role: Factory for role-based access control
    - require_superuser: Ensure user is superuser
    - Type aliases: Clean type hints for common dependencies
"""

from typing import Annotated, Optional
from uuid import UUID

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.config.redis import get_redis, Redis
from src.core.exceptions import UnauthorizedException, ForbiddenException
from src.core.security import verify_access_token
from src.models.user import User
from src.repositories.user import UserRepository

# HTTP Bearer security scheme for JWT tokens
# auto_error=False allows us to handle missing auth ourselves
security = HTTPBearer(auto_error=False)


# =============================================================================
# AUTHENTICATION DEPENDENCIES
# =============================================================================

async def get_current_user_optional(
    credentials: Annotated[
        Optional[HTTPAuthorizationCredentials], Depends(security)
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Optional[User]:
    """
    Get current user if authenticated, None otherwise.
    
    Use this for endpoints that work both with and without authentication,
    like public pages that show extra features when logged in.
    
    Returns:
        User model if authenticated, None if not
    """
    if not credentials:
        return None
    
    payload = verify_access_token(credentials.credentials)
    if not payload:
        return None
    
    user_id = payload.get("sub")
    if not user_id:
        return None
    
    # Fetch user from database
    user_repo = UserRepository(db)
    try:
        user = await user_repo.get_active_user(UUID(user_id))
        return user
    except (ValueError, TypeError):
        return None


async def get_current_user(
    credentials: Annotated[
        Optional[HTTPAuthorizationCredentials], Depends(security)
    ],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """
    Get current authenticated user. Raises 401 if not authenticated.
    
    This is the primary authentication dependency. Use this for any
    endpoint that requires authentication.
    
    Returns:
        User model instance
        
    Raises:
        UnauthorizedException: If not authenticated or token invalid
    """
    if not credentials:
        raise UnauthorizedException(message="Not authenticated")
    
    payload = verify_access_token(credentials.credentials)
    if not payload:
        raise UnauthorizedException(message="Invalid or expired token")
    
    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedException(message="Invalid token payload")
    
    # Fetch user from database
    user_repo = UserRepository(db)
    try:
        user = await user_repo.get_active_user(UUID(user_id))
    except (ValueError, TypeError):
        raise UnauthorizedException(message="Invalid user ID in token")
    
    if not user:
        raise UnauthorizedException(message="User not found or inactive")
    
    return user


# =============================================================================
# ORGANIZATION CONTEXT DEPENDENCIES
# =============================================================================

async def get_current_org(
    x_org_id: Annotated[Optional[str], Header(alias="X-Org-ID")] = None,
    current_user: Annotated[User, Depends(get_current_user)] = None,
    db: Annotated[AsyncSession, Depends(get_db)] = None,
) -> Optional[UUID]:
    """
    Get current organization context from X-Org-ID header.
    
    If user only belongs to one organization, that org is used automatically.
    Otherwise, the X-Org-ID header is required.
    
    Returns:
        Organization UUID if provided/detected, None otherwise
        
    Raises:
        ForbiddenException: If user doesn't belong to the specified org
    """
    if not x_org_id:
        # Check if user has exactly one membership, use it automatically
        if current_user and current_user.memberships:
            if len(current_user.memberships) == 1:
                return current_user.memberships[0].organization_id
        return None
    
    # Validate org_id format
    try:
        org_uuid = UUID(x_org_id)
    except ValueError:
        raise ForbiddenException(message="Invalid organization ID format")
    
    # Verify user belongs to organization
    if current_user and current_user.memberships:
        for membership in current_user.memberships:
            if membership.organization_id == org_uuid:
                return org_uuid
    
    raise ForbiddenException(message="Not a member of this organization")


# =============================================================================
# AUTHORIZATION DEPENDENCIES
# =============================================================================

def require_superuser():
    """
    Dependency to require superuser privileges.
    
    Use this for admin-only endpoints.
    
    Usage:
        @router.get("/admin")
        async def admin_endpoint(
            user: User = Depends(require_superuser()),
        ):
            ...
    """
    async def superuser_checker(
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if not current_user.is_superuser:
            raise ForbiddenException(
                message="Superuser privileges required"
            )
        return current_user
    
    return superuser_checker


def require_verified():
    """
    Dependency to require email verification.
    
    Use for endpoints that should only be accessible to verified users.
    """
    async def verified_checker(
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if not current_user.is_verified:
            raise ForbiddenException(
                message="Email verification required"
            )
        return current_user
    
    return verified_checker


def require_role(*required_roles: str):
    """
    Dependency factory to require specific organization roles.
    
    Checks the user's role in the current organization context.
    
    Args:
        required_roles: List of allowed roles (e.g., "owner", "admin")
        
    Usage:
        @router.delete("/{id}")
        async def delete_resource(
            user: User = Depends(require_role("owner", "admin")),
        ):
            ...
    """
    async def role_checker(
        current_user: Annotated[User, Depends(get_current_user)],
        org_id: Annotated[Optional[UUID], Depends(get_current_org)] = None,
    ) -> User:
        # Superusers bypass role checks
        if current_user.is_superuser:
            return current_user
        
        if not org_id:
            raise ForbiddenException(
                message="Organization context required"
            )
        
        # Find membership in the specified org
        for membership in current_user.memberships:
            if membership.organization_id == org_id:
                if membership.role in required_roles:
                    return current_user
                raise ForbiddenException(
                    message=f"Role '{membership.role}' not authorized. Required: {', '.join(required_roles)}"
                )
        
        raise ForbiddenException(message="Not a member of this organization")
    
    return role_checker


# =============================================================================
# TYPE ALIASES FOR CLEANER DEPENDENCY INJECTION
# =============================================================================

# Database session dependency
DBSession = Annotated[AsyncSession, Depends(get_db)]

# Redis client dependency
RedisClient = Annotated[Redis, Depends(get_redis)]

# Authenticated user (required)
CurrentUser = Annotated[User, Depends(get_current_user)]

# Authenticated user (optional)
CurrentUserOptional = Annotated[Optional[User], Depends(get_current_user_optional)]

# Current organization context
CurrentOrg = Annotated[Optional[UUID], Depends(get_current_org)]

# Superuser only
SuperUser = Annotated[User, Depends(require_superuser())]

# Verified user only
VerifiedUser = Annotated[User, Depends(require_verified())]
