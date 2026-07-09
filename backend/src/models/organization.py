"""
Organization Model - Multi-tenant organization entity.

WHAT:
    SQLAlchemy ORM models for Organization and Membership. These models enable
    multi-tenancy where users can belong to multiple organizations with different
    roles in each.

WHY:
    - Multi-tenancy support: Each organization has isolated data
    - Role-based access: Users have different permissions per organization
    - Team collaboration: Multiple users can work together in an organization
    - SaaS model: Supports billing and plans at organization level

WHAT IT DOES:
    - Organization: Represents a company/team with its own settings and members
    - Membership: Junction table linking users to organizations with roles
    - Supports owner relationship for billing/admin purposes
    - Stores org-specific settings as JSON for flexibility
"""

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import BaseModel, SoftDeleteMixin

# Avoid circular imports - only import for type checking
if TYPE_CHECKING:
    from src.models.user import User
    from src.models.agent import Agent


class Organization(BaseModel, SoftDeleteMixin):
    """
    Organization model for multi-tenant support.
    
    Each organization represents a separate workspace with its own:
    - Members with assigned roles
    - Agents and tasks
    - Settings and configurations
    - Billing plan (future)
    """

    __tablename__ = "organizations"

    # =========================================================================
    # Basic Information
    # =========================================================================
    
    # Display name of the organization
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    
    # URL-friendly identifier (e.g., "acme-corp")
    slug: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
    )
    
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    
    logo_url: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )

    # =========================================================================
    # Configuration
    # =========================================================================
    
    # Flexible JSON settings for org-specific configuration
    # Examples: default_agent_model, notification_preferences, feature_flags
    settings: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )

    # =========================================================================
    # Ownership
    # =========================================================================
    
    # The user who created/owns this organization (for billing purposes)
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
    )

    # =========================================================================
    # Relationships
    # =========================================================================
    
    # Organization owner - has full admin rights and billing responsibility
    owner: Mapped["User"] = relationship(
        "User",
        foreign_keys=[owner_id],
        lazy="joined",
    )
    
    # All memberships for this organization
    memberships: Mapped[list["Membership"]] = relationship(
        "Membership",
        back_populates="organization",
        lazy="selectin",
        cascade="all, delete-orphan",
    )
    
    # All agents belonging to this organization
    agents: Mapped[list["Agent"]] = relationship(
        "Agent",
        back_populates="organization",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Organization(id={self.id}, slug={self.slug})>"


class Membership(BaseModel):
    """
    User-Organization membership junction table.
    
    Defines the relationship between users and organizations including:
    - Which organizations a user belongs to
    - What role the user has in each organization
    
    Roles:
    - owner: Full control, can delete organization
    - admin: Can manage members, settings, and all resources
    - member: Can create and manage own resources
    - viewer: Read-only access (future)
    """

    __tablename__ = "memberships"
    
    # Ensure a user can only have one membership per organization
    __table_args__ = (
        UniqueConstraint("user_id", "organization_id", name="uq_user_organization"),
    )

    # =========================================================================
    # Foreign Keys
    # =========================================================================
    
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    
    # =========================================================================
    # Role
    # =========================================================================
    
    # User's role in this organization: owner, admin, member, viewer
    role: Mapped[str] = mapped_column(
        String(50),
        default="member",
        nullable=False,
    )

    # =========================================================================
    # Relationships
    # =========================================================================
    
    # The user who has this membership
    user: Mapped["User"] = relationship(
        "User",
        back_populates="memberships",
        lazy="joined",
    )
    
    # The organization this membership is for
    organization: Mapped["Organization"] = relationship(
        "Organization",
        back_populates="memberships",
        lazy="joined",
    )

    def __repr__(self) -> str:
        return f"<Membership(user={self.user_id}, org={self.organization_id}, role={self.role})>"
    
    @property
    def is_owner(self) -> bool:
        """Check if this membership has owner role."""
        return self.role == "owner"
    
    @property
    def is_admin(self) -> bool:
        """Check if this membership has admin or owner role."""
        return self.role in ("owner", "admin")
    
    @property
    def can_manage_members(self) -> bool:
        """Check if this membership can manage other members."""
        return self.role in ("owner", "admin")
