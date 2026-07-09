"""
Organization Repository - Database operations for Organization and Membership.

WHAT:
    Repository classes for organization and membership database operations.
    Handles all direct database interactions for multi-tenancy features.

WHY:
    - Encapsulation: All org/membership queries in one place
    - Multi-tenancy: Core data access for tenant isolation
    - Performance: Optimized queries for common org operations
    - Reusability: Same queries used by multiple services

WHAT IT DOES:
    - OrganizationRepository: CRUD + slug lookup, member count
    - MembershipRepository: Manage user-org relationships and roles
"""

from datetime import datetime, timezone
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models.organization import Organization, Membership
from src.models.user import User
from src.repositories.base import BaseRepository


class OrganizationRepository(BaseRepository[Organization]):
    """
    Repository for Organization model database operations.
    
    Provides:
    - Standard CRUD operations (inherited)
    - Slug-based lookup
    - User's organizations listing
    - Member count and statistics
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize Organization repository."""
        super().__init__(Organization, db)
    
    # =========================================================================
    # LOOKUP QUERIES
    # =========================================================================
    
    async def get_by_slug(self, slug: str) -> Optional[Organization]:
        """
        Fetch organization by its URL slug.
        
        Args:
            slug: The URL-friendly identifier (e.g., "acme-corp")
            
        Returns:
            Organization if found, None otherwise
        """
        query = select(Organization).where(
            Organization.slug == slug.lower(),
            Organization.deleted_at.is_(None),
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def slug_exists(self, slug: str, exclude_id: Optional[UUID] = None) -> bool:
        """
        Check if a slug is already in use.
        
        Args:
            slug: The slug to check
            exclude_id: Optional org ID to exclude (for updates)
            
        Returns:
            True if slug exists
        """
        query = select(func.count()).select_from(Organization).where(
            Organization.slug == slug.lower(),
            Organization.deleted_at.is_(None),
        )
        
        if exclude_id:
            query = query.where(Organization.id != exclude_id)
        
        result = await self.db.execute(query)
        count = result.scalar()
        return count > 0
    
    async def get_with_members(self, org_id: UUID) -> Optional[Organization]:
        """
        Fetch organization with all memberships eagerly loaded.
        
        Args:
            org_id: Organization ID
            
        Returns:
            Organization with memberships loaded, or None
        """
        query = (
            select(Organization)
            .options(selectinload(Organization.memberships).selectinload(Membership.user))
            .where(
                Organization.id == org_id,
                Organization.deleted_at.is_(None),
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    # =========================================================================
    # USER'S ORGANIZATIONS
    # =========================================================================
    
    async def get_user_organizations(
        self,
        user_id: UUID,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> Sequence[tuple[Organization, str]]:
        """
        Get all organizations a user belongs to, with their role.
        
        Args:
            user_id: The user's ID
            skip: Pagination offset
            limit: Max results
            
        Returns:
            Sequence of (Organization, role) tuples
        """
        query = (
            select(Organization, Membership.role)
            .join(Membership, Membership.organization_id == Organization.id)
            .where(
                Membership.user_id == user_id,
                Organization.deleted_at.is_(None),
            )
            .order_by(Organization.name)
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(query)
        return result.all()
    
    async def count_user_organizations(self, user_id: UUID) -> int:
        """
        Count organizations a user belongs to.
        
        Args:
            user_id: The user's ID
            
        Returns:
            Number of organizations
        """
        query = (
            select(func.count())
            .select_from(Organization)
            .join(Membership, Membership.organization_id == Organization.id)
            .where(
                Membership.user_id == user_id,
                Organization.deleted_at.is_(None),
            )
        )
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    # =========================================================================
    # STATISTICS
    # =========================================================================
    
    async def get_member_count(self, org_id: UUID) -> int:
        """
        Get the number of members in an organization.
        
        Args:
            org_id: Organization ID
            
        Returns:
            Number of members
        """
        query = (
            select(func.count())
            .select_from(Membership)
            .where(Membership.organization_id == org_id)
        )
        result = await self.db.execute(query)
        return result.scalar() or 0


class MembershipRepository(BaseRepository[Membership]):
    """
    Repository for Membership model database operations.
    
    Provides:
    - Standard CRUD operations (inherited)
    - User-org membership lookup
    - Role management
    - Member listing with user details
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize Membership repository."""
        super().__init__(Membership, db)
    
    # =========================================================================
    # MEMBERSHIP LOOKUPS
    # =========================================================================
    
    async def get_by_user_and_org(
        self,
        user_id: UUID,
        org_id: UUID,
    ) -> Optional[Membership]:
        """
        Get membership for a specific user in an organization.
        
        Args:
            user_id: User ID
            org_id: Organization ID
            
        Returns:
            Membership if exists, None otherwise
        """
        query = select(Membership).where(
            Membership.user_id == user_id,
            Membership.organization_id == org_id,
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def exists_for_user_and_org(
        self,
        user_id: UUID,
        org_id: UUID,
    ) -> bool:
        """
        Check if a membership exists.
        
        Args:
            user_id: User ID
            org_id: Organization ID
            
        Returns:
            True if membership exists
        """
        query = (
            select(func.count())
            .select_from(Membership)
            .where(
                Membership.user_id == user_id,
                Membership.organization_id == org_id,
            )
        )
        result = await self.db.execute(query)
        return (result.scalar() or 0) > 0
    
    async def get_user_role(
        self,
        user_id: UUID,
        org_id: UUID,
    ) -> Optional[str]:
        """
        Get user's role in an organization.
        
        Args:
            user_id: User ID
            org_id: Organization ID
            
        Returns:
            Role string if member, None otherwise
        """
        query = select(Membership.role).where(
            Membership.user_id == user_id,
            Membership.organization_id == org_id,
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    # =========================================================================
    # MEMBER LISTING
    # =========================================================================
    
    async def get_org_members(
        self,
        org_id: UUID,
        *,
        skip: int = 0,
        limit: int = 100,
        role: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Sequence[Membership]:
        """
        Get members of an organization with user details.
        
        Args:
            org_id: Organization ID
            skip: Pagination offset
            limit: Max results
            role: Filter by role
            search: Search in user email/name
            
        Returns:
            Sequence of Membership objects with user loaded
        """
        query = (
            select(Membership)
            .options(selectinload(Membership.user))
            .join(User, User.id == Membership.user_id)
            .where(Membership.organization_id == org_id)
        )
        
        if role:
            query = query.where(Membership.role == role)
        
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    User.email.ilike(search_term),
                    User.full_name.ilike(search_term),
                )
            )
        
        query = query.order_by(Membership.created_at.desc()).offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def count_org_members(
        self,
        org_id: UUID,
        *,
        role: Optional[str] = None,
        search: Optional[str] = None,
    ) -> int:
        """
        Count members in an organization.
        
        Args:
            org_id: Organization ID
            role: Filter by role
            search: Search in user email/name
            
        Returns:
            Number of members matching criteria
        """
        query = (
            select(func.count())
            .select_from(Membership)
            .join(User, User.id == Membership.user_id)
            .where(Membership.organization_id == org_id)
        )
        
        if role:
            query = query.where(Membership.role == role)
        
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    User.email.ilike(search_term),
                    User.full_name.ilike(search_term),
                )
            )
        
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    # =========================================================================
    # ROLE MANAGEMENT
    # =========================================================================
    
    async def update_role(
        self,
        user_id: UUID,
        org_id: UUID,
        new_role: str,
    ) -> Optional[Membership]:
        """
        Update a member's role.
        
        Args:
            user_id: User ID
            org_id: Organization ID
            new_role: New role to assign
            
        Returns:
            Updated membership if found, None otherwise
        """
        membership = await self.get_by_user_and_org(user_id, org_id)
        if not membership:
            return None
        
        membership.role = new_role
        await self.db.commit()
        await self.db.refresh(membership)
        return membership
    
    async def remove_member(
        self,
        user_id: UUID,
        org_id: UUID,
    ) -> bool:
        """
        Remove a member from an organization.
        
        Args:
            user_id: User ID
            org_id: Organization ID
            
        Returns:
            True if removed, False if not found
        """
        membership = await self.get_by_user_and_org(user_id, org_id)
        if not membership:
            return False
        
        await self.db.delete(membership)
        await self.db.commit()
        return True
    
    # =========================================================================
    # ROLE CHECKS
    # =========================================================================
    
    async def is_owner(self, user_id: UUID, org_id: UUID) -> bool:
        """Check if user is owner of organization."""
        role = await self.get_user_role(user_id, org_id)
        return role == "owner"
    
    async def is_admin(self, user_id: UUID, org_id: UUID) -> bool:
        """Check if user is admin or owner of organization."""
        role = await self.get_user_role(user_id, org_id)
        return role in ("owner", "admin")
    
    async def can_manage_members(self, user_id: UUID, org_id: UUID) -> bool:
        """Check if user can manage members (admin or owner)."""
        return await self.is_admin(user_id, org_id)
    
    async def get_owner_membership(self, org_id: UUID) -> Optional[Membership]:
        """
        Get the owner membership for an organization.
        
        Args:
            org_id: Organization ID
            
        Returns:
            Owner's membership if found
        """
        query = (
            select(Membership)
            .options(selectinload(Membership.user))
            .where(
                Membership.organization_id == org_id,
                Membership.role == "owner",
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
