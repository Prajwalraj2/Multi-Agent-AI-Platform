"""
Agent API Routes - HTTP endpoints for agent management.

WHAT:
    FastAPI router for all agent-related HTTP endpoints.
    Handles agent CRUD, lifecycle, and versioning.

WHY:
    - Core Feature: Agents are the AI workers of the platform
    - RESTful API: Standard CRUD operations
    - Lifecycle Control: Start, stop, enable, disable
    - Version History: Track configuration changes

ENDPOINTS:
    GET    /agents           - List organization's agents
    POST   /agents           - Create agent
    GET    /agents/{id}      - Get agent details
    PUT    /agents/{id}      - Update agent
    DELETE /agents/{id}      - Delete agent
    POST   /agents/{id}/clone - Clone agent
    POST   /agents/{id}/enable - Enable agent
    POST   /agents/{id}/disable - Disable agent
    GET    /agents/{id}/versions - Get version history
    POST   /agents/{id}/rollback - Rollback to version
    GET    /agents/templates - Get agent templates
"""

from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.core.dependencies import CurrentUser
from src.core.exceptions import NotFoundException
from src.models.agent import AgentCategory, AgentStatus, AgentType
from src.schemas.agent import (
    AgentCreate,
    AgentUpdate,
    AgentResponse,
    AgentListResponse,
    AgentWithStatsResponse,
    AgentCloneRequest,
    AgentVersionResponse,
)
from src.schemas.base import MessageResponse
from src.services.agent import AgentService

router = APIRouter(
    prefix="/agents",
    tags=["Agents"],
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Not authorized"},
        404: {"description": "Agent not found"},
    },
)


# =============================================================================
# AGENT CRUD
# =============================================================================

@router.get(
    "",
    response_model=AgentListResponse,
    summary="List agents",
    description="Get all agents for the organization.",
)
async def list_agents(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID", description="Organization ID")],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    category: Annotated[Optional[AgentCategory], Query()] = None,
    agent_type: Annotated[Optional[AgentType], Query()] = None,
    status: Annotated[Optional[AgentStatus], Query()] = None,
    search: Annotated[Optional[str], Query(max_length=100)] = None,
    is_template: Annotated[Optional[bool], Query()] = None,
):
    """
    List all agents for an organization.
    
    Supports filtering by category, type, status, and search.
    """
    agent_service = AgentService(db)
    
    agents, total = await agent_service.list_agents(
        x_org_id,
        current_user,
        page=page,
        page_size=page_size,
        category=category,
        agent_type=agent_type,
        status=status,
        search=search,
        is_template=is_template,
    )
    
    # Convert to response format with stats
    items = [
        AgentWithStatsResponse(
            id=a.id,
            name=a.name,
            slug=a.slug,
            category=a.category,
            agent_type=a.agent_type,
            status=a.status,
            model=a.model,
            total_tasks=a.total_tasks,
            successful_tasks=a.successful_tasks,
            success_rate=a.success_rate,
            last_run_at=a.last_run_at,
            is_available=a.is_available,
        )
        for a in agents
    ]
    
    total_pages = (total + page_size - 1) // page_size
    
    return AgentListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post(
    "",
    response_model=AgentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create agent",
    description="Create a new AI agent in the organization.",
)
async def create_agent(
    data: AgentCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Create a new agent.
    
    The agent will be created with IDLE status, ready to accept tasks.
    """
    agent_service = AgentService(db)
    agent = await agent_service.create_agent(x_org_id, data, current_user)
    return agent


@router.get(
    "/templates",
    response_model=list[AgentWithStatsResponse],
    summary="Get agent templates",
    description="Get available agent templates for cloning.",
)
async def get_templates(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[Optional[UUID], Header(alias="X-Org-ID")] = None,
):
    """
    Get available agent templates.
    
    Returns both system templates and organization templates.
    """
    agent_service = AgentService(db)
    templates = await agent_service.get_templates(x_org_id)
    
    return [
        AgentWithStatsResponse(
            id=t.id,
            name=t.name,
            slug=t.slug,
            category=t.category,
            agent_type=t.agent_type,
            status=t.status,
            model=t.model,
            total_tasks=t.total_tasks,
            successful_tasks=t.successful_tasks,
            success_rate=t.success_rate,
            last_run_at=t.last_run_at,
            is_available=t.is_available,
        )
        for t in templates
    ]


@router.get(
    "/{agent_id}",
    response_model=AgentResponse,
    summary="Get agent",
    description="Get agent details by ID.",
)
async def get_agent(
    agent_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Get agent details.
    
    Returns full agent configuration including tools and permissions.
    """
    agent_service = AgentService(db)
    agent = await agent_service.get_agent(agent_id, x_org_id, current_user)
    
    if not agent:
        raise NotFoundException(resource="Agent", resource_id=str(agent_id))
    
    return agent


@router.put(
    "/{agent_id}",
    response_model=AgentResponse,
    summary="Update agent",
    description="Update agent configuration.",
)
async def update_agent(
    agent_id: UUID,
    data: AgentUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Update agent configuration.
    
    Significant changes create a new version for rollback.
    """
    agent_service = AgentService(db)
    agent = await agent_service.update_agent(agent_id, x_org_id, data, current_user)
    
    if not agent:
        raise NotFoundException(resource="Agent", resource_id=str(agent_id))
    
    return agent


@router.delete(
    "/{agent_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete agent",
    description="Delete an agent (soft delete).",
)
async def delete_agent(
    agent_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Delete an agent.
    
    Cannot delete a running agent - stop it first.
    """
    agent_service = AgentService(db)
    deleted = await agent_service.delete_agent(agent_id, x_org_id, current_user)
    
    if not deleted:
        raise NotFoundException(resource="Agent", resource_id=str(agent_id))
    
    return None


# =============================================================================
# AGENT ACTIONS
# =============================================================================

@router.post(
    "/{agent_id}/clone",
    response_model=AgentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Clone agent",
    description="Create a copy of an existing agent.",
)
async def clone_agent(
    agent_id: UUID,
    data: AgentCloneRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Clone an existing agent.
    
    Creates a new agent with the same configuration.
    """
    agent_service = AgentService(db)
    clone = await agent_service.clone_agent(agent_id, x_org_id, data, current_user)
    return clone


@router.post(
    "/{agent_id}/enable",
    response_model=AgentResponse,
    summary="Enable agent",
    description="Enable a disabled agent.",
)
async def enable_agent(
    agent_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Enable a disabled agent.
    
    Sets agent status back to IDLE.
    """
    agent_service = AgentService(db)
    agent = await agent_service.enable_agent(agent_id, x_org_id, current_user)
    
    if not agent:
        raise NotFoundException(resource="Agent", resource_id=str(agent_id))
    
    return agent


@router.post(
    "/{agent_id}/disable",
    response_model=AgentResponse,
    summary="Disable agent",
    description="Disable an agent (prevent new tasks).",
)
async def disable_agent(
    agent_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Disable an agent.
    
    Prevents agent from accepting new tasks.
    Cannot disable a running agent.
    """
    agent_service = AgentService(db)
    agent = await agent_service.disable_agent(agent_id, x_org_id, current_user)
    
    if not agent:
        raise NotFoundException(resource="Agent", resource_id=str(agent_id))
    
    return agent


# =============================================================================
# VERSION MANAGEMENT
# =============================================================================

@router.get(
    "/{agent_id}/versions",
    response_model=list[AgentVersionResponse],
    summary="Get version history",
    description="Get agent configuration version history.",
)
async def get_versions(
    agent_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
):
    """
    Get agent version history.
    
    Returns configuration snapshots for rollback.
    """
    agent_service = AgentService(db)
    versions = await agent_service.get_versions(
        agent_id, x_org_id, current_user, page=page, page_size=page_size
    )
    return versions


@router.post(
    "/{agent_id}/rollback",
    response_model=AgentResponse,
    summary="Rollback to version",
    description="Rollback agent to a previous version.",
)
async def rollback_agent(
    agent_id: UUID,
    version_number: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Rollback agent to a previous version.
    
    Restores configuration from the specified version.
    """
    agent_service = AgentService(db)
    agent = await agent_service.rollback_to_version(
        agent_id, x_org_id, version_number, current_user
    )
    return agent
