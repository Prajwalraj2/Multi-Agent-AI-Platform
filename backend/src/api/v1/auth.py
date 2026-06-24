"""
Authentication API Routes - HTTP endpoints for auth operations.

WHAT:
    FastAPI router containing all authentication-related HTTP endpoints.
    This is the HTTP interface to the AuthService business logic.

WHY:
    - API Layer: Clean separation between HTTP handling and business logic
    - Documentation: Auto-generated OpenAPI docs for all endpoints
    - Validation: Request validation via Pydantic schemas
    - Security: Consistent auth handling across all auth endpoints

WHAT IT DOES:
    - POST /auth/register - Create new user account
    - POST /auth/login - Authenticate and get tokens
    - POST /auth/logout - Invalidate refresh token
    - POST /auth/refresh - Get new access token
    - POST /auth/forgot-password - Request password reset
    - POST /auth/reset-password - Reset password with token
    - POST /auth/verify-email - Verify email address
    - GET /auth/me - Get current user profile
    - PUT /auth/me - Update current user profile
    - PUT /auth/me/password - Change password
"""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.config.redis import get_redis, Redis
from src.core.dependencies import CurrentUser, CurrentUserOptional
from src.models.user import User
from src.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
    RefreshTokenRequest,
    PasswordResetRequest,
    PasswordResetConfirm,
    PasswordChangeRequest,
    EmailVerifyRequest,
    ResendVerificationRequest,
    AuthMessageResponse,
)
from src.schemas.user import UserResponse, ProfileUpdate
from src.services.auth import AuthService

# Create router with prefix and tags for OpenAPI docs
router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Not authorized"},
    },
)


# =============================================================================
# REGISTRATION
# =============================================================================

@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register new user",
    description="Create a new user account. Returns user info and optionally auth tokens.",
)
async def register(
    data: RegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Register a new user account.
    
    - Validates email format and uniqueness
    - Validates password strength
    - Creates user with hashed password
    - Sends verification email
    - Returns auth tokens for immediate login
    """
    auth_service = AuthService(db)
    return await auth_service.register(data, auto_login=True)


# =============================================================================
# LOGIN / LOGOUT
# =============================================================================

@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login",
    description="Authenticate with email and password. Returns access and refresh tokens.",
)
async def login(
    data: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Authenticate user and issue JWT tokens.
    
    - Validates credentials
    - Updates last login timestamp
    - Returns access token (short-lived) and refresh token (long-lived)
    """
    auth_service = AuthService(db)
    user, tokens = await auth_service.login(data.email, data.password)
    return tokens


@router.post(
    "/logout",
    response_model=AuthMessageResponse,
    summary="Logout",
    description="Invalidate refresh token. Requires authentication.",
)
async def logout(
    data: RefreshTokenRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],
    current_user: CurrentUser,
):
    """
    Logout user by blacklisting their refresh token.
    
    The refresh token will no longer be usable to obtain new access tokens.
    The access token remains valid until it expires.
    """
    auth_service = AuthService(db, redis)
    await auth_service.logout(data.refresh_token)
    return AuthMessageResponse(message="Successfully logged out")


# =============================================================================
# TOKEN REFRESH
# =============================================================================

@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh tokens",
    description="Get new access token using refresh token.",
)
async def refresh_tokens(
    data: RefreshTokenRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],
):
    """
    Refresh authentication tokens.
    
    - Validates refresh token
    - Checks token is not blacklisted
    - Issues new access and refresh token pair
    - Blacklists old refresh token (single-use)
    """
    auth_service = AuthService(db, redis)
    return await auth_service.refresh_tokens(data.refresh_token)


# =============================================================================
# PASSWORD RESET
# =============================================================================

@router.post(
    "/forgot-password",
    response_model=AuthMessageResponse,
    summary="Request password reset",
    description="Send password reset email. Always returns success to prevent email enumeration.",
)
async def forgot_password(
    data: PasswordResetRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Initiate password reset flow.
    
    - Generates reset token if email exists
    - Sends reset email with link
    - Always returns success (security: don't reveal if email exists)
    """
    auth_service = AuthService(db)
    await auth_service.request_password_reset(data.email)
    return AuthMessageResponse(
        message="If the email exists, a password reset link has been sent."
    )


@router.post(
    "/reset-password",
    response_model=AuthMessageResponse,
    summary="Reset password",
    description="Reset password using token from email.",
)
async def reset_password(
    data: PasswordResetConfirm,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Complete password reset.
    
    - Validates reset token
    - Checks token hasn't expired
    - Updates password
    - Clears reset token (single-use)
    """
    auth_service = AuthService(db)
    await auth_service.reset_password(data.token, data.new_password)
    return AuthMessageResponse(message="Password has been reset successfully")


# =============================================================================
# EMAIL VERIFICATION
# =============================================================================

@router.post(
    "/verify-email",
    response_model=AuthMessageResponse,
    summary="Verify email",
    description="Verify email address using token from verification email.",
)
async def verify_email(
    data: EmailVerifyRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Verify user's email address.
    
    - Validates verification token
    - Marks email as verified
    - Clears verification token
    """
    auth_service = AuthService(db)
    await auth_service.verify_email(data.token)
    return AuthMessageResponse(message="Email verified successfully")


@router.post(
    "/resend-verification",
    response_model=AuthMessageResponse,
    summary="Resend verification email",
    description="Resend email verification link.",
)
async def resend_verification(
    data: ResendVerificationRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Resend verification email.
    
    - Generates new verification token
    - Sends new verification email
    - Always returns success (security)
    """
    auth_service = AuthService(db)
    await auth_service.resend_verification_email(data.email)
    return AuthMessageResponse(
        message="If the email exists and is not verified, a new verification email has been sent."
    )


# =============================================================================
# CURRENT USER (ME)
# =============================================================================

@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user",
    description="Get profile of currently authenticated user.",
)
async def get_me(
    current_user: CurrentUser,
):
    """
    Get current user's profile.
    
    Returns the authenticated user's information.
    """
    return current_user


@router.put(
    "/me",
    response_model=UserResponse,
    summary="Update profile",
    description="Update current user's profile (name, avatar, bio).",
)
async def update_me(
    data: ProfileUpdate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Update current user's profile.
    
    Only profile fields (name, avatar, bio) can be updated.
    Email and password require separate endpoints.
    """
    from src.services.user import UserService
    
    user_service = UserService(db)
    updated_user = await user_service.update_profile(current_user, data)
    return updated_user


@router.put(
    "/me/password",
    response_model=AuthMessageResponse,
    summary="Change password",
    description="Change password for authenticated user. Requires current password.",
)
async def change_password(
    data: PasswordChangeRequest,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Change authenticated user's password.
    
    - Verifies current password
    - Validates new password strength
    - Updates password
    """
    auth_service = AuthService(db)
    await auth_service.change_password(
        current_user,
        data.current_password,
        data.new_password,
    )
    return AuthMessageResponse(message="Password changed successfully")
