"""
Approval Schemas - Request/Response DTOs for approval operations.

WHAT:
    Pydantic models for approval API operations.
    Handles validation, serialization, and documentation.

WHY:
    - Human-in-the-Loop: Enable human oversight of agent actions
    - Type Safety: Validate approval data
    - Clean API: Separate schemas for different operations
    - Audit: Track approvals and resolutions

WHAT IT DOES:
    - ApprovalResponse: Full approval details
    - ApprovalCreate: Create approval request (internal use)
    - ApproveRequest/RejectRequest: Resolution actions
    - ApprovalStats: Approval metrics
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from src.models.approval import ApprovalStatus, ApprovalType, ApprovalUrgency
from src.schemas.base import BaseSchema, PaginatedResponse
from src.schemas.agent import AgentBriefResponse
from src.schemas.task import TaskBriefResponse
from src.schemas.user import UserBriefResponse


# =============================================================================
# RESPONSE SCHEMAS
# =============================================================================

class ApprovalResponse(BaseSchema):
    """
    Full approval details for API responses.
    
    Used by: GET /approvals/{id}
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID = Field(description="Unique approval identifier")
    title: str = Field(description="Brief description")
    description: Optional[str] = None
    
    # Classification
    approval_type: ApprovalType = Field(description="Type of action")
    urgency: ApprovalUrgency = Field(description="Urgency level")
    status: ApprovalStatus = Field(description="Current status")
    
    # Action context
    action_data: dict[str, Any] = Field(description="Data about the action")
    context: dict[str, Any] = Field(description="Additional context")
    impact_summary: Optional[str] = Field(default=None, description="AI impact analysis")
    
    # Timing
    expires_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime
    
    # Resolution
    resolution_note: Optional[str] = None
    rejection_reason: Optional[str] = None
    
    # Relationships
    organization_id: UUID
    task_id: UUID
    agent_id: UUID
    requested_by_id: Optional[UUID] = None
    resolved_by_id: Optional[UUID] = None


class ApprovalBriefResponse(BaseSchema):
    """
    Minimal approval info for lists.
    
    Used in: Approval lists, dashboard
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    title: str
    approval_type: ApprovalType
    urgency: ApprovalUrgency
    status: ApprovalStatus
    expires_at: Optional[datetime] = None
    created_at: datetime
    task_id: UUID
    agent_id: UUID


class ApprovalDetailResponse(ApprovalResponse):
    """
    Approval with full related entity details.
    
    Used by: GET /approvals/{id} with expand
    """
    
    task: Optional[TaskBriefResponse] = None
    agent: Optional[AgentBriefResponse] = None
    requested_by: Optional[UserBriefResponse] = None
    resolved_by: Optional[UserBriefResponse] = None


class ApprovalWithContextResponse(ApprovalBriefResponse):
    """
    Approval with agent and task info for lists.
    """
    
    agent_name: str = Field(description="Agent name")
    task_title: str = Field(description="Task title")


# =============================================================================
# CREATE SCHEMAS (Internal use - created by agent service)
# =============================================================================

class ApprovalCreate(BaseModel):
    """
    Schema for creating an approval request.
    
    Typically created internally by the agent service when
    an agent needs human approval.
    """
    
    title: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Brief description of what needs approval",
    )
    description: Optional[str] = Field(
        default=None,
        max_length=5000,
        description="Detailed explanation",
    )
    
    approval_type: ApprovalType = Field(
        default=ApprovalType.CUSTOM,
        description="Type of action",
    )
    urgency: ApprovalUrgency = Field(
        default=ApprovalUrgency.MEDIUM,
        description="Urgency level",
    )
    
    action_data: dict[str, Any] = Field(
        default_factory=dict,
        description="Data about the action (email content, code diff, etc.)",
    )
    context: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional context",
    )
    impact_summary: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="AI-generated impact summary",
    )
    
    # Timing
    expires_in_minutes: Optional[int] = Field(
        default=60,
        ge=5,
        le=10080,  # Max 7 days
        description="Minutes until expiry (default 1 hour)",
    )
    
    # Relationships
    task_id: UUID = Field(description="Task waiting for approval")
    agent_id: UUID = Field(description="Agent requesting approval")
    requested_by_id: Optional[UUID] = Field(
        default=None,
        description="User who created the original task",
    )


# =============================================================================
# ACTION SCHEMAS
# =============================================================================

class ApproveRequest(BaseModel):
    """
    Request to approve an action.
    
    Used by: POST /approvals/{id}/approve
    """
    
    note: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Optional note explaining approval",
    )


class RejectRequest(BaseModel):
    """
    Request to reject an action.
    
    Used by: POST /approvals/{id}/reject
    """
    
    reason: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Reason for rejection",
    )
    note: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Additional notes",
    )


class ApprovalResolutionResponse(BaseSchema):
    """
    Response after resolving an approval.
    """
    
    id: UUID
    status: ApprovalStatus
    message: str
    task_id: UUID
    resolved_at: datetime


# =============================================================================
# LIST SCHEMAS
# =============================================================================

class ApprovalListResponse(PaginatedResponse):
    """Paginated list of approvals."""
    
    items: list[ApprovalWithContextResponse]


class ApprovalFilterParams(BaseModel):
    """Query parameters for filtering approvals."""
    
    status: Optional[ApprovalStatus] = None
    approval_type: Optional[ApprovalType] = None
    urgency: Optional[ApprovalUrgency] = None
    agent_id: Optional[UUID] = None
    task_id: Optional[UUID] = None
    pending_only: bool = Field(
        default=False,
        description="Only show pending approvals",
    )


# =============================================================================
# STATS SCHEMAS
# =============================================================================

class ApprovalStatsResponse(BaseSchema):
    """Approval statistics for an organization."""
    
    total: int = Field(description="Total approvals")
    pending: int = Field(default=0)
    approved: int = Field(default=0)
    rejected: int = Field(default=0)
    expired: int = Field(default=0)
    cancelled: int = Field(default=0)
    
    # Metrics
    approval_rate: float = Field(default=0.0, description="Approval percentage")
    avg_resolution_minutes: Optional[float] = Field(
        default=None,
        description="Average time to resolve",
    )
    
    # Urgency breakdown
    by_urgency: dict[str, int] = Field(
        default_factory=dict,
        description="Count by urgency level",
    )
    
    # Type breakdown
    by_type: dict[str, int] = Field(
        default_factory=dict,
        description="Count by approval type",
    )
