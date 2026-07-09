"""
Task API Routes - HTTP endpoints for task management.

WHAT:
    FastAPI router for all task-related HTTP endpoints.
    Handles task CRUD, lifecycle, logs, and statistics.

WHY:
    - Work Tracking: Tasks are the unit of agent work
    - Lifecycle Control: Create, cancel, retry tasks
    - Monitoring: View execution logs and stats
    - Analytics: Track performance metrics

ENDPOINTS:
    GET    /tasks           - List organization's tasks
    POST   /tasks           - Create task
    GET    /tasks/{id}      - Get task details
    PUT    /tasks/{id}      - Update task
    POST   /tasks/{id}/cancel - Cancel task
    POST   /tasks/{id}/retry - Retry failed task
    GET    /tasks/{id}/logs - Get execution logs
    GET    /tasks/stats     - Get task statistics
"""

from datetime import datetime
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.core.dependencies import CurrentUser
from src.core.exceptions import NotFoundException
from src.models.task import TaskLogLevel, TaskPriority, TaskStatus, TaskType
from src.schemas.task import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskListResponse,
    TaskWithAgentResponse,
    TaskCancelRequest,
    TaskRetryRequest,
    TaskLogResponse,
    TaskLogsResponse,
    TaskStatsResponse,
)
from src.schemas.agent import AgentBriefResponse
from src.services.task import TaskService

router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"],
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Not authorized"},
        404: {"description": "Task not found"},
    },
)


# =============================================================================
# TASK CRUD
# =============================================================================

@router.get(
    "",
    response_model=TaskListResponse,
    summary="List tasks",
    description="Get all tasks for the organization.",
)
async def list_tasks(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID", description="Organization ID")],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    status: Annotated[Optional[TaskStatus], Query()] = None,
    priority: Annotated[Optional[TaskPriority], Query()] = None,
    task_type: Annotated[Optional[TaskType], Query()] = None,
    agent_id: Annotated[Optional[UUID], Query()] = None,
    search: Annotated[Optional[str], Query(max_length=100)] = None,
    from_date: Annotated[Optional[datetime], Query()] = None,
    to_date: Annotated[Optional[datetime], Query()] = None,
):
    """
    List all tasks for an organization.
    
    Supports filtering by status, priority, agent, date range, and search.
    """
    task_service = TaskService(db)
    
    tasks, total = await task_service.list_tasks(
        x_org_id,
        current_user,
        page=page,
        page_size=page_size,
        status=status,
        priority=priority,
        task_type=task_type,
        agent_id=agent_id,
        search=search,
        from_date=from_date,
        to_date=to_date,
    )
    
    # Convert to response format with agent info
    items = [
        TaskWithAgentResponse(
            id=t.id,
            title=t.title,
            status=t.status,
            priority=t.priority,
            task_type=t.task_type,
            agent_id=t.agent_id,
            created_at=t.created_at,
            started_at=t.started_at,
            completed_at=t.completed_at,
            agent=AgentBriefResponse(
                id=t.agent.id,
                name=t.agent.name,
                slug=t.agent.slug,
                category=t.agent.category,
                agent_type=t.agent.agent_type,
                status=t.agent.status,
                model=t.agent.model,
                total_tasks=t.agent.total_tasks,
                successful_tasks=t.agent.successful_tasks,
            ),
        )
        for t in tasks
    ]
    
    total_pages = (total + page_size - 1) // page_size
    
    return TaskListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create task",
    description="Create a new task for an agent.",
)
async def create_task(
    data: TaskCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Create a new task.
    
    The task will be queued for the specified agent.
    """
    task_service = TaskService(db)
    task = await task_service.create_task(x_org_id, data, current_user)
    return task


@router.get(
    "/stats",
    response_model=TaskStatsResponse,
    summary="Get task statistics",
    description="Get task statistics for the organization.",
)
async def get_stats(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
    agent_id: Annotated[Optional[UUID], Query()] = None,
):
    """
    Get task statistics.
    
    Returns counts by status, success rate, and cost metrics.
    """
    task_service = TaskService(db)
    stats = await task_service.get_stats(x_org_id, current_user, agent_id)
    return TaskStatsResponse(**stats)


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Get task",
    description="Get task details by ID.",
)
async def get_task(
    task_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Get task details.
    
    Returns full task information including input/output data.
    """
    task_service = TaskService(db)
    task = await task_service.get_task(task_id, x_org_id, current_user)
    
    if not task:
        raise NotFoundException(resource="Task", resource_id=str(task_id))
    
    # Calculate duration if completed
    duration = None
    if task.started_at and task.completed_at:
        duration = (task.completed_at - task.started_at).total_seconds()
    
    return TaskResponse(
        id=task.id,
        title=task.title,
        description=task.description,
        task_type=task.task_type,
        priority=task.priority,
        status=task.status,
        input_data=task.input_data,
        output_data=task.output_data,
        error_message=task.error_message,
        error_details=task.error_details,
        retries=task.retries,
        max_retries=task.max_retries,
        timeout_seconds=task.timeout_seconds,
        scheduled_at=task.scheduled_at,
        queued_at=task.queued_at,
        started_at=task.started_at,
        completed_at=task.completed_at,
        created_at=task.created_at,
        updated_at=task.updated_at,
        thread_id=task.thread_id,
        current_step=task.current_step,
        tokens_used=task.tokens_used,
        cost_usd=task.cost_usd,
        duration_seconds=duration,
        organization_id=task.organization_id,
        agent_id=task.agent_id,
        created_by_id=task.created_by_id,
        parent_task_id=task.parent_task_id,
    )


@router.put(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Update task",
    description="Update task details (limited to pending/queued tasks).",
)
async def update_task(
    task_id: UUID,
    data: TaskUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Update task details.
    
    Only pending or queued tasks can be updated.
    """
    task_service = TaskService(db)
    task = await task_service.update_task(task_id, x_org_id, data, current_user)
    
    if not task:
        raise NotFoundException(resource="Task", resource_id=str(task_id))
    
    return task


# =============================================================================
# TASK ACTIONS
# =============================================================================

@router.post(
    "/{task_id}/cancel",
    response_model=TaskResponse,
    summary="Cancel task",
    description="Cancel a pending or running task.",
)
async def cancel_task(
    task_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
    data: Optional[TaskCancelRequest] = None,
):
    """
    Cancel a task.
    
    Running tasks will be interrupted.
    """
    task_service = TaskService(db)
    reason = data.reason if data else None
    task = await task_service.cancel_task(task_id, x_org_id, current_user, reason)
    
    if not task:
        raise NotFoundException(resource="Task", resource_id=str(task_id))
    
    return task


@router.post(
    "/{task_id}/retry",
    response_model=TaskResponse,
    summary="Retry task",
    description="Retry a failed task.",
)
async def retry_task(
    task_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
    data: Optional[TaskRetryRequest] = None,
):
    """
    Retry a failed task.
    
    Optionally reset retry counter or update input data.
    """
    task_service = TaskService(db)
    
    reset_retries = data.reset_retries if data else False
    new_input = data.new_input if data else None
    
    task = await task_service.retry_task(
        task_id, x_org_id, current_user, reset_retries, new_input
    )
    
    if not task:
        raise NotFoundException(resource="Task", resource_id=str(task_id))
    
    return task


@router.post(
    "/{task_id}/execute",
    response_model=TaskResponse,
    summary="Execute task with agent",
    description="Start agent execution for a queued task.",
)
async def execute_task(
    task_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Execute a task with its assigned agent.
    
    The task must be in 'queued' status. This triggers
    the agent to start working on the task asynchronously.
    
    Returns the task with updated status (running).
    """
    task_service = TaskService(db)
    task = await task_service.execute_task(task_id, x_org_id, current_user)
    
    if not task:
        raise NotFoundException(resource="Task", resource_id=str(task_id))
    
    return task


# =============================================================================
# TASK LOGS
# =============================================================================

@router.get(
    "/{task_id}/logs",
    response_model=TaskLogsResponse,
    summary="Get task logs",
    description="Get execution logs for a task.",
)
async def get_task_logs(
    task_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=500)] = 100,
    level: Annotated[Optional[TaskLogLevel], Query()] = None,
):
    """
    Get execution logs for a task.
    
    Returns chronological log entries from task execution.
    """
    task_service = TaskService(db)
    
    logs, total = await task_service.get_logs(
        task_id, x_org_id, current_user,
        page=page,
        page_size=page_size,
        level=level,
    )
    
    return TaskLogsResponse(
        task_id=task_id,
        items=[TaskLogResponse.model_validate(log) for log in logs],
        total=total,
    )
