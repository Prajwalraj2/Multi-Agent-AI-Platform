"""
Approval API Routes - HTTP endpoints for approval management.

WHAT:
    FastAPI router for all approval-related HTTP endpoints.
    Handles approval listing, approval, rejection, and statistics.

WHY:
    - Human-in-the-Loop: Enable human oversight of agent actions
    - Safety: Review before irreversible actions
    - Monitoring: Track approval metrics

ENDPOINTS:
    GET    /approvals           - List approvals
    GET    /approvals/pending   - Get pending count
    GET    /approvals/stats     - Get approval statistics
    GET    /approvals/{id}      - Get approval details
    POST   /approvals/{id}/approve - Approve request
    POST   /approvals/{id}/reject  - Reject request
"""

from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.core.dependencies import CurrentUser
from src.core.exceptions import NotFoundException
from src.models.approval import ApprovalStatus, ApprovalType, ApprovalUrgency
from src.schemas.approval import (
    ApprovalResponse,
    ApprovalDetailResponse,
    ApprovalListResponse,
    ApprovalWithContextResponse,
    ApproveRequest,
    RejectRequest,
    ApprovalResolutionResponse,
    ApprovalStatsResponse,
)
from src.schemas.agent import AgentBriefResponse
from src.schemas.task import TaskBriefResponse
from src.schemas.user import UserBriefResponse
from src.services.approval import ApprovalService

router = APIRouter(
    prefix="/approvals",
    tags=["Approvals"],
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Not authorized"},
        404: {"description": "Approval not found"},
    },
)


# =============================================================================
# APPROVAL LISTING
# =============================================================================

@router.get(
    "",
    response_model=ApprovalListResponse,
    summary="List approvals",
    description="Get all approvals for the organization.",
)
async def list_approvals(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID", description="Organization ID")],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    status: Annotated[Optional[ApprovalStatus], Query()] = None,
    approval_type: Annotated[Optional[ApprovalType], Query()] = None,
    urgency: Annotated[Optional[ApprovalUrgency], Query()] = None,
    agent_id: Annotated[Optional[UUID], Query()] = None,
    pending_only: Annotated[bool, Query()] = False,
):
    """
    List all approvals for an organization.
    
    Supports filtering by status, type, urgency, and agent.
    Results are ordered by urgency (critical first) then creation time.
    """
    approval_service = ApprovalService(db)
    
    approvals, total = await approval_service.list_approvals(
        x_org_id,
        current_user,
        page=page,
        page_size=page_size,
        status=status,
        approval_type=approval_type,
        urgency=urgency,
        agent_id=agent_id,
        pending_only=pending_only,
    )
    
    # Convert to response format with context
    items = [
        ApprovalWithContextResponse(
            id=a.id,
            title=a.title,
            approval_type=a.approval_type,
            urgency=a.urgency,
            status=a.status,
            expires_at=a.expires_at,
            created_at=a.created_at,
            task_id=a.task_id,
            agent_id=a.agent_id,
            agent_name=a.agent.name if a.agent else "Unknown",
            task_title=a.task.title if a.task else "Unknown",
        )
        for a in approvals
    ]
    
    total_pages = (total + page_size - 1) // page_size
    
    return ApprovalListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/pending",
    summary="Get pending count",
    description="Get count of pending approvals requiring attention.",
)
async def get_pending_count(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Get the count of pending approvals.
    
    Useful for dashboard badges and notifications.
    """
    approval_service = ApprovalService(db)
    count = await approval_service.get_pending_count(x_org_id)
    return {"pending_count": count}


@router.get(
    "/stats",
    response_model=ApprovalStatsResponse,
    summary="Get approval statistics",
    description="Get approval statistics for the organization.",
)
async def get_stats(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Get approval statistics.
    
    Returns counts by status, approval rate, average resolution time,
    and breakdowns by urgency and type.
    """
    approval_service = ApprovalService(db)
    stats = await approval_service.get_stats(x_org_id, current_user)
    return ApprovalStatsResponse(**stats)


@router.get(
    "/{approval_id}",
    response_model=ApprovalDetailResponse,
    summary="Get approval",
    description="Get approval details by ID.",
)
async def get_approval(
    approval_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Get approval details.
    
    Returns full approval information including action data,
    context, and related entities.
    """
    approval_service = ApprovalService(db)
    approval = await approval_service.get_approval(approval_id, x_org_id, current_user)
    
    if not approval:
        raise NotFoundException(resource="Approval", resource_id=str(approval_id))
    
    # Build response with related entities
    response = ApprovalDetailResponse(
        id=approval.id,
        title=approval.title,
        description=approval.description,
        approval_type=approval.approval_type,
        urgency=approval.urgency,
        status=approval.status,
        action_data=approval.action_data,
        context=approval.context,
        impact_summary=approval.impact_summary,
        expires_at=approval.expires_at,
        resolved_at=approval.resolved_at,
        created_at=approval.created_at,
        resolution_note=approval.resolution_note,
        rejection_reason=approval.rejection_reason,
        organization_id=approval.organization_id,
        task_id=approval.task_id,
        agent_id=approval.agent_id,
        requested_by_id=approval.requested_by_id,
        resolved_by_id=approval.resolved_by_id,
    )
    
    # Add related entities if loaded
    if approval.task:
        response.task = TaskBriefResponse(
            id=approval.task.id,
            title=approval.task.title,
            status=approval.task.status,
            priority=approval.task.priority,
            task_type=approval.task.task_type,
            agent_id=approval.task.agent_id,
            created_at=approval.task.created_at,
            started_at=approval.task.started_at,
            completed_at=approval.task.completed_at,
        )
    
    if approval.agent:
        response.agent = AgentBriefResponse(
            id=approval.agent.id,
            name=approval.agent.name,
            slug=approval.agent.slug,
            category=approval.agent.category,
            agent_type=approval.agent.agent_type,
            status=approval.agent.status,
            model=approval.agent.model,
            total_tasks=approval.agent.total_tasks,
            successful_tasks=approval.agent.successful_tasks,
        )
    
    if approval.requested_by:
        response.requested_by = UserBriefResponse(
            id=approval.requested_by.id,
            email=approval.requested_by.email,
            full_name=approval.requested_by.full_name,
            is_active=approval.requested_by.is_active,
        )
    
    if approval.resolved_by:
        response.resolved_by = UserBriefResponse(
            id=approval.resolved_by.id,
            email=approval.resolved_by.email,
            full_name=approval.resolved_by.full_name,
            is_active=approval.resolved_by.is_active,
        )
    
    return response


# =============================================================================
# APPROVAL ACTIONS
# =============================================================================

@router.post(
    "/{approval_id}/approve",
    response_model=ApprovalResolutionResponse,
    summary="Approve request",
    description="Approve an approval request and resume the task.",
)
async def approve_request(
    approval_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
    data: Optional[ApproveRequest] = None,
):
    """
    Approve an approval request.
    
    This will:
    1. Mark the approval as APPROVED
    2. Resume the waiting task (set status back to RUNNING)
    3. Allow the agent to continue execution
    """
    approval_service = ApprovalService(db)
    
    note = data.note if data else None
    approval = await approval_service.approve(approval_id, x_org_id, current_user, note)
    
    return ApprovalResolutionResponse(
        id=approval.id,
        status=approval.status,
        message="Approval granted. Task will resume execution.",
        task_id=approval.task_id,
        resolved_at=approval.resolved_at,
    )


@router.post(
    "/{approval_id}/reject",
    response_model=ApprovalResolutionResponse,
    summary="Reject request",
    description="Reject an approval request and fail the task.",
)
async def reject_request(
    approval_id: UUID,
    data: RejectRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Reject an approval request.
    
    This will:
    1. Mark the approval as REJECTED
    2. Fail the waiting task with the rejection reason
    3. Stop the agent execution
    """
    approval_service = ApprovalService(db)
    
    approval = await approval_service.reject(
        approval_id, x_org_id, current_user, data.reason, data.note
    )
    
    return ApprovalResolutionResponse(
        id=approval.id,
        status=approval.status,
        message=f"Approval rejected: {data.reason}",
        task_id=approval.task_id,
        resolved_at=approval.resolved_at,
    )
