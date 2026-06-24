"""
User Model - Core user entity for authentication and profile management.

WHAT:
    SQLAlchemy ORM model representing users in the system. This is the central
    entity for all user-related operations including authentication, authorization,
    and profile management.

WHY:
    - Foundation for the entire authentication system
    - Stores credentials securely (hashed passwords only)
    - Tracks verification status for email confirmation flows
    - Supports password reset functionality with time-limited tokens
    - Enables soft-delete for data retention compliance
    - Records login activity for security auditing

WHAT IT DOES:
    - Stores user identity (email, name, avatar)
    - Manages authentication state (password hash, verification status)
    - Tracks email verification tokens and expiry
    - Tracks password reset tokens and expiry
    - Records last login timestamp for activity monitoring
    - Inherits UUID primary key, timestamps, and soft-delete from base classes
"""

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import BaseModel, SoftDeleteMixin

# Avoid circular imports - only import for type checking
if TYPE_CHECKING:
    from src.models.organization import Membership


class User(BaseModel, SoftDeleteMixin):
    """
    User model for authentication and profile management.
    
    This model handles:
    - User authentication (email/password)
    - Profile information (name, avatar, bio)
    - Email verification flow
    - Password reset flow
    - Login tracking
    
    Relationships:
    - memberships: Links to organizations the user belongs to
    """

    __tablename__ = "users"

    # =========================================================================
    # Authentication Fields
    # =========================================================================
    
    # Primary identifier for login - must be unique across the system
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )
    
    # Bcrypt hashed password - NEVER store plain text passwords
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    # =========================================================================
    # Profile Fields
    # =========================================================================
    
    full_name: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    
    avatar_url: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )
    
    bio: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # =========================================================================
    # Status Flags
    # =========================================================================
    
    # Can the user login? Set to False to disable account without deleting
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    
    # Does user have superuser privileges? Bypasses most permission checks
    is_superuser: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )
    
    # Has user verified their email address?
    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    # =========================================================================
    # Email Verification Fields
    # These fields support the email verification flow:
    # 1. User registers -> token generated -> email sent
    # 2. User clicks link -> token validated -> is_verified = True
    # =========================================================================
    
    # Random token sent via email for verification
    email_verification_token: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        index=True,  # Indexed for fast lookup during verification
    )
    
    # When the verification email was sent (for rate limiting)
    email_verification_sent_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # =========================================================================
    # Password Reset Fields
    # These fields support the password reset flow:
    # 1. User requests reset -> token generated -> email sent
    # 2. User clicks link -> enters new password -> token validated -> password updated
    # =========================================================================
    
    # Random token sent via email for password reset
    password_reset_token: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        index=True,  # Indexed for fast lookup during reset
    )
    
    # Token expiry time - typically 1 hour after generation
    password_reset_expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # =========================================================================
    # Activity Tracking
    # =========================================================================
    
    # Last successful login timestamp - useful for security auditing
    last_login_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # =========================================================================
    # Relationships
    # =========================================================================
    
    # User's organization memberships - defines which orgs user belongs to
    memberships: Mapped[list["Membership"]] = relationship(
        "Membership",
        back_populates="user",
        lazy="selectin",  # Eager load to avoid N+1 queries
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email})>"
    
    @property
    def is_email_verified(self) -> bool:
        """Alias for is_verified for clarity in email-related contexts."""
        return self.is_verified
