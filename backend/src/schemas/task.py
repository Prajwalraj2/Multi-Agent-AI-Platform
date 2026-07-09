"""
Task Schemas - Request/Response DTOs for task operations.

WHAT:
    Pydantic models for task API operations.
    Handles validation, serialization, and documentation.

WHY:
    - Track Work: Tasks are the unit of agent work
    - Audit Trail: Record what agents did and results
    - Control Flow: Manage task lifecycle (create, cancel, retry)
    - Analytics: Gather task metrics

WHAT IT DOES:
    - TaskCreate: Create new task for an agent
    - TaskResponse: Full task details with execution info
    - TaskLogResponse: Execution logs for debugging
    - TaskCancel/Retry: Control task lifecycle
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.models.task import TaskPriority, TaskStatus, TaskType, TaskLogLevel
from src.schemas.base import BaseSchema, PaginatedResponse
from src.schemas.agent import AgentBriefResponse


# =============================================================================
# RESPONSE SCHEMAS
# =============================================================================

class TaskResponse(BaseSchema):
    """
    Full task details for API responses.
    
    Used by: GET /tasks/{id}, POST /tasks
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID = Field(description="Unique task identifier")
    title: str = Field(description="Task title")
    description: Optional[str] = None
    
    # Classification
    task_type: TaskType = Field(description="How task was triggered")
    priority: TaskPriority = Field(description="Execution priority")
    status: TaskStatus = Field(description="Current status")
    
    # Input/Output
    input_data: dict[str, Any] = Field(default_factory=dict)
    output_data: Optional[dict[str, Any]] = None
    error_message: Optional[str] = None
    error_details: Optional[dict[str, Any]] = None
    
    # Execution tracking
    retries: int = Field(default=0)
    max_retries: int = Field(default=3)
    timeout_seconds: int = Field(default=300)
    
    # Timestamps
    scheduled_at: Optional[datetime] = None
    queued_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    
    # LangGraph state
    thread_id: Optional[str] = None
    current_step: Optional[str] = None
    
    # Metrics
    tokens_used: int = Field(default=0)
    cost_usd: float = Field(default=0.0, description="Cost in USD cents")
    duration_seconds: Optional[float] = None
    
    # Relationships
    organization_id: UUID
    agent_id: UUID
    created_by_id: Optional[UUID] = None
    parent_task_id: Optional[UUID] = None


class TaskBriefResponse(BaseSchema):
    """
    Minimal task info for lists.
    
    Used in: Task lists, agent task history
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    title: str
    status: TaskStatus
    priority: TaskPriority
    task_type: TaskType
    agent_id: UUID
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class TaskWithAgentResponse(TaskBriefResponse):
    """Task with embedded agent info."""
    
    agent: AgentBriefResponse


class TaskDetailResponse(TaskResponse):
    """Task with full agent details."""
    
    agent: AgentBriefResponse


# =============================================================================
# CREATE SCHEMAS
# =============================================================================

class TaskCreate(BaseModel):
    """
    Schema for creating a new task.
    
    Used by: POST /tasks, POST /agents/{id}/start
    """
    
    title: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Task title",
        examples=["Review pull request #123"],
    )
    description: Optional[str] = Field(
        default=None,
        max_length=5000,
        description="Detailed task description",
    )
    
    # Assignment
    agent_id: UUID = Field(
        ...,
        description="Agent to execute this task",
    )
    
    # Type and priority
    task_type: TaskType = Field(
        default=TaskType.MANUAL,
        description="Task trigger type",
    )
    priority: TaskPriority = Field(
        default=TaskPriority.MEDIUM,
        description="Execution priority",
    )
    
    # Input
    input_data: dict[str, Any] = Field(
        default_factory=dict,
        description="Task input data/parameters",
        examples=[{"pr_number": 123, "repo": "org/repo"}],
    )
    
    # Execution settings
    max_retries: int = Field(
        default=3,
        ge=0,
        le=10,
        description="Max retry attempts",
    )
    timeout_seconds: int = Field(
        default=300,
        ge=30,
        le=3600,
        description="Task timeout (30s - 1hr)",
    )
    
    # Scheduling
    scheduled_at: Optional[datetime] = Field(
        default=None,
        description="Schedule for future execution",
    )
    
    # Metadata
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata",
    )
    
    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        """Strip whitespace from title."""
        return v.strip()


class TaskCreateFromAgent(BaseModel):
    """
    Simplified task creation from agent start endpoint.
    
    Used by: POST /agents/{id}/start
    """
    
    title: str = Field(
        ...,
        min_length=1,
        max_length=500,
    )
    description: Optional[str] = Field(
        default=None,
        max_length=5000,
    )
    input_data: dict[str, Any] = Field(
        default_factory=dict,
    )
    priority: TaskPriority = Field(
        default=TaskPriority.MEDIUM,
    )


# =============================================================================
# UPDATE SCHEMAS
# =============================================================================

class TaskUpdate(BaseModel):
    """
    Schema for updating a task.
    
    Limited fields - most task data is immutable.
    
    Used by: PUT /tasks/{id}
    """
    
    title: Optional[str] = Field(
        default=None,
        max_length=500,
    )
    description: Optional[str] = Field(
        default=None,
        max_length=5000,
    )
    priority: Optional[TaskPriority] = None
    metadata: Optional[dict[str, Any]] = None


# =============================================================================
# ACTION SCHEMAS
# =============================================================================

class TaskCancelRequest(BaseModel):
    """
    Request to cancel a task.
    
    Used by: POST /tasks/{id}/cancel
    """
    
    reason: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Cancellation reason",
    )


class TaskRetryRequest(BaseModel):
    """
    Request to retry a failed task.
    
    Used by: POST /tasks/{id}/retry
    """
    
    reset_retries: bool = Field(
        default=False,
        description="Reset retry counter to 0",
    )
    new_input: Optional[dict[str, Any]] = Field(
        default=None,
        description="Optional updated input data",
    )


class TaskApprovalResponse(BaseModel):
    """
    Response after providing approval for a waiting task.
    
    Used by: POST /tasks/{id}/approve, /tasks/{id}/reject
    """
    
    task_id: UUID
    status: TaskStatus
    message: str


# =============================================================================
# LOG SCHEMAS
# =============================================================================

class TaskLogResponse(BaseSchema):
    """
    Task execution log entry.
    
    Used by: GET /tasks/{id}/logs
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    level: TaskLogLevel
    message: str
    step: Optional[str] = None
    data: Optional[dict[str, Any]] = None
    created_at: datetime


class TaskLogsResponse(BaseSchema):
    """Paginated task logs."""
    
    task_id: UUID
    items: list[TaskLogResponse]
    total: int


# =============================================================================
# LIST SCHEMAS
# =============================================================================

class TaskListResponse(PaginatedResponse):
    """Paginated list of tasks."""
    
    items: list[TaskWithAgentResponse]


class TaskFilterParams(BaseModel):
    """Query parameters for filtering tasks."""
    
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    task_type: Optional[TaskType] = None
    agent_id: Optional[UUID] = None
    created_by_id: Optional[UUID] = None
    search: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Search in title",
    )
    from_date: Optional[datetime] = None
    to_date: Optional[datetime] = None


# =============================================================================
# STATS SCHEMAS
# =============================================================================

class TaskStatsResponse(BaseSchema):
    """Task statistics for an organization or agent."""
    
    total: int = Field(description="Total tasks")
    pending: int = Field(default=0)
    running: int = Field(default=0)
    completed: int = Field(default=0)
    failed: int = Field(default=0)
    cancelled: int = Field(default=0)
    waiting_approval: int = Field(default=0)
    
    success_rate: float = Field(default=0.0, description="Success percentage")
    avg_duration_seconds: Optional[float] = None
    total_tokens: int = Field(default=0)
    total_cost_usd: float = Field(default=0.0)
