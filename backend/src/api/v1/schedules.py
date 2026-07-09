"""
Schedule API Routes - HTTP endpoints for schedule management.

WHAT:
    FastAPI router for all schedule-related HTTP endpoints.
    Handles schedule CRUD, actions, and run history.

WHY:
    - Automation: Enable recurring agent tasks
    - Control: Enable/disable/pause schedules
    - Monitoring: View run history

ENDPOINTS:
    GET    /schedules           - List schedules
    POST   /schedules           - Create schedule
    GET    /schedules/{id}      - Get schedule details
    PUT    /schedules/{id}      - Update schedule
    DELETE /schedules/{id}      - Delete schedule
    POST   /schedules/{id}/enable  - Enable schedule
    POST   /schedules/{id}/disable - Disable schedule
    POST   /schedules/{id}/pause   - Pause schedule
    POST   /schedules/{id}/trigger - Manually trigger
    GET    /schedules/{id}/history - Get run history
"""

from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.core.dependencies import CurrentUser
from src.core.exceptions import NotFoundException
from src.models.schedule import ScheduleStatus, ScheduleRunStatus
from src.schemas.schedule import (
    ScheduleCreate,
    ScheduleUpdate,
    ScheduleResponse,
    ScheduleListResponse,
    ScheduleWithAgentResponse,
    ScheduleRunResponse,
    ScheduleRunListResponse,
    ScheduleTriggerResponse,
)
from src.schemas.agent import AgentBriefResponse
from src.schemas.base import MessageResponse
from src.services.schedule import ScheduleService

router = APIRouter(
    prefix="/schedules",
    tags=["Schedules"],
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Not authorized"},
        404: {"description": "Schedule not found"},
    },
)


# =============================================================================
# SCHEDULE CRUD
# =============================================================================

@router.get(
    "",
    response_model=ScheduleListResponse,
    summary="List schedules",
    description="Get all schedules for the organization.",
)
async def list_schedules(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID", description="Organization ID")],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    status: Annotated[Optional[ScheduleStatus], Query()] = None,
    agent_id: Annotated[Optional[UUID], Query()] = None,
    is_enabled: Annotated[Optional[bool], Query()] = None,
    search: Annotated[Optional[str], Query(max_length=100)] = None,
):
    """
    List all schedules for an organization.
    
    Supports filtering by status, agent, enabled state, and search.
    """
    schedule_service = ScheduleService(db)
    
    schedules, total = await schedule_service.list_schedules(
        x_org_id,
        current_user,
        page=page,
        page_size=page_size,
        status=status,
        agent_id=agent_id,
        is_enabled=is_enabled,
        search=search,
    )
    
    # Convert to response format
    items = [
        ScheduleWithAgentResponse(
            id=s.id,
            name=s.name,
            cron_expression=s.cron_expression,
            timezone=s.timezone,
            status=s.status,
            is_enabled=s.is_enabled,
            next_run_at=s.next_run_at,
            last_run_at=s.last_run_at,
            total_runs=s.total_runs,
            agent_id=s.agent_id,
            agent=AgentBriefResponse(
                id=s.agent.id,
                name=s.agent.name,
                slug=s.agent.slug,
                category=s.agent.category,
                agent_type=s.agent.agent_type,
                status=s.agent.status,
                model=s.agent.model,
                total_tasks=s.agent.total_tasks,
                successful_tasks=s.agent.successful_tasks,
            ) if s.agent else None,
            success_rate=s.success_rate,
        )
        for s in schedules
    ]
    
    total_pages = (total + page_size - 1) // page_size
    
    return ScheduleListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post(
    "",
    response_model=ScheduleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create schedule",
    description="Create a new recurring schedule for an agent.",
)
async def create_schedule(
    data: ScheduleCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Create a new schedule.
    
    Schedules use cron expressions to define when to trigger.
    Examples:
    - `0 9 * * 1-5` - Weekdays at 9 AM
    - `*/15 * * * *` - Every 15 minutes
    - `0 0 1 * *` - First day of month at midnight
    """
    schedule_service = ScheduleService(db)
    schedule = await schedule_service.create_schedule(x_org_id, data, current_user)
    return schedule


@router.get(
    "/{schedule_id}",
    response_model=ScheduleResponse,
    summary="Get schedule",
    description="Get schedule details by ID.",
)
async def get_schedule(
    schedule_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Get schedule details.
    
    Returns full schedule configuration and execution stats.
    """
    schedule_service = ScheduleService(db)
    schedule = await schedule_service.get_schedule(schedule_id, x_org_id, current_user)
    
    if not schedule:
        raise NotFoundException(resource="Schedule", resource_id=str(schedule_id))
    
    return schedule


@router.put(
    "/{schedule_id}",
    response_model=ScheduleResponse,
    summary="Update schedule",
    description="Update schedule configuration.",
)
async def update_schedule(
    schedule_id: UUID,
    data: ScheduleUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Update a schedule.
    
    Changing cron expression or timezone will recalculate next_run_at.
    """
    schedule_service = ScheduleService(db)
    schedule = await schedule_service.update_schedule(
        schedule_id, x_org_id, data, current_user
    )
    
    if not schedule:
        raise NotFoundException(resource="Schedule", resource_id=str(schedule_id))
    
    return schedule


@router.delete(
    "/{schedule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete schedule",
    description="Delete a schedule.",
)
async def delete_schedule(
    schedule_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Delete a schedule.
    
    This performs a soft delete - run history is retained.
    """
    schedule_service = ScheduleService(db)
    deleted = await schedule_service.delete_schedule(schedule_id, x_org_id, current_user)
    
    if not deleted:
        raise NotFoundException(resource="Schedule", resource_id=str(schedule_id))
    
    return None


# =============================================================================
# SCHEDULE ACTIONS
# =============================================================================

@router.post(
    "/{schedule_id}/enable",
    response_model=ScheduleResponse,
    summary="Enable schedule",
    description="Enable a paused or disabled schedule.",
)
async def enable_schedule(
    schedule_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Enable a schedule.
    
    Recalculates next_run_at and starts running.
    """
    schedule_service = ScheduleService(db)
    schedule = await schedule_service.enable_schedule(schedule_id, x_org_id, current_user)
    
    if not schedule:
        raise NotFoundException(resource="Schedule", resource_id=str(schedule_id))
    
    return schedule


@router.post(
    "/{schedule_id}/disable",
    response_model=ScheduleResponse,
    summary="Disable schedule",
    description="Disable a schedule (stops running).",
)
async def disable_schedule(
    schedule_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Disable a schedule.
    
    Schedule will not run until re-enabled.
    """
    schedule_service = ScheduleService(db)
    schedule = await schedule_service.disable_schedule(schedule_id, x_org_id, current_user)
    
    if not schedule:
        raise NotFoundException(resource="Schedule", resource_id=str(schedule_id))
    
    return schedule


@router.post(
    "/{schedule_id}/pause",
    response_model=ScheduleResponse,
    summary="Pause schedule",
    description="Temporarily pause a schedule.",
)
async def pause_schedule(
    schedule_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Pause a schedule.
    
    Temporary pause that can be resumed with enable.
    """
    schedule_service = ScheduleService(db)
    schedule = await schedule_service.pause_schedule(schedule_id, x_org_id, current_user)
    
    if not schedule:
        raise NotFoundException(resource="Schedule", resource_id=str(schedule_id))
    
    return schedule


@router.post(
    "/{schedule_id}/trigger",
    response_model=ScheduleTriggerResponse,
    summary="Manually trigger",
    description="Manually trigger a schedule (create task now).",
)
async def trigger_schedule(
    schedule_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Manually trigger a schedule.
    
    Creates a task immediately, regardless of the schedule timing.
    This counts toward run statistics.
    """
    schedule_service = ScheduleService(db)
    schedule, task_id = await schedule_service.trigger_schedule(
        schedule_id, x_org_id, current_user
    )
    
    return ScheduleTriggerResponse(
        schedule_id=schedule.id,
        task_id=task_id,
        message="Schedule triggered successfully",
    )


# =============================================================================
# RUN HISTORY
# =============================================================================

@router.get(
    "/{schedule_id}/history",
    response_model=ScheduleRunListResponse,
    summary="Get run history",
    description="Get execution history for a schedule.",
)
async def get_run_history(
    schedule_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    status: Annotated[Optional[ScheduleRunStatus], Query()] = None,
):
    """
    Get run history for a schedule.
    
    Returns chronological list of schedule executions.
    """
    schedule_service = ScheduleService(db)
    
    runs, total = await schedule_service.get_run_history(
        schedule_id, x_org_id, current_user,
        page=page,
        page_size=page_size,
        status=status,
    )
    
    items = [ScheduleRunResponse.model_validate(r) for r in runs]
    total_pages = (total + page_size - 1) // page_size
    
    return ScheduleRunListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
