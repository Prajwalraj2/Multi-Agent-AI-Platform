"""
User Schemas - Request/Response DTOs for user operations.

WHAT:
    Pydantic models that define the shape of data for user management
    API requests and responses. Separate from auth schemas to maintain
    clear separation of concerns.

WHY:
    - Type Safety: Validate user data at API boundary
    - Security: Control what fields are exposed (never expose password hash)
    - Flexibility: Different schemas for create, update, response
    - Admin vs Self: Different schemas for admin operations vs user self-edit

WHAT IT DOES:
    - UserResponse: Safe user data for API responses (no sensitive data)
    - UserCreate: Admin-only user creation with all fields
    - UserUpdate: Admin-only user update with all fields
    - ProfileUpdate: Self-service profile update (limited fields)
    - UserListResponse: Paginated list of users for admin views
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from src.schemas.base import BaseSchema, PaginatedResponse


# =============================================================================
# USER RESPONSE SCHEMAS
# =============================================================================

class UserResponse(BaseSchema):
    """
    User data for API responses.
    
    This is the primary schema for returning user data. It deliberately
    excludes sensitive fields like hashed_password, reset tokens, etc.
    
    Used by: GET /api/v1/auth/me, GET /api/v1/users/{id}
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID = Field(
        ...,
        description="Unique user identifier",
    )
    email: str = Field(
        ...,
        description="User's email address",
    )
    full_name: Optional[str] = Field(
        default=None,
        description="User's full name",
    )
    avatar_url: Optional[str] = Field(
        default=None,
        description="URL to user's avatar image",
    )
    bio: Optional[str] = Field(
        default=None,
        description="User's biography/description",
    )
    is_active: bool = Field(
        ...,
        description="Whether the user account is active",
    )
    is_verified: bool = Field(
        ...,
        description="Whether email has been verified",
    )
    is_superuser: bool = Field(
        ...,
        description="Whether user has superuser privileges",
    )
    created_at: datetime = Field(
        ...,
        description="When the user was created",
    )
    updated_at: datetime = Field(
        ...,
        description="When the user was last updated",
    )
    last_login_at: Optional[datetime] = Field(
        default=None,
        description="Last successful login timestamp",
    )


class UserBriefResponse(BaseSchema):
    """
    Minimal user info for embedding in other responses.
    
    Used when you need to reference a user but don't need all details,
    like in task assignments, audit logs, etc.
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID = Field(
        ...,
        description="Unique user identifier",
    )
    email: str = Field(
        ...,
        description="User's email address",
    )
    full_name: Optional[str] = Field(
        default=None,
        description="User's full name",
    )
    avatar_url: Optional[str] = Field(
        default=None,
        description="URL to user's avatar image",
    )


# =============================================================================
# USER CREATE SCHEMAS (Admin only)
# =============================================================================

class UserCreate(BaseModel):
    """
    Schema for admin creating a new user.
    
    Allows setting all user fields including status flags.
    Regular registration should use RegisterRequest instead.
    
    Used by: POST /api/v1/users (admin only)
    """
    
    email: EmailStr = Field(
        ...,
        description="User's email address",
        examples=["newuser@example.com"],
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=100,
        description="Initial password",
    )
    full_name: Optional[str] = Field(
        default=None,
        max_length=255,
        description="User's full name",
    )
    is_active: bool = Field(
        default=True,
        description="Whether account should be active",
    )
    is_verified: bool = Field(
        default=False,
        description="Whether to mark email as verified",
    )
    is_superuser: bool = Field(
        default=False,
        description="Whether to grant superuser privileges",
    )
    
    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Validate password meets security requirements."""
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


# =============================================================================
# USER UPDATE SCHEMAS (Admin only)
# =============================================================================

class UserUpdate(BaseModel):
    """
    Schema for admin updating a user.
    
    All fields are optional - only provided fields will be updated.
    Use this for admin operations, not self-service profile updates.
    
    Used by: PUT /api/v1/users/{id} (admin only)
    """
    
    email: Optional[EmailStr] = Field(
        default=None,
        description="New email address",
    )
    password: Optional[str] = Field(
        default=None,
        min_length=8,
        max_length=100,
        description="New password (will be hashed)",
    )
    full_name: Optional[str] = Field(
        default=None,
        max_length=255,
        description="New full name",
    )
    avatar_url: Optional[str] = Field(
        default=None,
        max_length=500,
        description="New avatar URL",
    )
    bio: Optional[str] = Field(
        default=None,
        description="New biography",
    )
    is_active: Optional[bool] = Field(
        default=None,
        description="Whether account is active",
    )
    is_verified: Optional[bool] = Field(
        default=None,
        description="Whether email is verified",
    )
    is_superuser: Optional[bool] = Field(
        default=None,
        description="Whether user has superuser privileges",
    )
    
    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: Optional[str]) -> Optional[str]:
        """Validate password if provided."""
        if v is None:
            return v
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


# =============================================================================
# PROFILE UPDATE SCHEMAS (Self-service)
# =============================================================================

class ProfileUpdate(BaseModel):
    """
    Schema for users updating their own profile.
    
    Limited fields - users cannot change their own:
    - Email (requires verification flow)
    - Password (requires separate endpoint with current password)
    - Status flags (admin only)
    
    Used by: PUT /api/v1/auth/me
    """
    
    full_name: Optional[str] = Field(
        default=None,
        max_length=255,
        description="User's full name",
    )
    avatar_url: Optional[str] = Field(
        default=None,
        max_length=500,
        description="URL to avatar image",
    )
    bio: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="User biography/description",
    )
    
    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, v: Optional[str]) -> Optional[str]:
        """Strip whitespace if provided."""
        if v is not None:
            v = v.strip()
            if not v:
                return None
        return v


# =============================================================================
# USER LIST SCHEMAS
# =============================================================================

class UserListResponse(PaginatedResponse):
    """
    Paginated list of users for admin views.
    
    Used by: GET /api/v1/users
    """
    
    items: list[UserResponse] = Field(
        ...,
        description="List of users in this page",
    )


# =============================================================================
# USER FILTER SCHEMAS
# =============================================================================

class UserFilterParams(BaseModel):
    """
    Filter parameters for user listing.
    
    Used as query parameters in GET /api/v1/users
    """
    
    search: Optional[str] = Field(
        default=None,
        description="Search in email and full_name",
        max_length=100,
    )
    is_active: Optional[bool] = Field(
        default=None,
        description="Filter by active status",
    )
    is_verified: Optional[bool] = Field(
        default=None,
        description="Filter by verification status",
    )
    is_superuser: Optional[bool] = Field(
        default=None,
        description="Filter by superuser status",
    )
