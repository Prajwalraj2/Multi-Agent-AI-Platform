"""
Organization API Routes - HTTP endpoints for organization management.

WHAT:
    FastAPI router for all organization-related HTTP endpoints including
    organization CRUD and member management.

WHY:
    - Multi-tenancy: Organizations are the core isolation boundary
    - Team Management: Handle member invites, roles, and access
    - Clean API: RESTful endpoints for org operations

WHAT IT DOES:
    Organization Endpoints:
    - GET /organizations - List user's organizations
    - POST /organizations - Create organization
    - GET /organizations/{id} - Get organization details
    - PUT /organizations/{id} - Update organization
    - DELETE /organizations/{id} - Delete organization
    
    Member Endpoints:
    - GET /organizations/{id}/members - List members
    - POST /organizations/{id}/members - Invite member
    - PUT /organizations/{id}/members/{user_id} - Update member role
    - DELETE /organizations/{id}/members/{user_id} - Remove member
    - POST /organizations/{id}/transfer-ownership - Transfer ownership
"""

from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.core.dependencies import CurrentUser
from src.core.exceptions import NotFoundException
from src.models.user import User
from src.schemas.organization import (
    OrganizationCreate,
    OrganizationUpdate,
    OrganizationResponse,
    OrganizationListResponse,
    OrganizationWithRoleResponse,
    MemberInvite,
    MemberRoleUpdate,
    MemberResponse,
    MemberListResponse,
)
from src.schemas.base import MessageResponse
from src.services.organization import OrganizationService

# Create router with prefix and tags for OpenAPI docs
router = APIRouter(
    prefix="/organizations",
    tags=["Organizations"],
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Not authorized"},
        404: {"description": "Organization not found"},
    },
)


# =============================================================================
# ORGANIZATION CRUD
# =============================================================================

@router.get(
    "",
    response_model=OrganizationListResponse,
    summary="List organizations",
    description="Get all organizations the current user belongs to.",
)
async def list_organizations(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
):
    """
    List all organizations the current user is a member of.
    
    Returns organizations with the user's role in each.
    """
    org_service = OrganizationService(db)
    
    orgs_with_roles, total = await org_service.get_user_organizations(
        current_user.id,
        page=page,
        page_size=page_size,
    )
    
    # Convert to response format
    items = [
        OrganizationWithRoleResponse(
            id=org.id,
            name=org.name,
            slug=org.slug,
            logo_url=org.logo_url,
            role=role,
        )
        for org, role in orgs_with_roles
    ]
    
    total_pages = (total + page_size - 1) // page_size
    
    return OrganizationListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post(
    "",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create organization",
    description="Create a new organization. The creator becomes the owner.",
)
async def create_organization(
    data: OrganizationCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
):
    """
    Create a new organization.
    
    The current user becomes the owner with full admin rights.
    A unique slug is generated from the name if not provided.
    """
    org_service = OrganizationService(db)
    org = await org_service.create_organization(data, current_user)
    return org


@router.get(
    "/{org_id}",
    response_model=OrganizationResponse,
    summary="Get organization",
    description="Get organization details by ID.",
)
async def get_organization(
    org_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
):
    """
    Get organization details.
    
    User must be a member of the organization to view it.
    """
    org_service = OrganizationService(db)
    org = await org_service.get_organization(org_id, current_user)
    
    if not org:
        raise NotFoundException(resource="Organization", resource_id=str(org_id))
    
    return org


@router.put(
    "/{org_id}",
    response_model=OrganizationResponse,
    summary="Update organization",
    description="Update organization details. Admin or owner only.",
)
async def update_organization(
    org_id: UUID,
    data: OrganizationUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
):
    """
    Update organization details.
    
    Only admins and owners can update organization settings.
    The slug cannot be changed after creation.
    """
    org_service = OrganizationService(db)
    org = await org_service.update_organization(org_id, data, current_user)
    
    if not org:
        raise NotFoundException(resource="Organization", resource_id=str(org_id))
    
    return org


@router.delete(
    "/{org_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete organization",
    description="Delete organization. Owner only.",
)
async def delete_organization(
    org_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
):
    """
    Delete an organization.
    
    Only the owner can delete the organization.
    This performs a soft delete - data is retained but marked as deleted.
    """
    org_service = OrganizationService(db)
    deleted = await org_service.delete_organization(org_id, current_user)
    
    if not deleted:
        raise NotFoundException(resource="Organization", resource_id=str(org_id))
    
    return None


# =============================================================================
# MEMBER MANAGEMENT
# =============================================================================

@router.get(
    "/{org_id}/members",
    response_model=MemberListResponse,
    summary="List members",
    description="Get all members of an organization.",
)
async def list_members(
    org_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="Items per page")] = 20,
    role: Annotated[Optional[str], Query(description="Filter by role")] = None,
    search: Annotated[Optional[str], Query(description="Search email/name")] = None,
):
    """
    List all members of an organization.
    
    User must be a member to view the member list.
    Supports filtering by role and searching by email/name.
    """
    org_service = OrganizationService(db)
    
    members, total = await org_service.get_members(
        org_id,
        current_user,
        page=page,
        page_size=page_size,
        role=role,
        search=search,
    )
    
    items = [MemberResponse.model_validate(m) for m in members]
    total_pages = (total + page_size - 1) // page_size
    
    return MemberListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post(
    "/{org_id}/members",
    response_model=MemberResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Invite member",
    description="Invite a user to the organization. Admin or owner only.",
)
async def invite_member(
    org_id: UUID,
    data: MemberInvite,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
):
    """
    Invite a user to join the organization.
    
    The user must already have an account in the system.
    Only admins and owners can invite new members.
    """
    org_service = OrganizationService(db)
    membership = await org_service.invite_member(org_id, data, current_user)
    return membership


@router.put(
    "/{org_id}/members/{user_id}",
    response_model=MemberResponse,
    summary="Update member role",
    description="Update a member's role. Admin or owner only.",
)
async def update_member_role(
    org_id: UUID,
    user_id: UUID,
    data: MemberRoleUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
):
    """
    Update a member's role in the organization.
    
    Only admins and owners can change member roles.
    Cannot change the owner's role - use transfer ownership instead.
    """
    org_service = OrganizationService(db)
    membership = await org_service.update_member_role(
        org_id, user_id, data, current_user
    )
    
    if not membership:
        raise NotFoundException(resource="Member", resource_id=str(user_id))
    
    return membership


@router.delete(
    "/{org_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove member",
    description="Remove a member from the organization. Admin or owner only.",
)
async def remove_member(
    org_id: UUID,
    user_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
):
    """
    Remove a member from the organization.
    
    Admins and owners can remove members.
    Users can also remove themselves (leave organization).
    Cannot remove the owner - transfer ownership first.
    """
    org_service = OrganizationService(db)
    removed = await org_service.remove_member(org_id, user_id, current_user)
    
    if not removed:
        raise NotFoundException(resource="Member", resource_id=str(user_id))
    
    return None


# =============================================================================
# OWNERSHIP
# =============================================================================

@router.post(
    "/{org_id}/transfer-ownership",
    response_model=MessageResponse,
    summary="Transfer ownership",
    description="Transfer organization ownership to another member. Owner only.",
)
async def transfer_ownership(
    org_id: UUID,
    new_owner_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
):
    """
    Transfer organization ownership to another member.
    
    Only the current owner can transfer ownership.
    The current owner becomes an admin after transfer.
    The new owner must already be a member of the organization.
    """
    org_service = OrganizationService(db)
    await org_service.transfer_ownership(org_id, new_owner_id, current_user)
    
    return MessageResponse(
        message="Ownership transferred successfully",
        success=True,
    )


# =============================================================================
# LEAVE ORGANIZATION (Convenience endpoint)
# =============================================================================

@router.post(
    "/{org_id}/leave",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Leave organization",
    description="Leave an organization (remove yourself as member).",
)
async def leave_organization(
    org_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
):
    """
    Leave an organization.
    
    Removes the current user from the organization.
    Owners cannot leave - transfer ownership first.
    """
    org_service = OrganizationService(db)
    removed = await org_service.remove_member(org_id, current_user.id, current_user)
    
    if not removed:
        raise NotFoundException(resource="Membership", resource_id=str(org_id))
    
    return None
