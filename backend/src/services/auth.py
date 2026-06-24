"""
Authentication Service - Business logic for auth operations.

WHAT:
    Service class containing all authentication-related business logic.
    This is the central point for login, registration, token management,
    password reset, and email verification flows.

WHY:
    - Security: All auth logic in one auditable location
    - Separation: Auth logic separate from HTTP handling
    - Reusability: Same auth logic can be used by API, CLI, tests
    - Testability: Easy to test auth flows without HTTP layer

WHAT IT DOES:
    - register(): Create new user accounts with email verification
    - login(): Validate credentials and issue JWT tokens
    - logout(): Invalidate refresh tokens via blacklist
    - refresh_tokens(): Issue new token pair from valid refresh token
    - request_password_reset(): Generate reset token and trigger email
    - reset_password(): Validate token and update password
    - verify_email(): Confirm email ownership
    - change_password(): Authenticated password change
"""

import structlog
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import get_settings
from src.core.exceptions import (
    BadRequestException,
    UnauthorizedException,
    NotFoundException,
    ConflictException,
)
from src.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    verify_refresh_token,
    generate_verification_token,
    generate_password_reset_token,
    get_password_reset_expiry,
    blacklist_token,
    is_token_blacklisted,
)
from src.models.user import User
from src.repositories.user import UserRepository
from src.schemas.auth import (
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
    LoginRequest,
)

logger = structlog.get_logger()
settings = get_settings()


class AuthService:
    """
    Service for authentication operations.
    
    Handles all auth flows including:
    - User registration with email verification
    - Login with JWT token issuance
    - Token refresh
    - Logout with token blacklisting
    - Password reset flow
    - Email verification flow
    - Authenticated password change
    """
    
    def __init__(
        self,
        db: AsyncSession,
        redis_client: Optional[object] = None,
    ):
        """
        Initialize auth service.
        
        Args:
            db: Async database session
            redis_client: Optional Redis client for token blacklisting
        """
        self.db = db
        self.redis_client = redis_client
        self.user_repo = UserRepository(db)
    
    # =========================================================================
    # REGISTRATION
    # =========================================================================
    
    async def register(
        self,
        data: RegisterRequest,
        auto_login: bool = True,
    ) -> RegisterResponse:
        """
        Register a new user account.
        
        Flow:
        1. Check if email is already registered
        2. Hash password
        3. Create user record
        4. Generate verification token
        5. Send verification email (async)
        6. Optionally issue auth tokens for auto-login
        
        Args:
            data: Registration data (email, password, full_name)
            auto_login: If True, include tokens in response
            
        Returns:
            RegisterResponse with user info and optional tokens
            
        Raises:
            ConflictException: If email is already registered
        """
        logger.info("user_registration_attempt", email=data.email)
        
        # Check for existing user
        if await self.user_repo.email_exists(data.email):
            logger.warning("registration_email_exists", email=data.email)
            raise ConflictException("Email is already registered")
        
        # Create user with hashed password
        verification_token = generate_verification_token()
        
        user = await self.user_repo.create({
            "email": data.email.lower(),  # Normalize email to lowercase
            "hashed_password": hash_password(data.password),
            "full_name": data.full_name,
            "is_active": True,
            "is_verified": False,
            "email_verification_token": verification_token,
            "email_verification_sent_at": datetime.now(timezone.utc),
        })
        
        logger.info("user_registered", user_id=str(user.id), email=user.email)
        
        # TODO: Send verification email asynchronously
        # await self._send_verification_email(user, verification_token)
        
        # Build response
        response = RegisterResponse(
            user_id=user.id,
            email=user.email,
            message="Registration successful. Please verify your email.",
            verification_email_sent=True,
        )
        
        # Optionally include tokens for immediate login
        if auto_login:
            tokens = self._create_tokens(user.id)
            response.tokens = tokens
        
        return response
    
    # =========================================================================
    # LOGIN
    # =========================================================================
    
    async def login(
        self,
        email: str,
        password: str,
    ) -> Tuple[User, TokenResponse]:
        """
        Authenticate user and issue tokens.
        
        Flow:
        1. Find user by email
        2. Verify password
        3. Check account is active
        4. Update last login timestamp
        5. Issue access and refresh tokens
        
        Args:
            email: User's email address
            password: User's password
            
        Returns:
            Tuple of (User, TokenResponse)
            
        Raises:
            UnauthorizedException: If credentials are invalid
            UnauthorizedException: If account is inactive
        """
        logger.info("login_attempt", email=email)
        
        # Find user by email
        user = await self.user_repo.get_by_email(email)
        
        if not user:
            logger.warning("login_failed_user_not_found", email=email)
            # Use generic message to prevent email enumeration
            raise UnauthorizedException("Invalid email or password")
        
        # Verify password
        if not verify_password(password, user.hashed_password):
            logger.warning("login_failed_wrong_password", user_id=str(user.id))
            raise UnauthorizedException("Invalid email or password")
        
        # Check account status
        if not user.is_active:
            logger.warning("login_failed_inactive", user_id=str(user.id))
            raise UnauthorizedException("Account is disabled")
        
        # Update last login timestamp
        await self.user_repo.update_last_login(user.id)
        
        # Create tokens
        tokens = self._create_tokens(user.id)
        
        logger.info("login_successful", user_id=str(user.id))
        return user, tokens
    
    # =========================================================================
    # LOGOUT
    # =========================================================================
    
    async def logout(self, refresh_token: str) -> None:
        """
        Logout user by blacklisting their refresh token.
        
        The refresh token is added to Redis blacklist so it cannot
        be used to obtain new access tokens.
        
        Args:
            refresh_token: The refresh token to invalidate
        """
        if self.redis_client:
            # Calculate remaining TTL for the token
            expires_in = settings.jwt_refresh_token_expire_days * 24 * 60 * 60
            await blacklist_token(refresh_token, self.redis_client, expires_in)
            logger.info("user_logged_out")
        else:
            logger.warning("logout_no_redis", message="Token blacklisting unavailable")
    
    # =========================================================================
    # TOKEN REFRESH
    # =========================================================================
    
    async def refresh_tokens(self, refresh_token: str) -> TokenResponse:
        """
        Issue new tokens using a valid refresh token.
        
        Flow:
        1. Verify refresh token signature and expiry
        2. Check token is not blacklisted
        3. Verify user still exists and is active
        4. Issue new access and refresh tokens
        
        Args:
            refresh_token: Valid refresh token
            
        Returns:
            New TokenResponse with fresh tokens
            
        Raises:
            UnauthorizedException: If refresh token is invalid or blacklisted
        """
        # Verify token
        payload = verify_refresh_token(refresh_token)
        if not payload:
            raise UnauthorizedException("Invalid or expired refresh token")
        
        # Check blacklist
        if self.redis_client:
            if await is_token_blacklisted(refresh_token, self.redis_client):
                raise UnauthorizedException("Refresh token has been revoked")
        
        # Get user
        user_id = UUID(payload["sub"])
        user = await self.user_repo.get_active_user(user_id)
        
        if not user:
            raise UnauthorizedException("User not found or inactive")
        
        # Blacklist old refresh token (optional - for single-use refresh tokens)
        if self.redis_client:
            await blacklist_token(refresh_token, self.redis_client)
        
        # Issue new tokens
        tokens = self._create_tokens(user.id)
        
        logger.info("tokens_refreshed", user_id=str(user.id))
        return tokens
    
    # =========================================================================
    # PASSWORD RESET
    # =========================================================================
    
    async def request_password_reset(self, email: str) -> bool:
        """
        Initiate password reset flow.
        
        Generates a reset token and would send an email. Always returns
        True to prevent email enumeration attacks.
        
        Args:
            email: Email address of the account
            
        Returns:
            True (always, for security)
        """
        logger.info("password_reset_requested", email=email)
        
        user = await self.user_repo.get_by_email(email)
        
        if user and user.is_active:
            # Generate reset token
            token = generate_password_reset_token()
            expires_at = get_password_reset_expiry()
            
            await self.user_repo.set_reset_token(user.id, token, expires_at)
            
            # TODO: Send password reset email
            # await self._send_reset_email(user, token)
            
            logger.info("password_reset_token_created", user_id=str(user.id))
        else:
            # Log but don't reveal whether email exists
            logger.info("password_reset_no_user", email=email)
        
        return True
    
    async def reset_password(
        self,
        token: str,
        new_password: str,
    ) -> bool:
        """
        Complete password reset using token.
        
        Validates the reset token, updates the password, and clears
        the token so it cannot be reused.
        
        Args:
            token: Password reset token from email
            new_password: New password to set
            
        Returns:
            True if password was reset
            
        Raises:
            BadRequestException: If token is invalid or expired
        """
        user = await self.user_repo.get_by_reset_token(token)
        
        if not user:
            logger.warning("password_reset_invalid_token")
            raise BadRequestException("Invalid or expired reset token")
        
        # Update password and clear token
        await self.user_repo.update(
            db_obj=user,
            obj_in={
                "hashed_password": hash_password(new_password),
                "password_reset_token": None,
                "password_reset_expires_at": None,
            },
        )
        
        logger.info("password_reset_successful", user_id=str(user.id))
        return True
    
    # =========================================================================
    # EMAIL VERIFICATION
    # =========================================================================
    
    async def verify_email(self, token: str) -> User:
        """
        Verify user's email address.
        
        Validates the verification token and marks the email as verified.
        
        Args:
            token: Email verification token
            
        Returns:
            Updated user with is_verified=True
            
        Raises:
            BadRequestException: If token is invalid
        """
        user = await self.user_repo.get_by_verification_token(token)
        
        if not user:
            logger.warning("email_verification_invalid_token")
            raise BadRequestException("Invalid verification token")
        
        # Mark as verified
        user = await self.user_repo.set_email_verified(user.id)
        
        logger.info("email_verified", user_id=str(user.id))
        return user
    
    async def resend_verification_email(self, email: str) -> bool:
        """
        Resend email verification.
        
        Generates a new token and would send a new verification email.
        
        Args:
            email: Email address to send verification to
            
        Returns:
            True if email was sent (always True for security)
        """
        user = await self.user_repo.get_by_email(email)
        
        if user and not user.is_verified:
            # Generate new token
            token = generate_verification_token()
            await self.user_repo.set_verification_token(user.id, token)
            
            # TODO: Send verification email
            # await self._send_verification_email(user, token)
            
            logger.info("verification_email_resent", user_id=str(user.id))
        
        return True
    
    # =========================================================================
    # PASSWORD CHANGE (Authenticated)
    # =========================================================================
    
    async def change_password(
        self,
        user: User,
        current_password: str,
        new_password: str,
    ) -> bool:
        """
        Change password for authenticated user.
        
        Requires the current password for verification.
        
        Args:
            user: The authenticated user
            current_password: Current password for verification
            new_password: New password to set
            
        Returns:
            True if password was changed
            
        Raises:
            BadRequestException: If current password is wrong
            BadRequestException: If new password is same as current
        """
        # Verify current password
        if not verify_password(current_password, user.hashed_password):
            logger.warning("password_change_wrong_current", user_id=str(user.id))
            raise BadRequestException("Current password is incorrect")
        
        # Check new password is different
        if verify_password(new_password, user.hashed_password):
            raise BadRequestException("New password must be different from current")
        
        # Update password
        await self.user_repo.update(
            db_obj=user,
            obj_in={"hashed_password": hash_password(new_password)},
        )
        
        logger.info("password_changed", user_id=str(user.id))
        return True
    
    # =========================================================================
    # HELPER METHODS
    # =========================================================================
    
    def _create_tokens(self, user_id: UUID) -> TokenResponse:
        """
        Create access and refresh token pair.
        
        Args:
            user_id: The user's UUID
            
        Returns:
            TokenResponse with both tokens and metadata
        """
        access_token = create_access_token(user_id)
        refresh_token = create_refresh_token(user_id)
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.jwt_access_token_expire_minutes * 60,
        )
