"""
Security Module - Authentication and cryptographic utilities.

WHAT:
    Core security utilities for the authentication system including:
    - Password hashing with bcrypt
    - JWT token generation and validation
    - Secure token generation for email verification and password reset
    - Token blacklisting support via Redis

WHY:
    - Security First: All sensitive operations in one auditable module
    - Industry Standards: bcrypt for passwords, JWT for stateless auth
    - Separation: Security logic separate from business logic
    - Configurability: All settings from environment variables

WHAT IT DOES:
    - Password hashing: Secure one-way hashing with bcrypt
    - JWT tokens: Access tokens (short-lived) and refresh tokens (long-lived)
    - Verification tokens: Cryptographically secure tokens for email/reset flows
    - Token blacklist: Invalidate refresh tokens on logout
"""

import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from uuid import UUID

import bcrypt
from jose import JWTError, jwt

from src.config.settings import get_settings

settings = get_settings()


# =============================================================================
# PASSWORD HASHING
# Using bcrypt directly for better compatibility with newer bcrypt versions
# =============================================================================

def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.
    
    bcrypt automatically generates a random salt and includes it in the
    resulting hash. The hash is 60 characters long.
    
    Args:
        password: Plain text password to hash
        
    Returns:
        Bcrypt hash string (60 chars)
    """
    # Encode password to bytes, hash it, then decode back to string
    password_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt(rounds=12)  # 12 rounds is a good balance of security/speed
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its bcrypt hash.
    
    This is a constant-time comparison to prevent timing attacks.
    
    Args:
        plain_password: The plain text password to verify
        hashed_password: The bcrypt hash to compare against
        
    Returns:
        True if password matches, False otherwise
    """
    try:
        password_bytes = plain_password.encode("utf-8")
        hashed_bytes = hashed_password.encode("utf-8")
        return bcrypt.checkpw(password_bytes, hashed_bytes)
    except Exception:
        return False


# =============================================================================
# JWT TOKEN CREATION
# =============================================================================

def create_access_token(
    user_id: UUID,
    extra_data: Optional[dict[str, Any]] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create a JWT access token for API authentication.
    
    Access tokens are short-lived (default 30 minutes) and should be
    included in the Authorization header for API requests.
    
    Token payload includes:
    - sub: User ID (subject)
    - exp: Expiration timestamp
    - iat: Issued at timestamp
    - type: "access"
    - Any extra data provided
    
    Args:
        user_id: The UUID of the authenticated user
        extra_data: Optional additional claims to include
        expires_delta: Optional custom expiration time
        
    Returns:
        Encoded JWT access token string
    """
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.jwt_access_token_expire_minutes
        )
    
    to_encode = {
        "sub": str(user_id),
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access",
    }
    
    if extra_data:
        to_encode.update(extra_data)
    
    return jwt.encode(
        to_encode,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def create_refresh_token(
    user_id: UUID,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create a JWT refresh token for obtaining new access tokens.
    
    Refresh tokens are long-lived (default 7 days) and should be
    stored securely. They can only be used to get new access tokens,
    not for API authentication directly.
    
    Args:
        user_id: The UUID of the authenticated user
        expires_delta: Optional custom expiration time
        
    Returns:
        Encoded JWT refresh token string
    """
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            days=settings.jwt_refresh_token_expire_days
        )
    
    to_encode = {
        "sub": str(user_id),
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "refresh",
    }
    
    return jwt.encode(
        to_encode,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


# =============================================================================
# JWT TOKEN VERIFICATION
# =============================================================================

def decode_token(token: str) -> Optional[dict[str, Any]]:
    """
    Decode and verify a JWT token.
    
    Validates the signature and expiration. Returns None if token
    is invalid, expired, or has been tampered with.
    
    Args:
        token: The JWT token string to decode
        
    Returns:
        Token payload dict if valid, None otherwise
    """
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        return payload
    except JWTError:
        return None


def verify_access_token(token: str) -> Optional[dict[str, Any]]:
    """
    Verify an access token and return its payload.
    
    Checks that the token is valid AND is of type "access".
    
    Args:
        token: The JWT access token to verify
        
    Returns:
        Token payload if valid access token, None otherwise
    """
    payload = decode_token(token)
    if payload and payload.get("type") == "access":
        return payload
    return None


def verify_refresh_token(token: str) -> Optional[dict[str, Any]]:
    """
    Verify a refresh token and return its payload.
    
    Checks that the token is valid AND is of type "refresh".
    
    Args:
        token: The JWT refresh token to verify
        
    Returns:
        Token payload if valid refresh token, None otherwise
    """
    payload = decode_token(token)
    if payload and payload.get("type") == "refresh":
        return payload
    return None


def get_token_user_id(token: str) -> Optional[UUID]:
    """
    Extract user ID from a token without full validation.
    
    Useful when you need the user ID for logging even if token is expired.
    Note: This does NOT validate the token - use verify functions for that.
    
    Args:
        token: The JWT token to extract user ID from
        
    Returns:
        User UUID if extractable, None otherwise
    """
    payload = decode_token(token)
    if payload and "sub" in payload:
        try:
            return UUID(payload["sub"])
        except ValueError:
            return None
    return None


# =============================================================================
# SECURE TOKEN GENERATION (for email verification, password reset, etc.)
# =============================================================================

def generate_secure_token(length: int = 32) -> str:
    """
    Generate a cryptographically secure random token.
    
    Uses secrets.token_urlsafe which generates URL-safe base64 encoded
    random bytes. These tokens are suitable for:
    - Email verification links
    - Password reset links
    - Any one-time use security token
    
    Args:
        length: Number of random bytes (output will be longer due to base64)
        
    Returns:
        URL-safe random token string
    """
    return secrets.token_urlsafe(length)


def generate_verification_token() -> str:
    """
    Generate a token for email verification.
    
    Returns:
        32-byte URL-safe verification token
    """
    return generate_secure_token(32)


def generate_password_reset_token() -> str:
    """
    Generate a token for password reset.
    
    Returns:
        32-byte URL-safe password reset token
    """
    return generate_secure_token(32)


def get_password_reset_expiry() -> datetime:
    """
    Get the expiry time for a password reset token.
    
    Default is 1 hour from now.
    
    Returns:
        Datetime when the reset token should expire
    """
    return datetime.now(timezone.utc) + timedelta(hours=1)


# =============================================================================
# TOKEN BLACKLIST (for logout)
# These functions work with Redis to invalidate refresh tokens
# =============================================================================

# Redis key prefix for blacklisted tokens
BLACKLIST_PREFIX = "token_blacklist:"


async def blacklist_token(
    token: str,
    redis_client: Any,
    expires_in: Optional[int] = None,
) -> None:
    """
    Add a refresh token to the blacklist.
    
    Called during logout to invalidate the refresh token. The token
    is stored in Redis with an expiry matching the token's original expiry.
    
    Args:
        token: The refresh token to blacklist
        redis_client: Redis client instance
        expires_in: Seconds until blacklist entry expires (auto-cleanup)
    """
    # Use the token itself as the key (it's already unique)
    key = f"{BLACKLIST_PREFIX}{token}"
    
    if expires_in is None:
        # Default to refresh token lifetime
        expires_in = settings.jwt_refresh_token_expire_days * 24 * 60 * 60
    
    await redis_client.setex(key, expires_in, "1")


async def is_token_blacklisted(
    token: str,
    redis_client: Any,
) -> bool:
    """
    Check if a refresh token has been blacklisted.
    
    Called during token refresh to ensure the refresh token hasn't
    been invalidated by logout.
    
    Args:
        token: The refresh token to check
        redis_client: Redis client instance
        
    Returns:
        True if token is blacklisted, False otherwise
    """
    key = f"{BLACKLIST_PREFIX}{token}"
    result = await redis_client.get(key)
    return result is not None
