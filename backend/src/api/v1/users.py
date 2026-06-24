"""
Users API Routes - HTTP endpoints for user management.

WHAT:
    FastAPI router for user management operations. These are primarily
    admin-only endpoints for managing user accounts.

WHY:
    - Admin Interface: Support for admin panel user management
    - Separation: User management separate from authentication
    - Access Control: Proper permission checks for admin operations
    - Audit: Track who makes changes to user accounts

WHAT IT DOES:
    - GET /users - List users (admin)
    - GET /users/{id} - Get user by ID (admin)
    - POST /users - Create user (admin)
    - PUT /users/{id} - Update user (admin)
    - DELETE /users/{id} - Delete user (admin)
"""

from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.core.dependencies import SuperUser, CurrentUser
from src.core.exceptions import NotFoundException
from src.models.user import User
from src.schemas.base import PaginatedResponse
from src.schemas.user import (
    UserCreate,
    UserUpdate,
    UserResponse,
    UserListResponse,
    UserFilterParams,
)
from src.services.user import UserService

# Create router with prefix and tags for OpenAPI docs
router = APIRouter(
    prefix="/users",
    tags=["Users"],
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Not authorized - superuser required"},
        404: {"description": "User not found"},
    },
)


# =============================================================================
# LIST USERS
# =============================================================================

@router.get(
    "",
    response_model=UserListResponse,
    summary="List users",
    description="Get paginated list of users. Superuser only.",
)
async def list_users(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: SuperUser,
    search: Annotated[Optional[str], Query(description="Search in email/name")] = None,
    is_active: Annotated[Optional[bool], Query(description="Filter by active status")] = None,
    is_verified: Annotated[Optional[bool], Query(description="Filter by verification status")] = None,
    is_superuser: Annotated[Optional[bool], Query(description="Filter by superuser status")] = None,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
):
    """
    List all users with filtering and pagination.
    
    Superuser only. Supports:
    - Text search in email and full_name
    - Filter by active/verified/superuser status
    - Pagination with configurable page size
    """
    user_service = UserService(db)
    
    filters = UserFilterParams(
        search=search,
        is_active=is_active,
        is_verified=is_verified,
        is_superuser=is_superuser,
    )
    
    users, total = await user_service.list_users(
        filters=filters,
        page=page,
        page_size=page_size,
    )
    
    # Calculate pagination metadata
    total_pages = (total + page_size - 1) // page_size
    
    return UserListResponse(
        items=[UserResponse.model_validate(u) for u in users],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


# =============================================================================
# GET USER
# =============================================================================

@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get user",
    description="Get user by ID. Superuser only.",
)
async def get_user(
    user_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: SuperUser,
):
    """
    Get a specific user by ID.
    
    Superuser only. Returns full user details.
    """
    user_service = UserService(db)
    user = await user_service.get_user(user_id)
    
    if not user:
        raise NotFoundException(resource="User", resource_id=str(user_id))
    
    return user


# =============================================================================
# CREATE USER
# =============================================================================

@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create user",
    description="Create a new user. Superuser only.",
)
async def create_user(
    data: UserCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: SuperUser,
):
    """
    Create a new user account.
    
    Superuser only. Unlike registration, this allows setting:
    - Custom password
    - Active/verified/superuser status
    
    Use for admin user creation or bulk imports.
    """
    user_service = UserService(db)
    user = await user_service.create_user(data, created_by=current_user)
    return user


# =============================================================================
# UPDATE USER
# =============================================================================

@router.put(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update user",
    description="Update user by ID. Superuser only.",
)
async def update_user(
    user_id: UUID,
    data: UserUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: SuperUser,
):
    """
    Update a user's information.
    
    Superuser only. Can update:
    - Email (must be unique)
    - Password (will be hashed)
    - Profile fields
    - Status flags (active, verified, superuser)
    
    Only provided fields will be updated.
    """
    user_service = UserService(db)
    user = await user_service.update_user(
        user_id,
        data,
        updated_by=current_user,
    )
    
    if not user:
        raise NotFoundException(resource="User", resource_id=str(user_id))
    
    return user


# =============================================================================
# DELETE USER
# =============================================================================

@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete user",
    description="Delete user by ID. Superuser only. Performs soft delete.",
)
async def delete_user(
    user_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: SuperUser,
    hard: Annotated[bool, Query(description="Permanently delete (no recovery)")] = False,
):
    """
    Delete a user account.
    
    Superuser only. By default, performs soft delete (sets deleted_at).
    Use hard=true for permanent deletion (use with caution).
    
    Cannot delete yourself or other superusers (safety measure).
    """
    # Safety: Can't delete yourself
    if user_id == current_user.id:
        from src.core.exceptions import BadRequestException
        raise BadRequestException("Cannot delete your own account")
    
    user_service = UserService(db)
    
    # Safety: Check if trying to delete another superuser
    target_user = await user_service.get_user(user_id)
    if target_user and target_user.is_superuser:
        from src.core.exceptions import ForbiddenException
        raise ForbiddenException(message="Cannot delete superuser accounts")
    
    deleted = await user_service.delete_user(
        user_id,
        deleted_by=current_user,
        hard_delete=hard,
    )
    
    if not deleted:
        raise NotFoundException(resource="User", resource_id=str(user_id))
    
    return None


# =============================================================================
# USER ACTIVATION/DEACTIVATION
# =============================================================================

@router.post(
    "/{user_id}/deactivate",
    response_model=UserResponse,
    summary="Deactivate user",
    description="Deactivate user account. User cannot login. Superuser only.",
)
async def deactivate_user(
    user_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: SuperUser,
):
    """
    Deactivate a user account.
    
    Superuser only. Sets is_active=False, preventing login.
    Data is preserved and can be reactivated.
    """
    if user_id == current_user.id:
        from src.core.exceptions import BadRequestException
        raise BadRequestException("Cannot deactivate your own account")
    
    user_service = UserService(db)
    user = await user_service.deactivate_user(user_id, deactivated_by=current_user)
    
    if not user:
        raise NotFoundException(resource="User", resource_id=str(user_id))
    
    return user


@router.post(
    "/{user_id}/activate",
    response_model=UserResponse,
    summary="Activate user",
    description="Reactivate a deactivated user account. Superuser only.",
)
async def activate_user(
    user_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: SuperUser,
):
    """
    Reactivate a deactivated user account.
    
    Superuser only. Sets is_active=True, allowing login again.
    """
    user_service = UserService(db)
    user = await user_service.activate_user(user_id, activated_by=current_user)
    
    if not user:
        raise NotFoundException(resource="User", resource_id=str(user_id))
    
    return user
