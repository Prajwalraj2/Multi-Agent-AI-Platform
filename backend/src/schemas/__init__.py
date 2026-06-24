"""
Schemas Package - Pydantic models for request/response validation.

This package contains Pydantic schemas (DTOs - Data Transfer Objects) that
define the shape of data for API requests and responses. Schemas handle
validation, serialization, and API documentation.

Key Principles:
    - Schemas are separate from database models
    - Different schemas for create, update, and response
    - Sensitive data (passwords, tokens) never in response schemas
"""

from src.schemas.base import (
    BaseSchema,
    TimestampSchema,
    IDSchema,
    BaseResponseSchema,
    PaginatedResponse,
    MessageResponse,
    ErrorResponse,
    HealthResponse,
)
from src.schemas.auth import (
    LoginRequest,
    TokenResponse,
    RegisterRequest,
    RegisterResponse,
    RefreshTokenRequest,
    PasswordResetRequest,
    PasswordResetConfirm,
    PasswordChangeRequest,
    EmailVerifyRequest,
    ResendVerificationRequest,
    AuthMessageResponse,
)
from src.schemas.user import (
    UserResponse,
    UserBriefResponse,
    UserCreate,
    UserUpdate,
    ProfileUpdate,
    UserListResponse,
    UserFilterParams,
)

__all__ = [
    # Base schemas
    "BaseSchema",
    "TimestampSchema",
    "IDSchema",
    "BaseResponseSchema",
    "PaginatedResponse",
    "MessageResponse",
    "ErrorResponse",
    "HealthResponse",
    # Auth schemas
    "LoginRequest",
    "TokenResponse",
    "RegisterRequest",
    "RegisterResponse",
    "RefreshTokenRequest",
    "PasswordResetRequest",
    "PasswordResetConfirm",
    "PasswordChangeRequest",
    "EmailVerifyRequest",
    "ResendVerificationRequest",
    "AuthMessageResponse",
    # User schemas
    "UserResponse",
    "UserBriefResponse",
    "UserCreate",
    "UserUpdate",
    "ProfileUpdate",
    "UserListResponse",
    "UserFilterParams",
]
