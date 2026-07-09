"""
Schedule Schemas - Request/Response DTOs for schedule operations.

WHAT:
    Pydantic models for schedule API operations.
    Handles validation, serialization, and documentation.

WHY:
    - Automation: Enable recurring agent tasks
    - Validation: Ensure valid cron expressions and timezones
    - Clean API: Separate schemas for different operations

WHAT IT DOES:
    - ScheduleCreate: Create new schedule with cron config
    - ScheduleUpdate: Update schedule settings
    - ScheduleResponse: Full schedule details
    - ScheduleRunResponse: Execution history
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.models.schedule import ScheduleStatus, ScheduleRunStatus
from src.schemas.base import BaseSchema, PaginatedResponse
from src.schemas.agent import AgentBriefResponse


# =============================================================================
# RESPONSE SCHEMAS
# =============================================================================

class ScheduleResponse(BaseSchema):
    """
    Full schedule details for API responses.
    
    Used by: GET /schedules/{id}, POST /schedules
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID = Field(description="Unique schedule identifier")
    name: str = Field(description="Schedule name")
    description: Optional[str] = None
    
    # Timing
    cron_expression: str = Field(description="Cron expression")
    timezone: str = Field(description="Timezone for cron")
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    
    # Status
    status: ScheduleStatus = Field(description="Current status")
    is_enabled: bool = Field(description="Enabled toggle")
    
    # Task config
    task_title_template: str
    task_description: Optional[str] = None
    task_input: dict[str, Any] = Field(default_factory=dict)
    task_priority: str = Field(default="medium")
    task_timeout_seconds: int = Field(default=300)
    
    # Execution tracking
    last_run_at: Optional[datetime] = None
    next_run_at: Optional[datetime] = None
    total_runs: int = Field(default=0)
    successful_runs: int = Field(default=0)
    failed_runs: int = Field(default=0)
    max_runs: Optional[int] = None
    
    # Relationships
    organization_id: UUID
    agent_id: UUID
    created_by_id: Optional[UUID] = None
    
    # Timestamps
    created_at: datetime
    updated_at: datetime


class ScheduleBriefResponse(BaseSchema):
    """
    Minimal schedule info for lists.
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    name: str
    cron_expression: str
    timezone: str
    status: ScheduleStatus
    is_enabled: bool
    next_run_at: Optional[datetime] = None
    last_run_at: Optional[datetime] = None
    total_runs: int = 0
    agent_id: UUID


class ScheduleWithAgentResponse(ScheduleBriefResponse):
    """Schedule with agent details."""
    
    agent: AgentBriefResponse
    success_rate: float = Field(default=0.0)


# =============================================================================
# CREATE/UPDATE SCHEMAS
# =============================================================================

class ScheduleCreate(BaseModel):
    """
    Schema for creating a new schedule.
    
    Used by: POST /schedules
    """
    
    name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Schedule name",
        examples=["Daily Report Generation"],
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
    )
    
    # Timing
    cron_expression: str = Field(
        ...,
        max_length=100,
        description="Cron expression (5 or 6 fields)",
        examples=["0 9 * * 1-5", "*/15 * * * *", "0 0 1 * *"],
    )
    timezone: str = Field(
        default="UTC",
        max_length=50,
        description="Timezone for cron",
        examples=["UTC", "America/New_York", "Asia/Kolkata"],
    )
    start_date: Optional[datetime] = Field(
        default=None,
        description="Schedule starts after this date",
    )
    end_date: Optional[datetime] = Field(
        default=None,
        description="Schedule expires after this date",
    )
    
    # Agent
    agent_id: UUID = Field(
        ...,
        description="Agent to trigger",
    )
    
    # Task config
    task_title_template: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Title for created tasks (supports {date}, {time}, {run_number})",
        examples=["Daily Report - {date}"],
    )
    task_description: Optional[str] = Field(
        default=None,
        max_length=5000,
    )
    task_input: dict[str, Any] = Field(
        default_factory=dict,
        description="Input data for tasks",
    )
    task_priority: str = Field(
        default="medium",
        pattern="^(low|medium|high|critical)$",
    )
    task_timeout_seconds: int = Field(
        default=300,
        ge=30,
        le=3600,
    )
    
    # Limits
    max_runs: Optional[int] = Field(
        default=None,
        ge=1,
        description="Max runs before auto-disable (null = unlimited)",
    )
    
    @field_validator("cron_expression")
    @classmethod
    def validate_cron(cls, v: str) -> str:
        """Validate cron expression format."""
        parts = v.strip().split()
        if len(parts) not in (5, 6):
            raise ValueError(
                "Cron expression must have 5 or 6 fields: "
                "minute hour day_of_month month day_of_week [year]"
            )
        return v.strip()
    
    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, v: str) -> str:
        """Validate timezone."""
        import pytz
        try:
            pytz.timezone(v)
        except pytz.UnknownTimeZoneError:
            raise ValueError(f"Unknown timezone: {v}")
        return v


class ScheduleUpdate(BaseModel):
    """
    Schema for updating a schedule.
    
    Used by: PUT /schedules/{id}
    """
    
    name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=255,
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
    )
    
    # Timing (can be updated)
    cron_expression: Optional[str] = Field(
        default=None,
        max_length=100,
    )
    timezone: Optional[str] = Field(
        default=None,
        max_length=50,
    )
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    
    # Task config
    task_title_template: Optional[str] = Field(
        default=None,
        max_length=500,
    )
    task_description: Optional[str] = None
    task_input: Optional[dict[str, Any]] = None
    task_priority: Optional[str] = Field(
        default=None,
        pattern="^(low|medium|high|critical)$",
    )
    task_timeout_seconds: Optional[int] = Field(
        default=None,
        ge=30,
        le=3600,
    )
    
    # Limits
    max_runs: Optional[int] = Field(
        default=None,
        ge=1,
    )
    
    @field_validator("cron_expression")
    @classmethod
    def validate_cron(cls, v: Optional[str]) -> Optional[str]:
        """Validate cron expression if provided."""
        if v is None:
            return None
        parts = v.strip().split()
        if len(parts) not in (5, 6):
            raise ValueError("Cron expression must have 5 or 6 fields")
        return v.strip()
    
    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, v: Optional[str]) -> Optional[str]:
        """Validate timezone if provided."""
        if v is None:
            return None
        import pytz
        try:
            pytz.timezone(v)
        except pytz.UnknownTimeZoneError:
            raise ValueError(f"Unknown timezone: {v}")
        return v


# =============================================================================
# RUN HISTORY SCHEMAS
# =============================================================================

class ScheduleRunResponse(BaseSchema):
    """
    Schedule run history entry.
    
    Used by: GET /schedules/{id}/history
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    status: ScheduleRunStatus
    scheduled_time: datetime
    executed_at: datetime
    error_message: Optional[str] = None
    error_details: Optional[dict[str, Any]] = None
    schedule_id: UUID
    task_id: Optional[UUID] = None
    created_at: datetime


class ScheduleRunListResponse(PaginatedResponse):
    """Paginated list of schedule runs."""
    
    items: list[ScheduleRunResponse]


# =============================================================================
# LIST SCHEMAS
# =============================================================================

class ScheduleListResponse(PaginatedResponse):
    """Paginated list of schedules."""
    
    items: list[ScheduleWithAgentResponse]


class ScheduleFilterParams(BaseModel):
    """Query parameters for filtering schedules."""
    
    status: Optional[ScheduleStatus] = None
    agent_id: Optional[UUID] = None
    is_enabled: Optional[bool] = None
    search: Optional[str] = Field(
        default=None,
        max_length=100,
    )


# =============================================================================
# ACTION SCHEMAS
# =============================================================================

class ScheduleTriggerResponse(BaseSchema):
    """Response after manually triggering a schedule."""
    
    schedule_id: UUID
    task_id: UUID
    message: str = "Schedule triggered successfully"
