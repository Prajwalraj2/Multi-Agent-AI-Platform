"""
Organization Service - Business logic for organization management.

WHAT:
    Service class containing all organization and membership business logic.
    Handles org creation, member management, role assignments, and access control.

WHY:
    - Multi-tenancy: Core isolation boundary for all data
    - Access Control: Enforce who can do what in organizations
    - Business Rules: Ownership transfer, member limits, etc.
    - Audit Trail: Track org changes for compliance

WHAT IT DOES:
    - create_organization(): Create org with owner membership
    - update_organization(): Update org details (admin/owner only)
    - delete_organization(): Soft-delete org (owner only)
    - invite_member(): Add user to organization
    - update_member_role(): Change member's role
    - remove_member(): Remove user from organization
    - transfer_ownership(): Transfer org ownership to another member
"""

import structlog
from typing import Optional, Sequence, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import (
    BadRequestException,
    NotFoundException,
    ForbiddenException,
    ConflictException,
)
from src.models.organization import Organization, Membership
from src.models.user import User
from src.repositories.organization import OrganizationRepository, MembershipRepository
from src.repositories.user import UserRepository
from src.schemas.organization import (
    OrganizationCreate,
    OrganizationUpdate,
    MemberInvite,
    MemberRoleUpdate,
)
from src.services.base import BaseService

logger = structlog.get_logger()


class OrganizationService(BaseService[Organization, OrganizationRepository]):
    """
    Service for organization management operations.
    
    Handles:
    - Organization CRUD with ownership
    - Member invitations and removals
    - Role management
    - Access control enforcement
    """
    
    def __init__(self, db: AsyncSession):
        """
        Initialize organization service.
        
        Args:
            db: Async database session
        """
        super().__init__(OrganizationRepository(db))
        self.org_repo = self.repository
        self.membership_repo = MembershipRepository(db)
        self.user_repo = UserRepository(db)
    
    # =========================================================================
    # ORGANIZATION CRUD
    # =========================================================================
    
    async def create_organization(
        self,
        data: OrganizationCreate,
        owner: User,
    ) -> Organization:
        """
        Create a new organization with the creator as owner.
        
        Flow:
        1. Generate/validate slug
        2. Check slug uniqueness
        3. Create organization
        4. Create owner membership
        
        Args:
            data: Organization creation data
            owner: User who will own the organization
            
        Returns:
            Created organization
            
        Raises:
            ConflictException: If slug already exists
        """
        # Get or generate slug
        slug = data.get_slug()
        
        # Check slug uniqueness
        if await self.org_repo.slug_exists(slug):
            raise ConflictException(f"Organization with slug '{slug}' already exists")
        
        # Create organization
        org = await self.org_repo.create({
            "name": data.name,
            "slug": slug,
            "description": data.description,
            "logo_url": data.logo_url,
            "settings": data.settings or {},
            "owner_id": owner.id,
        })
        
        # Create owner membership
        await self.membership_repo.create({
            "user_id": owner.id,
            "organization_id": org.id,
            "role": "owner",
        })
        
        logger.info(
            "organization_created",
            org_id=str(org.id),
            slug=org.slug,
            owner_id=str(owner.id),
        )
        
        return org
    
    async def get_organization(
        self,
        org_id: UUID,
        user: Optional[User] = None,
    ) -> Optional[Organization]:
        """
        Get organization by ID with optional access check.
        
        Args:
            org_id: Organization ID
            user: Optional user for membership check
            
        Returns:
            Organization if found and accessible
            
        Raises:
            ForbiddenException: If user is not a member
        """
        org = await self.org_repo.get(org_id)
        if not org or org.deleted_at:
            return None
        
        # Check membership if user provided
        if user and not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(
                user.id, org_id
            )
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        return org
    
    async def get_organization_by_slug(
        self,
        slug: str,
        user: Optional[User] = None,
    ) -> Optional[Organization]:
        """
        Get organization by slug with optional access check.
        
        Args:
            slug: Organization slug
            user: Optional user for membership check
            
        Returns:
            Organization if found and accessible
        """
        org = await self.org_repo.get_by_slug(slug)
        if not org:
            return None
        
        if user and not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(
                user.id, org.id
            )
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        return org
    
    async def update_organization(
        self,
        org_id: UUID,
        data: OrganizationUpdate,
        user: User,
    ) -> Optional[Organization]:
        """
        Update organization details.
        
        Only admins and owners can update.
        
        Args:
            org_id: Organization ID
            data: Update data
            user: User making the update
            
        Returns:
            Updated organization
            
        Raises:
            ForbiddenException: If user cannot update
        """
        org = await self.org_repo.get(org_id)
        if not org or org.deleted_at:
            return None
        
        # Check permission
        if not user.is_superuser:
            can_update = await self.membership_repo.is_admin(user.id, org_id)
            if not can_update:
                raise ForbiddenException("Only admins can update organization")
        
        # Build update dict
        update_data = {}
        if data.name is not None:
            update_data["name"] = data.name
        if data.description is not None:
            update_data["description"] = data.description
        if data.logo_url is not None:
            update_data["logo_url"] = data.logo_url
        if data.settings is not None:
            # Merge settings instead of replacing
            update_data["settings"] = {**org.settings, **data.settings}
        
        if not update_data:
            return org
        
        updated_org = await self.org_repo.update(db_obj=org, obj_in=update_data)
        
        logger.info(
            "organization_updated",
            org_id=str(org_id),
            updated_by=str(user.id),
            fields=list(update_data.keys()),
        )
        
        return updated_org
    
    async def delete_organization(
        self,
        org_id: UUID,
        user: User,
    ) -> bool:
        """
        Delete (soft-delete) an organization.
        
        Only the owner can delete.
        
        Args:
            org_id: Organization ID
            user: User requesting deletion
            
        Returns:
            True if deleted
            
        Raises:
            ForbiddenException: If user is not owner
        """
        org = await self.org_repo.get(org_id)
        if not org or org.deleted_at:
            return False
        
        # Only owner can delete (or superuser)
        if not user.is_superuser:
            is_owner = await self.membership_repo.is_owner(user.id, org_id)
            if not is_owner:
                raise ForbiddenException("Only the owner can delete the organization")
        
        result = await self.org_repo.delete(org_id)
        
        if result:
            logger.info(
                "organization_deleted",
                org_id=str(org_id),
                deleted_by=str(user.id),
            )
        
        return result
    
    # =========================================================================
    # USER'S ORGANIZATIONS
    # =========================================================================
    
    async def get_user_organizations(
        self,
        user_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[Sequence[Tuple[Organization, str]], int]:
        """
        Get all organizations a user belongs to.
        
        Args:
            user_id: User ID
            page: Page number
            page_size: Items per page
            
        Returns:
            Tuple of (list of (org, role) tuples, total count)
        """
        skip = (page - 1) * page_size
        
        orgs = await self.org_repo.get_user_organizations(
            user_id,
            skip=skip,
            limit=page_size,
        )
        total = await self.org_repo.count_user_organizations(user_id)
        
        return orgs, total
    
    # =========================================================================
    # MEMBER MANAGEMENT
    # =========================================================================
    
    async def invite_member(
        self,
        org_id: UUID,
        data: MemberInvite,
        inviter: User,
    ) -> Membership:
        """
        Invite a user to an organization.
        
        The user must already exist in the system.
        
        Args:
            org_id: Organization ID
            data: Invite data (email, role)
            inviter: User sending the invite
            
        Returns:
            Created membership
            
        Raises:
            ForbiddenException: If inviter cannot manage members
            NotFoundException: If user email not found
            ConflictException: If user is already a member
        """
        # Check inviter permission
        if not inviter.is_superuser:
            can_invite = await self.membership_repo.can_manage_members(inviter.id, org_id)
            if not can_invite:
                raise ForbiddenException("Only admins can invite members")
        
        # Find user by email
        user = await self.user_repo.get_by_email(data.email)
        if not user:
            raise NotFoundException(
                resource="User",
                resource_id=data.email,
            )
        
        # Check not already a member
        existing = await self.membership_repo.get_by_user_and_org(user.id, org_id)
        if existing:
            raise ConflictException("User is already a member of this organization")
        
        # Create membership
        membership = await self.membership_repo.create({
            "user_id": user.id,
            "organization_id": org_id,
            "role": data.role,
        })
        
        # Reload with user details
        membership = await self.membership_repo.get_by_user_and_org(user.id, org_id)
        
        logger.info(
            "member_invited",
            org_id=str(org_id),
            user_id=str(user.id),
            role=data.role,
            invited_by=str(inviter.id),
        )
        
        # TODO: Send invitation email
        
        return membership
    
    async def get_members(
        self,
        org_id: UUID,
        user: User,
        *,
        page: int = 1,
        page_size: int = 20,
        role: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Tuple[Sequence[Membership], int]:
        """
        Get members of an organization.
        
        Args:
            org_id: Organization ID
            user: User requesting the list
            page: Page number
            page_size: Items per page
            role: Filter by role
            search: Search in email/name
            
        Returns:
            Tuple of (members list, total count)
            
        Raises:
            ForbiddenException: If user is not a member
        """
        # Check membership
        if not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        skip = (page - 1) * page_size
        
        members = await self.membership_repo.get_org_members(
            org_id,
            skip=skip,
            limit=page_size,
            role=role,
            search=search,
        )
        total = await self.membership_repo.count_org_members(
            org_id,
            role=role,
            search=search,
        )
        
        return members, total
    
    async def update_member_role(
        self,
        org_id: UUID,
        member_user_id: UUID,
        data: MemberRoleUpdate,
        updater: User,
    ) -> Optional[Membership]:
        """
        Update a member's role.
        
        Args:
            org_id: Organization ID
            member_user_id: User ID of member to update
            data: New role data
            updater: User making the update
            
        Returns:
            Updated membership
            
        Raises:
            ForbiddenException: If updater cannot manage members
            BadRequestException: If trying to demote owner
        """
        # Check updater permission
        if not updater.is_superuser:
            can_manage = await self.membership_repo.can_manage_members(updater.id, org_id)
            if not can_manage:
                raise ForbiddenException("Only admins can update member roles")
        
        # Get target membership
        membership = await self.membership_repo.get_by_user_and_org(member_user_id, org_id)
        if not membership:
            return None
        
        # Cannot change owner's role (must transfer ownership instead)
        if membership.role == "owner":
            raise BadRequestException(
                "Cannot change owner's role. Use transfer ownership instead."
            )
        
        # Cannot promote to owner via role update
        if data.role == "owner":
            raise BadRequestException(
                "Cannot promote to owner. Use transfer ownership instead."
            )
        
        # Update role
        updated = await self.membership_repo.update_role(
            member_user_id,
            org_id,
            data.role,
        )
        
        if updated:
            logger.info(
                "member_role_updated",
                org_id=str(org_id),
                user_id=str(member_user_id),
                new_role=data.role,
                updated_by=str(updater.id),
            )
        
        return updated
    
    async def remove_member(
        self,
        org_id: UUID,
        member_user_id: UUID,
        remover: User,
    ) -> bool:
        """
        Remove a member from an organization.
        
        Args:
            org_id: Organization ID
            member_user_id: User ID of member to remove
            remover: User removing the member
            
        Returns:
            True if removed
            
        Raises:
            ForbiddenException: If remover cannot manage members
            BadRequestException: If trying to remove owner
        """
        # Check remover permission (or user removing themselves)
        if remover.id != member_user_id and not remover.is_superuser:
            can_manage = await self.membership_repo.can_manage_members(remover.id, org_id)
            if not can_manage:
                raise ForbiddenException("Only admins can remove members")
        
        # Get target membership
        membership = await self.membership_repo.get_by_user_and_org(member_user_id, org_id)
        if not membership:
            return False
        
        # Cannot remove owner
        if membership.role == "owner":
            raise BadRequestException(
                "Cannot remove the owner. Transfer ownership first."
            )
        
        result = await self.membership_repo.remove_member(member_user_id, org_id)
        
        if result:
            logger.info(
                "member_removed",
                org_id=str(org_id),
                user_id=str(member_user_id),
                removed_by=str(remover.id),
            )
        
        return result
    
    # =========================================================================
    # OWNERSHIP TRANSFER
    # =========================================================================
    
    async def transfer_ownership(
        self,
        org_id: UUID,
        new_owner_id: UUID,
        current_owner: User,
    ) -> Tuple[Membership, Membership]:
        """
        Transfer organization ownership to another member.
        
        The current owner becomes an admin.
        
        Args:
            org_id: Organization ID
            new_owner_id: User ID of new owner
            current_owner: Current owner user
            
        Returns:
            Tuple of (new owner membership, old owner membership)
            
        Raises:
            ForbiddenException: If current user is not owner
            NotFoundException: If new owner is not a member
        """
        # Verify current owner
        if not current_owner.is_superuser:
            is_owner = await self.membership_repo.is_owner(current_owner.id, org_id)
            if not is_owner:
                raise ForbiddenException("Only the owner can transfer ownership")
        
        # Get new owner's membership
        new_owner_membership = await self.membership_repo.get_by_user_and_org(
            new_owner_id, org_id
        )
        if not new_owner_membership:
            raise NotFoundException(resource="Member", resource_id=str(new_owner_id))
        
        # Get current owner's membership
        old_owner_membership = await self.membership_repo.get_by_user_and_org(
            current_owner.id, org_id
        )
        
        # Update organization owner_id
        org = await self.org_repo.get(org_id)
        await self.org_repo.update(db_obj=org, obj_in={"owner_id": new_owner_id})
        
        # Update roles
        new_owner_updated = await self.membership_repo.update_role(
            new_owner_id, org_id, "owner"
        )
        old_owner_updated = await self.membership_repo.update_role(
            current_owner.id, org_id, "admin"
        )
        
        logger.info(
            "ownership_transferred",
            org_id=str(org_id),
            new_owner_id=str(new_owner_id),
            old_owner_id=str(current_owner.id),
        )
        
        return new_owner_updated, old_owner_updated
