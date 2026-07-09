"""
Agent Service - Business logic for agent management.

WHAT:
    Service class containing all agent business logic.
    Handles agent CRUD, lifecycle management, and versioning.

WHY:
    - Core Feature: Agents are the main AI workers of the platform
    - Lifecycle Control: Manage agent start/stop/status
    - Version Control: Track configuration changes
    - Access Control: Enforce org boundaries

WHAT IT DOES:
    - create_agent(): Create new agent with configuration
    - update_agent(): Update config and create version
    - start_agent(): Start agent on a task
    - stop_agent(): Stop running agent
    - clone_agent(): Create copy of agent
    - get_templates(): Get available agent templates
"""

import structlog
from typing import Optional, Sequence, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import (
    BadRequestException,
    ConflictException,
    ForbiddenException,
    NotFoundException,
)
from src.models.agent import Agent, AgentCategory, AgentStatus, AgentType, AgentVersion
from src.models.user import User
from src.repositories.agent import AgentRepository, AgentVersionRepository
from src.repositories.organization import MembershipRepository
from src.schemas.agent import AgentCreate, AgentUpdate, AgentCloneRequest
from src.services.base import BaseService

logger = structlog.get_logger()


class AgentService(BaseService[Agent, AgentRepository]):
    """
    Service for agent management operations.
    
    Handles:
    - Agent CRUD with organization scoping
    - Configuration versioning
    - Status management
    - Cloning and templates
    """
    
    def __init__(self, db: AsyncSession):
        """
        Initialize agent service.
        
        Args:
            db: Async database session
        """
        super().__init__(AgentRepository(db))
        self.agent_repo = self.repository
        self.version_repo = AgentVersionRepository(db)
        self.membership_repo = MembershipRepository(db)
    
    # =========================================================================
    # AGENT CRUD
    # =========================================================================
    
    async def create_agent(
        self,
        org_id: UUID,
        data: AgentCreate,
        user: User,
    ) -> Agent:
        """
        Create a new agent.
        
        Flow:
        1. Validate user membership
        2. Generate/validate slug
        3. Check slug uniqueness
        4. Create agent
        5. Create initial version
        
        Args:
            org_id: Organization ID
            data: Agent creation data
            user: User creating the agent
            
        Returns:
            Created agent
            
        Raises:
            ForbiddenException: If user is not member
            ConflictException: If slug exists
        """
        # Validate membership
        if not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        # Get or generate slug
        slug = data.get_slug()
        
        # Check slug uniqueness
        if await self.agent_repo.slug_exists(org_id, slug):
            raise ConflictException(f"Agent with slug '{slug}' already exists")
        
        # Create agent
        agent = await self.agent_repo.create({
            "name": data.name,
            "slug": slug,
            "description": data.description,
            "category": data.category,
            "agent_type": data.agent_type,
            "instructions": data.instructions,
            "model": data.model,
            "temperature": data.temperature,
            "max_tokens": data.max_tokens,
            "tools": data.tools,
            "permissions": data.permissions,
            "is_template": data.is_template,
            "metadata_": data.metadata,
            "parent_id": data.parent_id,
            "organization_id": org_id,
            "created_by_id": user.id,
        })
        
        # Create initial version
        await self.version_repo.create_version(
            agent,
            change_summary="Initial creation",
            created_by_id=user.id,
        )
        
        logger.info(
            "agent_created",
            agent_id=str(agent.id),
            org_id=str(org_id),
            slug=slug,
            created_by=str(user.id),
        )
        
        return agent
    
    async def get_agent(
        self,
        agent_id: UUID,
        org_id: UUID,
        user: Optional[User] = None,
    ) -> Optional[Agent]:
        """
        Get agent by ID with org validation.
        
        Args:
            agent_id: Agent ID
            org_id: Organization ID
            user: Optional user for access check
            
        Returns:
            Agent if found and accessible
        """
        agent = await self.agent_repo.get(agent_id)
        
        if not agent or agent.deleted_at:
            return None
        
        # Verify org ownership
        if agent.organization_id != org_id:
            return None
        
        # Verify user membership
        if user and not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        return agent
    
    async def get_agent_by_slug(
        self,
        org_id: UUID,
        slug: str,
        user: Optional[User] = None,
    ) -> Optional[Agent]:
        """
        Get agent by slug.
        
        Args:
            org_id: Organization ID
            slug: Agent slug
            user: Optional user for access check
            
        Returns:
            Agent if found
        """
        if user and not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        return await self.agent_repo.get_by_slug(org_id, slug)
    
    async def update_agent(
        self,
        agent_id: UUID,
        org_id: UUID,
        data: AgentUpdate,
        user: User,
    ) -> Optional[Agent]:
        """
        Update agent configuration.
        
        Creates a new version for significant changes.
        
        Args:
            agent_id: Agent ID
            org_id: Organization ID
            data: Update data
            user: User making the update
            
        Returns:
            Updated agent
        """
        agent = await self.get_agent(agent_id, org_id, user)
        if not agent:
            return None
        
        # Build update dict
        update_data = {}
        changes = []
        
        if data.name is not None:
            update_data["name"] = data.name
            changes.append("name")
        if data.description is not None:
            update_data["description"] = data.description
            changes.append("description")
        if data.category is not None:
            update_data["category"] = data.category
            changes.append("category")
        if data.agent_type is not None:
            update_data["agent_type"] = data.agent_type
            changes.append("agent_type")
        if data.instructions is not None:
            update_data["instructions"] = data.instructions
            changes.append("instructions")
        if data.model is not None:
            update_data["model"] = data.model
            changes.append("model")
        if data.temperature is not None:
            update_data["temperature"] = data.temperature
            changes.append("temperature")
        if data.max_tokens is not None:
            update_data["max_tokens"] = data.max_tokens
            changes.append("max_tokens")
        if data.tools is not None:
            update_data["tools"] = data.tools
            changes.append("tools")
        if data.permissions is not None:
            update_data["permissions"] = data.permissions
            changes.append("permissions")
        if data.status is not None:
            update_data["status"] = data.status
            changes.append("status")
        if data.is_template is not None:
            update_data["is_template"] = data.is_template
        if data.metadata is not None:
            update_data["metadata_"] = data.metadata
        
        if not update_data:
            return agent
        
        # Increment version for config changes
        config_changes = {"instructions", "model", "temperature", "max_tokens", "tools", "permissions"}
        if config_changes & set(changes):
            update_data["version"] = agent.version + 1
        
        # Update agent
        updated_agent = await self.agent_repo.update(db_obj=agent, obj_in=update_data)
        
        # Create version for significant changes
        if config_changes & set(changes):
            await self.version_repo.create_version(
                updated_agent,
                change_summary=f"Updated: {', '.join(changes)}",
                created_by_id=user.id,
            )
        
        logger.info(
            "agent_updated",
            agent_id=str(agent_id),
            changes=changes,
            updated_by=str(user.id),
        )
        
        return updated_agent
    
    async def delete_agent(
        self,
        agent_id: UUID,
        org_id: UUID,
        user: User,
    ) -> bool:
        """
        Delete (soft-delete) an agent.
        
        Args:
            agent_id: Agent ID
            org_id: Organization ID
            user: User requesting deletion
            
        Returns:
            True if deleted
        """
        agent = await self.get_agent(agent_id, org_id, user)
        if not agent:
            return False
        
        # Check if agent is running
        if agent.status == AgentStatus.RUNNING:
            raise BadRequestException("Cannot delete a running agent. Stop it first.")
        
        result = await self.agent_repo.delete(agent_id)
        
        if result:
            logger.info(
                "agent_deleted",
                agent_id=str(agent_id),
                deleted_by=str(user.id),
            )
        
        return result
    
    # =========================================================================
    # LISTING
    # =========================================================================
    
    async def list_agents(
        self,
        org_id: UUID,
        user: User,
        *,
        page: int = 1,
        page_size: int = 20,
        category: Optional[AgentCategory] = None,
        agent_type: Optional[AgentType] = None,
        status: Optional[AgentStatus] = None,
        search: Optional[str] = None,
        is_template: Optional[bool] = None,
    ) -> Tuple[Sequence[Agent], int]:
        """
        List agents for an organization.
        
        Args:
            org_id: Organization ID
            user: User requesting
            page: Page number
            page_size: Items per page
            category: Filter by category
            agent_type: Filter by type
            status: Filter by status
            search: Search term
            is_template: Filter templates
            
        Returns:
            Tuple of (agents, total count)
        """
        # Verify membership
        if not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        skip = (page - 1) * page_size
        
        agents = await self.agent_repo.get_by_org(
            org_id,
            skip=skip,
            limit=page_size,
            category=category,
            agent_type=agent_type,
            status=status,
            search=search,
            is_template=is_template,
        )
        
        total = await self.agent_repo.count_by_org(
            org_id,
            category=category,
            agent_type=agent_type,
            status=status,
            search=search,
            is_template=is_template,
        )
        
        return agents, total
    
    # =========================================================================
    # STATUS MANAGEMENT
    # =========================================================================
    
    async def set_status(
        self,
        agent_id: UUID,
        org_id: UUID,
        status: AgentStatus,
        user: User,
    ) -> Optional[Agent]:
        """
        Update agent status.
        
        Args:
            agent_id: Agent ID
            org_id: Organization ID
            status: New status
            user: User making change
            
        Returns:
            Updated agent
        """
        agent = await self.get_agent(agent_id, org_id, user)
        if not agent:
            return None
        
        # Validate transitions
        if status == AgentStatus.RUNNING:
            if agent.status not in (AgentStatus.IDLE, AgentStatus.ERROR):
                raise BadRequestException(f"Cannot start agent in {agent.status} status")
        
        updated = await self.agent_repo.update_status(agent_id, status)
        
        logger.info(
            "agent_status_changed",
            agent_id=str(agent_id),
            old_status=agent.status.value,
            new_status=status.value,
            changed_by=str(user.id),
        )
        
        return updated
    
    async def enable_agent(
        self,
        agent_id: UUID,
        org_id: UUID,
        user: User,
    ) -> Optional[Agent]:
        """Enable a disabled agent."""
        agent = await self.get_agent(agent_id, org_id, user)
        if not agent:
            return None
        
        if agent.status != AgentStatus.DISABLED:
            raise BadRequestException("Agent is not disabled")
        
        return await self.agent_repo.update_status(agent_id, AgentStatus.IDLE)
    
    async def disable_agent(
        self,
        agent_id: UUID,
        org_id: UUID,
        user: User,
    ) -> Optional[Agent]:
        """Disable an agent."""
        agent = await self.get_agent(agent_id, org_id, user)
        if not agent:
            return None
        
        if agent.status == AgentStatus.RUNNING:
            raise BadRequestException("Cannot disable a running agent. Stop it first.")
        
        return await self.agent_repo.update_status(agent_id, AgentStatus.DISABLED)
    
    # =========================================================================
    # CLONING
    # =========================================================================
    
    async def clone_agent(
        self,
        agent_id: UUID,
        org_id: UUID,
        data: AgentCloneRequest,
        user: User,
    ) -> Agent:
        """
        Clone an agent.
        
        Args:
            agent_id: Source agent ID
            org_id: Organization ID
            data: Clone options
            user: User creating clone
            
        Returns:
            Cloned agent
        """
        source = await self.get_agent(agent_id, org_id, user)
        if not source:
            raise NotFoundException(resource="Agent", resource_id=str(agent_id))
        
        # Generate slug
        slug = data.slug or slugify(data.name, max_length=255)
        
        # Check slug uniqueness
        if await self.agent_repo.slug_exists(org_id, slug):
            raise ConflictException(f"Agent with slug '{slug}' already exists")
        
        # Create clone
        clone = await self.agent_repo.create({
            "name": data.name,
            "slug": slug,
            "description": source.description,
            "category": source.category,
            "agent_type": source.agent_type,
            "instructions": source.instructions,
            "model": source.model,
            "temperature": source.temperature,
            "max_tokens": source.max_tokens,
            "tools": source.tools,
            "permissions": source.permissions if data.include_permissions else {},
            "is_template": False,
            "metadata_": source.metadata_,
            "parent_id": source.parent_id,
            "organization_id": org_id,
            "created_by_id": user.id,
        })
        
        # Create initial version
        await self.version_repo.create_version(
            clone,
            change_summary=f"Cloned from {source.name}",
            created_by_id=user.id,
        )
        
        logger.info(
            "agent_cloned",
            source_id=str(agent_id),
            clone_id=str(clone.id),
            cloned_by=str(user.id),
        )
        
        return clone
    
    # =========================================================================
    # VERSIONS
    # =========================================================================
    
    async def get_versions(
        self,
        agent_id: UUID,
        org_id: UUID,
        user: User,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> Sequence[AgentVersion]:
        """
        Get version history for an agent.
        
        Args:
            agent_id: Agent ID
            org_id: Organization ID
            user: User requesting
            page: Page number
            page_size: Items per page
            
        Returns:
            List of versions
        """
        agent = await self.get_agent(agent_id, org_id, user)
        if not agent:
            raise NotFoundException(resource="Agent", resource_id=str(agent_id))
        
        skip = (page - 1) * page_size
        return await self.version_repo.get_versions(agent_id, skip=skip, limit=page_size)
    
    async def rollback_to_version(
        self,
        agent_id: UUID,
        org_id: UUID,
        version_number: int,
        user: User,
    ) -> Agent:
        """
        Rollback agent to a previous version.
        
        Args:
            agent_id: Agent ID
            org_id: Organization ID
            version_number: Version to rollback to
            user: User making change
            
        Returns:
            Updated agent
        """
        agent = await self.get_agent(agent_id, org_id, user)
        if not agent:
            raise NotFoundException(resource="Agent", resource_id=str(agent_id))
        
        if agent.status == AgentStatus.RUNNING:
            raise BadRequestException("Cannot rollback a running agent")
        
        version = await self.version_repo.get_version(agent_id, version_number)
        if not version:
            raise NotFoundException(resource="Version", resource_id=str(version_number))
        
        # Apply config from version
        config = version.config_snapshot
        update_data = {
            "name": config.get("name", agent.name),
            "description": config.get("description"),
            "category": AgentCategory(config.get("category", agent.category.value)),
            "agent_type": AgentType(config.get("agent_type", agent.agent_type.value)),
            "instructions": config.get("instructions", agent.instructions),
            "model": config.get("model", agent.model),
            "temperature": config.get("temperature", agent.temperature),
            "max_tokens": config.get("max_tokens", agent.max_tokens),
            "tools": config.get("tools", agent.tools),
            "permissions": config.get("permissions", agent.permissions),
            "version": agent.version + 1,
        }
        
        updated = await self.agent_repo.update(db_obj=agent, obj_in=update_data)
        
        # Create version record for rollback
        await self.version_repo.create_version(
            updated,
            change_summary=f"Rolled back to version {version_number}",
            created_by_id=user.id,
        )
        
        logger.info(
            "agent_rollback",
            agent_id=str(agent_id),
            to_version=version_number,
            by_user=str(user.id),
        )
        
        return updated
    
    # =========================================================================
    # TEMPLATES
    # =========================================================================
    
    async def get_templates(
        self,
        org_id: Optional[UUID] = None,
    ) -> Sequence[Agent]:
        """
        Get available agent templates.
        
        Args:
            org_id: Optional org for custom templates
            
        Returns:
            List of template agents
        """
        return await self.agent_repo.get_templates(org_id)


# Helper import for clone
from slugify import slugify
