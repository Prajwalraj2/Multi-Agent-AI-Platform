"""
Agent Repository - Database operations for Agent model.

WHAT:
    Repository class for agent database operations.
    Handles all direct database interactions for agents.

WHY:
    - Encapsulation: All agent queries in one place
    - Organization Scope: All queries respect org boundaries
    - Performance: Optimized queries for common operations
    - Reusability: Same queries used by multiple services

WHAT IT DOES:
    - CRUD operations (inherited from BaseRepository)
    - Slug-based lookup within organization
    - Filter by category, type, status
    - Version management
"""

from datetime import datetime, timezone
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models.agent import Agent, AgentCategory, AgentStatus, AgentType, AgentVersion
from src.repositories.base import BaseRepository


class AgentRepository(BaseRepository[Agent]):
    """
    Repository for Agent model database operations.
    
    Provides:
    - Standard CRUD operations (inherited)
    - Organization-scoped queries
    - Slug lookup
    - Filtering and search
    - Version management
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize Agent repository."""
        super().__init__(Agent, db)
    
    # =========================================================================
    # LOOKUP QUERIES
    # =========================================================================
    
    async def get_by_slug(
        self,
        org_id: UUID,
        slug: str,
    ) -> Optional[Agent]:
        """
        Get agent by slug within an organization.
        
        Args:
            org_id: Organization ID
            slug: Agent slug
            
        Returns:
            Agent if found
        """
        query = select(Agent).where(
            Agent.organization_id == org_id,
            Agent.slug == slug.lower(),
            Agent.deleted_at.is_(None),
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def slug_exists(
        self,
        org_id: UUID,
        slug: str,
        exclude_id: Optional[UUID] = None,
    ) -> bool:
        """
        Check if slug exists within organization.
        
        Args:
            org_id: Organization ID
            slug: Slug to check
            exclude_id: Agent ID to exclude (for updates)
            
        Returns:
            True if slug exists
        """
        query = select(func.count()).select_from(Agent).where(
            Agent.organization_id == org_id,
            Agent.slug == slug.lower(),
            Agent.deleted_at.is_(None),
        )
        
        if exclude_id:
            query = query.where(Agent.id != exclude_id)
        
        result = await self.db.execute(query)
        return (result.scalar() or 0) > 0
    
    # =========================================================================
    # ORGANIZATION QUERIES
    # =========================================================================
    
    async def get_by_org(
        self,
        org_id: UUID,
        *,
        skip: int = 0,
        limit: int = 100,
        category: Optional[AgentCategory] = None,
        agent_type: Optional[AgentType] = None,
        status: Optional[AgentStatus] = None,
        search: Optional[str] = None,
        is_template: Optional[bool] = None,
    ) -> Sequence[Agent]:
        """
        Get agents for an organization with filtering.
        
        Args:
            org_id: Organization ID
            skip: Pagination offset
            limit: Max results
            category: Filter by category
            agent_type: Filter by type
            status: Filter by status
            search: Search in name/description
            is_template: Filter by template status
            
        Returns:
            List of agents
        """
        query = select(Agent).where(
            Agent.organization_id == org_id,
            Agent.deleted_at.is_(None),
        )
        
        if category:
            query = query.where(Agent.category == category)
        
        if agent_type:
            query = query.where(Agent.agent_type == agent_type)
        
        if status:
            query = query.where(Agent.status == status)
        
        if is_template is not None:
            query = query.where(Agent.is_template == is_template)
        
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    Agent.name.ilike(search_term),
                    Agent.description.ilike(search_term),
                )
            )
        
        query = query.order_by(Agent.created_at.desc()).offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def count_by_org(
        self,
        org_id: UUID,
        *,
        category: Optional[AgentCategory] = None,
        agent_type: Optional[AgentType] = None,
        status: Optional[AgentStatus] = None,
        search: Optional[str] = None,
        is_template: Optional[bool] = None,
    ) -> int:
        """
        Count agents for an organization with filtering.
        
        Args match get_by_org.
        """
        query = select(func.count()).select_from(Agent).where(
            Agent.organization_id == org_id,
            Agent.deleted_at.is_(None),
        )
        
        if category:
            query = query.where(Agent.category == category)
        
        if agent_type:
            query = query.where(Agent.agent_type == agent_type)
        
        if status:
            query = query.where(Agent.status == status)
        
        if is_template is not None:
            query = query.where(Agent.is_template == is_template)
        
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    Agent.name.ilike(search_term),
                    Agent.description.ilike(search_term),
                )
            )
        
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    # =========================================================================
    # STATUS MANAGEMENT
    # =========================================================================
    
    async def update_status(
        self,
        agent_id: UUID,
        status: AgentStatus,
    ) -> Optional[Agent]:
        """
        Update agent status.
        
        Args:
            agent_id: Agent ID
            status: New status
            
        Returns:
            Updated agent
        """
        agent = await self.get(agent_id)
        if not agent:
            return None
        
        agent.status = status
        await self.db.commit()
        await self.db.refresh(agent)
        return agent
    
    async def set_running(
        self,
        agent_id: UUID,
    ) -> Optional[Agent]:
        """Mark agent as running."""
        return await self.update_status(agent_id, AgentStatus.RUNNING)
    
    async def set_idle(
        self,
        agent_id: UUID,
    ) -> Optional[Agent]:
        """Mark agent as idle."""
        return await self.update_status(agent_id, AgentStatus.IDLE)
    
    async def set_error(
        self,
        agent_id: UUID,
    ) -> Optional[Agent]:
        """Mark agent as errored."""
        return await self.update_status(agent_id, AgentStatus.ERROR)
    
    # =========================================================================
    # STATISTICS
    # =========================================================================
    
    async def increment_task_count(
        self,
        agent_id: UUID,
        *,
        success: bool = True,
    ) -> None:
        """
        Increment agent's task counters.
        
        Args:
            agent_id: Agent ID
            success: Whether task was successful
        """
        stmt = (
            update(Agent)
            .where(Agent.id == agent_id)
            .values(
                total_tasks=Agent.total_tasks + 1,
                successful_tasks=Agent.successful_tasks + (1 if success else 0),
                last_run_at=datetime.now(timezone.utc),
            )
        )
        await self.db.execute(stmt)
        await self.db.commit()
    
    async def get_available_agents(
        self,
        org_id: UUID,
    ) -> Sequence[Agent]:
        """
        Get agents that can accept new tasks.
        
        Args:
            org_id: Organization ID
            
        Returns:
            List of available agents
        """
        query = select(Agent).where(
            Agent.organization_id == org_id,
            Agent.status == AgentStatus.IDLE,
            Agent.deleted_at.is_(None),
        )
        result = await self.db.execute(query)
        return result.scalars().all()
    
    # =========================================================================
    # TEMPLATES
    # =========================================================================
    
    async def get_templates(
        self,
        org_id: Optional[UUID] = None,
    ) -> Sequence[Agent]:
        """
        Get agent templates.
        
        Args:
            org_id: Optional org filter (null = system templates)
            
        Returns:
            List of template agents
        """
        query = select(Agent).where(
            Agent.is_template == True,
            Agent.deleted_at.is_(None),
        )
        
        if org_id:
            # Org templates + system templates
            query = query.where(
                or_(
                    Agent.organization_id == org_id,
                    Agent.is_system == True,
                )
            )
        else:
            # System templates only
            query = query.where(Agent.is_system == True)
        
        result = await self.db.execute(query)
        return result.scalars().all()


class AgentVersionRepository(BaseRepository[AgentVersion]):
    """
    Repository for AgentVersion model.
    
    Handles version history for agents.
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize AgentVersion repository."""
        super().__init__(AgentVersion, db)
    
    async def get_versions(
        self,
        agent_id: UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> Sequence[AgentVersion]:
        """
        Get version history for an agent.
        
        Args:
            agent_id: Agent ID
            skip: Pagination offset
            limit: Max results
            
        Returns:
            List of versions (newest first)
        """
        query = (
            select(AgentVersion)
            .where(AgentVersion.agent_id == agent_id)
            .order_by(AgentVersion.version_number.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_version(
        self,
        agent_id: UUID,
        version_number: int,
    ) -> Optional[AgentVersion]:
        """
        Get a specific version.
        
        Args:
            agent_id: Agent ID
            version_number: Version number
            
        Returns:
            AgentVersion if found
        """
        query = select(AgentVersion).where(
            AgentVersion.agent_id == agent_id,
            AgentVersion.version_number == version_number,
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_latest_version(
        self,
        agent_id: UUID,
    ) -> Optional[AgentVersion]:
        """
        Get the latest version for an agent.
        
        Args:
            agent_id: Agent ID
            
        Returns:
            Latest version if exists
        """
        query = (
            select(AgentVersion)
            .where(AgentVersion.agent_id == agent_id)
            .order_by(AgentVersion.version_number.desc())
            .limit(1)
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def create_version(
        self,
        agent: Agent,
        change_summary: Optional[str] = None,
        created_by_id: Optional[UUID] = None,
    ) -> AgentVersion:
        """
        Create a new version snapshot.
        
        Args:
            agent: Agent to snapshot
            change_summary: Description of changes
            created_by_id: User who made the change
            
        Returns:
            Created version
        """
        # Get next version number
        latest = await self.get_latest_version(agent.id)
        next_version = (latest.version_number + 1) if latest else 1
        
        # Create config snapshot
        config_snapshot = {
            "name": agent.name,
            "description": agent.description,
            "category": agent.category.value,
            "agent_type": agent.agent_type.value,
            "instructions": agent.instructions,
            "model": agent.model,
            "temperature": agent.temperature,
            "max_tokens": agent.max_tokens,
            "tools": agent.tools,
            "permissions": agent.permissions,
        }
        
        version = AgentVersion(
            agent_id=agent.id,
            version_number=next_version,
            change_summary=change_summary,
            config_snapshot=config_snapshot,
            created_by_id=created_by_id,
        )
        
        self.db.add(version)
        await self.db.commit()
        await self.db.refresh(version)
        
        return version
