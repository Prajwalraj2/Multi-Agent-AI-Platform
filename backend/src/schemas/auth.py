"""
Authentication Schemas - Request/Response DTOs for auth operations.

WHAT:
    Pydantic models that define the shape of data for all authentication-related
    API requests and responses. These schemas handle validation, serialization,
    and documentation for the auth endpoints.

WHY:
    - Type Safety: Catch invalid data before it reaches business logic
    - Validation: Enforce password strength, email format, etc.
    - Documentation: Auto-generate OpenAPI docs with proper types
    - Separation: Keep API contracts separate from database models
    - Security: Control exactly what data is exposed in responses

WHAT IT DOES:
    - LoginRequest/TokenResponse: Handle user login flow
    - RegisterRequest: Validate new user registration data
    - Token schemas: Manage JWT token refresh flow
    - Password schemas: Handle password reset and change flows
    - Email verification: Handle email confirmation flow
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from src.schemas.base import BaseSchema


# =============================================================================
# LOGIN SCHEMAS
# =============================================================================

class LoginRequest(BaseModel):
    """
    Login request payload.
    
    Used by: POST /api/v1/auth/login
    """
    
    email: EmailStr = Field(
        ...,
        description="User's email address",
        examples=["user@example.com"],
    )
    password: str = Field(
        ...,
        min_length=1,
        description="User's password",
        examples=["SecurePassword123!"],
    )


class TokenResponse(BaseSchema):
    """
    JWT token response returned after successful authentication.
    
    Contains both access and refresh tokens. The access token is short-lived
    (default 30 minutes) and used for API requests. The refresh token is
    long-lived (default 7 days) and used to get new access tokens.
    
    Used by: POST /api/v1/auth/login, POST /api/v1/auth/refresh
    """
    
    access_token: str = Field(
        ...,
        description="JWT access token for API authentication",
    )
    refresh_token: str = Field(
        ...,
        description="JWT refresh token to obtain new access tokens",
    )
    token_type: str = Field(
        default="bearer",
        description="Token type, always 'bearer'",
    )
    expires_in: int = Field(
        ...,
        description="Access token expiry time in seconds",
        examples=[1800],
    )


# =============================================================================
# REGISTRATION SCHEMAS
# =============================================================================

class RegisterRequest(BaseModel):
    """
    New user registration payload.
    
    Validates email format, password strength, and name constraints.
    
    Used by: POST /api/v1/auth/register
    """
    
    email: EmailStr = Field(
        ...,
        description="Email address (will be used for login)",
        examples=["newuser@example.com"],
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=100,
        description="Password (minimum 8 characters)",
        examples=["SecurePassword123!"],
    )
    full_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="User's full name",
        examples=["John Doe"],
    )
    
    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """
        Validate password meets security requirements.
        
        Requirements:
        - At least 8 characters (enforced by min_length)
        - At least one uppercase letter
        - At least one lowercase letter
        - At least one digit
        """
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v
    
    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, v: str) -> str:
        """Strip whitespace and validate name is not empty."""
        v = v.strip()
        if not v:
            raise ValueError("Full name cannot be empty")
        return v


class RegisterResponse(BaseSchema):
    """
    Registration success response.
    
    Returns the created user info and tokens for immediate login.
    Also indicates if verification email was sent.
    
    Used by: POST /api/v1/auth/register
    """
    
    user_id: UUID = Field(
        ...,
        description="ID of the newly created user",
    )
    email: str = Field(
        ...,
        description="Email address of the created user",
    )
    message: str = Field(
        default="Registration successful",
        description="Status message",
    )
    verification_email_sent: bool = Field(
        default=True,
        description="Whether verification email was sent",
    )
    # Optionally include tokens for auto-login after registration
    tokens: Optional[TokenResponse] = Field(
        default=None,
        description="Auth tokens if auto-login is enabled",
    )


# =============================================================================
# TOKEN REFRESH SCHEMAS
# =============================================================================

class RefreshTokenRequest(BaseModel):
    """
    Token refresh request payload.
    
    Used by: POST /api/v1/auth/refresh
    """
    
    refresh_token: str = Field(
        ...,
        description="Valid refresh token",
    )


# =============================================================================
# PASSWORD RESET SCHEMAS
# =============================================================================

class PasswordResetRequest(BaseModel):
    """
    Password reset request (forgot password).
    
    Initiates the password reset flow by sending an email with reset link.
    
    Used by: POST /api/v1/auth/forgot-password
    """
    
    email: EmailStr = Field(
        ...,
        description="Email address of the account to reset",
        examples=["user@example.com"],
    )


class PasswordResetConfirm(BaseModel):
    """
    Password reset confirmation (with token from email).
    
    Completes the password reset flow using the token from the reset email.
    
    Used by: POST /api/v1/auth/reset-password
    """
    
    token: str = Field(
        ...,
        description="Password reset token from email",
    )
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=100,
        description="New password (minimum 8 characters)",
    )
    
    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Validate new password meets security requirements."""
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class PasswordChangeRequest(BaseModel):
    """
    Password change request (authenticated user changing their own password).
    
    Requires the current password for verification.
    
    Used by: PUT /api/v1/auth/me/password
    """
    
    current_password: str = Field(
        ...,
        description="Current password for verification",
    )
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=100,
        description="New password (minimum 8 characters)",
    )
    
    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """Validate new password meets security requirements."""
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


# =============================================================================
# EMAIL VERIFICATION SCHEMAS
# =============================================================================

class EmailVerifyRequest(BaseModel):
    """
    Email verification request.
    
    Confirms user's email using token from verification email.
    
    Used by: POST /api/v1/auth/verify-email
    """
    
    token: str = Field(
        ...,
        description="Email verification token",
    )


class ResendVerificationRequest(BaseModel):
    """
    Request to resend verification email.
    
    Used by: POST /api/v1/auth/resend-verification
    """
    
    email: EmailStr = Field(
        ...,
        description="Email address to resend verification to",
    )


# =============================================================================
# GENERIC AUTH RESPONSES
# =============================================================================

class AuthMessageResponse(BaseSchema):
    """
    Generic auth operation response with message.
    
    Used for operations that don't return specific data,
    like logout, password reset request, etc.
    """
    
    message: str = Field(
        ...,
        description="Status message",
        examples=["Operation successful"],
    )
    success: bool = Field(
        default=True,
        description="Whether the operation succeeded",
    )
