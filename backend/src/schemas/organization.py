"""
Organization Schemas - Request/Response DTOs for organization operations.

WHAT:
    Pydantic models for organization and membership API operations.
    Handles validation, serialization, and documentation for all
    organization-related endpoints.

WHY:
    - Multi-tenancy: Organizations are the core isolation boundary
    - Role Management: Control who can do what in each organization
    - Type Safety: Validate org data at API boundary
    - Clean API: Separate schemas for different operations

WHAT IT DOES:
    - OrganizationCreate/Update: Manage organization details
    - OrganizationResponse: Safe org data for API responses
    - MembershipSchemas: Handle member invites and role changes
    - MemberResponse: Member info with user details
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator
from slugify import slugify

from src.schemas.base import BaseSchema, PaginatedResponse
from src.schemas.user import UserBriefResponse


# =============================================================================
# ORGANIZATION RESPONSE SCHEMAS
# =============================================================================

class OrganizationResponse(BaseSchema):
    """
    Organization data for API responses.
    
    Contains all public organization info including owner details.
    
    Used by: GET /organizations/{id}, POST /organizations
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID = Field(
        ...,
        description="Unique organization identifier",
    )
    name: str = Field(
        ...,
        description="Organization display name",
    )
    slug: str = Field(
        ...,
        description="URL-friendly identifier",
    )
    description: Optional[str] = Field(
        default=None,
        description="Organization description",
    )
    logo_url: Optional[str] = Field(
        default=None,
        description="URL to organization logo",
    )
    settings: dict[str, Any] = Field(
        default_factory=dict,
        description="Organization settings",
    )
    owner_id: UUID = Field(
        ...,
        description="ID of the organization owner",
    )
    created_at: datetime = Field(
        ...,
        description="When the organization was created",
    )
    updated_at: datetime = Field(
        ...,
        description="When the organization was last updated",
    )


class OrganizationBriefResponse(BaseSchema):
    """
    Minimal organization info for embedding in other responses.
    
    Used when listing user's organizations or in membership responses.
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID = Field(
        ...,
        description="Unique organization identifier",
    )
    name: str = Field(
        ...,
        description="Organization display name",
    )
    slug: str = Field(
        ...,
        description="URL-friendly identifier",
    )
    logo_url: Optional[str] = Field(
        default=None,
        description="URL to organization logo",
    )


class OrganizationWithRoleResponse(OrganizationBriefResponse):
    """
    Organization info with user's role in it.
    
    Used when listing organizations for a user.
    """
    
    role: str = Field(
        ...,
        description="User's role in this organization",
    )


# =============================================================================
# ORGANIZATION CREATE/UPDATE SCHEMAS
# =============================================================================

class OrganizationCreate(BaseModel):
    """
    Schema for creating a new organization.
    
    The slug is auto-generated from the name if not provided.
    
    Used by: POST /organizations
    """
    
    name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Organization display name",
        examples=["Acme Corporation"],
    )
    slug: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=100,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
        description="URL-friendly identifier (auto-generated if not provided)",
        examples=["acme-corp"],
    )
    description: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Organization description",
    )
    logo_url: Optional[str] = Field(
        default=None,
        max_length=500,
        description="URL to organization logo",
    )
    settings: Optional[dict[str, Any]] = Field(
        default=None,
        description="Initial organization settings",
    )
    
    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Strip whitespace and validate name."""
        v = v.strip()
        if not v:
            raise ValueError("Organization name cannot be empty")
        return v
    
    @field_validator("slug")
    @classmethod
    def validate_slug(cls, v: Optional[str]) -> Optional[str]:
        """Validate slug format if provided."""
        if v is not None:
            v = v.lower().strip()
            if not v:
                return None
        return v
    
    def get_slug(self) -> str:
        """Get slug, generating from name if not provided."""
        if self.slug:
            return self.slug
        return slugify(self.name, max_length=100)


class OrganizationUpdate(BaseModel):
    """
    Schema for updating an organization.
    
    All fields are optional - only provided fields will be updated.
    Note: slug cannot be changed after creation (for URL stability).
    
    Used by: PUT /organizations/{id}
    """
    
    name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=255,
        description="Organization display name",
    )
    description: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Organization description",
    )
    logo_url: Optional[str] = Field(
        default=None,
        max_length=500,
        description="URL to organization logo",
    )
    settings: Optional[dict[str, Any]] = Field(
        default=None,
        description="Organization settings (merged with existing)",
    )
    
    @field_validator("name")
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        """Strip whitespace if provided."""
        if v is not None:
            v = v.strip()
            if not v:
                return None
        return v


# =============================================================================
# MEMBERSHIP RESPONSE SCHEMAS
# =============================================================================

class MemberResponse(BaseSchema):
    """
    Organization member with user details and role.
    
    Used by: GET /organizations/{id}/members
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID = Field(
        ...,
        description="Membership ID",
    )
    user_id: UUID = Field(
        ...,
        description="User ID",
    )
    organization_id: UUID = Field(
        ...,
        description="Organization ID",
    )
    role: str = Field(
        ...,
        description="Member's role (owner, admin, member, viewer)",
    )
    user: UserBriefResponse = Field(
        ...,
        description="User details",
    )
    created_at: datetime = Field(
        ...,
        description="When the membership was created",
    )


class MemberBriefResponse(BaseSchema):
    """
    Brief member info without full user details.
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    user_id: UUID = Field(
        ...,
        description="User ID",
    )
    role: str = Field(
        ...,
        description="Member's role",
    )
    email: str = Field(
        ...,
        description="User's email",
    )
    full_name: Optional[str] = Field(
        default=None,
        description="User's full name",
    )


# =============================================================================
# MEMBERSHIP CREATE/UPDATE SCHEMAS
# =============================================================================

class MemberInvite(BaseModel):
    """
    Schema for inviting a new member to an organization.
    
    Used by: POST /organizations/{id}/members
    """
    
    email: str = Field(
        ...,
        description="Email of user to invite",
        examples=["newmember@example.com"],
    )
    role: str = Field(
        default="member",
        description="Role to assign (admin, member, viewer)",
        examples=["member"],
    )
    
    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        """Validate role is allowed for invitation."""
        allowed_roles = ("admin", "member", "viewer")
        v = v.lower()
        if v not in allowed_roles:
            raise ValueError(f"Role must be one of: {', '.join(allowed_roles)}")
        # Cannot invite as owner - owner is set at creation
        if v == "owner":
            raise ValueError("Cannot invite as owner. Transfer ownership instead.")
        return v


class MemberRoleUpdate(BaseModel):
    """
    Schema for updating a member's role.
    
    Used by: PUT /organizations/{id}/members/{user_id}
    """
    
    role: str = Field(
        ...,
        description="New role (admin, member, viewer)",
        examples=["admin"],
    )
    
    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        """Validate role is allowed."""
        allowed_roles = ("admin", "member", "viewer")
        v = v.lower()
        if v not in allowed_roles:
            raise ValueError(f"Role must be one of: {', '.join(allowed_roles)}")
        return v


# =============================================================================
# LIST RESPONSE SCHEMAS
# =============================================================================

class OrganizationListResponse(PaginatedResponse):
    """
    Paginated list of organizations.
    
    Used by: GET /organizations
    """
    
    items: list[OrganizationWithRoleResponse] = Field(
        ...,
        description="List of organizations with user's role",
    )


class MemberListResponse(PaginatedResponse):
    """
    Paginated list of organization members.
    
    Used by: GET /organizations/{id}/members
    """
    
    items: list[MemberResponse] = Field(
        ...,
        description="List of members",
    )
