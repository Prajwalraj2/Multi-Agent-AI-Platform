"""
Agent Schemas - Request/Response DTOs for agent operations.

WHAT:
    Pydantic models for agent API operations.
    Handles validation, serialization, and documentation.

WHY:
    - Type Safety: Validate agent configurations
    - Clean API: Separate schemas for different operations
    - Documentation: Auto-generate OpenAPI docs
    - Security: Control what data is exposed

WHAT IT DOES:
    - AgentCreate: Create new agent with configuration
    - AgentUpdate: Update agent settings
    - AgentResponse: Full agent details for API
    - AgentBrief: Minimal agent info for lists
    - AgentStart/Stop: Control agent lifecycle
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator
from slugify import slugify

from src.models.agent import AgentCategory, AgentStatus, AgentType
from src.schemas.base import BaseSchema, PaginatedResponse


# =============================================================================
# RESPONSE SCHEMAS
# =============================================================================

class AgentResponse(BaseSchema):
    """
    Full agent details for API responses.
    
    Used by: GET /agents/{id}, POST /agents
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID = Field(description="Unique agent identifier")
    name: str = Field(description="Display name")
    slug: str = Field(description="URL-friendly identifier")
    description: Optional[str] = Field(default=None)
    
    # Classification
    category: AgentCategory = Field(description="High-level category")
    agent_type: AgentType = Field(description="Specific agent type")
    
    # Configuration
    instructions: str = Field(description="System prompt")
    model: str = Field(description="LLM model (gpt-4o, claude-3, etc.)")
    temperature: float = Field(description="LLM temperature")
    max_tokens: int = Field(description="Max response tokens")
    tools: list[str] = Field(description="Enabled tool IDs")
    permissions: dict[str, Any] = Field(description="Permission config")
    
    # Status
    status: AgentStatus = Field(description="Current status")
    is_system: bool = Field(description="Pre-built system agent")
    is_template: bool = Field(description="Can be cloned")
    
    # Metadata
    version: int = Field(description="Configuration version")
    last_run_at: Optional[datetime] = Field(default=None)
    total_tasks: int = Field(default=0)
    successful_tasks: int = Field(default=0)
    
    # Relationships
    organization_id: UUID = Field(description="Owner organization")
    created_by_id: Optional[UUID] = Field(default=None)
    parent_id: Optional[UUID] = Field(default=None)
    
    # Timestamps
    created_at: datetime
    updated_at: datetime


class AgentBriefResponse(BaseSchema):
    """
    Minimal agent info for lists and references.
    
    Used in: Agent lists, task references
    """
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    name: str
    slug: str
    category: AgentCategory
    agent_type: AgentType
    status: AgentStatus
    model: str
    total_tasks: int = 0
    successful_tasks: int = 0


class AgentWithStatsResponse(AgentBriefResponse):
    """Agent with additional statistics."""
    
    success_rate: float = Field(default=0.0, description="Task success %")
    last_run_at: Optional[datetime] = None
    is_available: bool = Field(description="Can accept new tasks")


# =============================================================================
# CREATE/UPDATE SCHEMAS
# =============================================================================

class AgentCreate(BaseModel):
    """
    Schema for creating a new agent.
    
    Used by: POST /agents
    """
    
    name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Agent display name",
        examples=["Developer Agent"],
    )
    slug: Optional[str] = Field(
        default=None,
        max_length=255,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
        description="URL slug (auto-generated if not provided)",
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="Agent description",
    )
    
    # Classification
    category: AgentCategory = Field(
        default=AgentCategory.CUSTOM,
        description="Agent category",
    )
    agent_type: AgentType = Field(
        default=AgentType.CUSTOM,
        description="Agent type",
    )
    
    # LLM Configuration
    instructions: str = Field(
        default="You are a helpful AI assistant.",
        min_length=1,
        max_length=50000,
        description="System prompt for the agent",
    )
    model: str = Field(
        default="gpt-4o",
        max_length=100,
        description="LLM model identifier",
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="LLM temperature (0.0-2.0)",
    )
    max_tokens: int = Field(
        default=4000,
        ge=100,
        le=128000,
        description="Maximum response tokens",
    )
    
    # Tools and Permissions
    tools: list[str] = Field(
        default_factory=list,
        description="List of enabled tool IDs",
        examples=[["github", "slack", "email"]],
    )
    permissions: dict[str, Any] = Field(
        default_factory=dict,
        description="Permission configuration",
    )
    
    # Optional
    is_template: bool = Field(
        default=False,
        description="Make this agent a clonable template",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata",
    )
    parent_id: Optional[UUID] = Field(
        default=None,
        description="Parent agent for hierarchical setup",
    )
    
    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Strip whitespace from name."""
        return v.strip()
    
    @field_validator("instructions")
    @classmethod
    def validate_instructions(cls, v: str) -> str:
        """Ensure instructions are not empty."""
        v = v.strip()
        if not v:
            return "You are a helpful AI assistant."
        return v
    
    def get_slug(self) -> str:
        """Generate slug from name if not provided."""
        if self.slug:
            return self.slug.lower()
        return slugify(self.name, max_length=255)


class AgentUpdate(BaseModel):
    """
    Schema for updating an agent.
    
    All fields optional - only provided fields are updated.
    
    Used by: PUT /agents/{id}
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
    
    # Classification (can be changed)
    category: Optional[AgentCategory] = None
    agent_type: Optional[AgentType] = None
    
    # LLM Configuration
    instructions: Optional[str] = Field(
        default=None,
        max_length=50000,
    )
    model: Optional[str] = Field(
        default=None,
        max_length=100,
    )
    temperature: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=2.0,
    )
    max_tokens: Optional[int] = Field(
        default=None,
        ge=100,
        le=128000,
    )
    
    # Tools and Permissions
    tools: Optional[list[str]] = None
    permissions: Optional[dict[str, Any]] = None
    
    # Status (for enable/disable)
    status: Optional[AgentStatus] = None
    
    # Template
    is_template: Optional[bool] = None
    metadata: Optional[dict[str, Any]] = None


# =============================================================================
# ACTION SCHEMAS
# =============================================================================

class AgentStartRequest(BaseModel):
    """
    Request to start an agent on a task.
    
    Used by: POST /agents/{id}/start
    """
    
    task_title: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Task title",
    )
    task_description: Optional[str] = Field(
        default=None,
        max_length=5000,
    )
    input_data: dict[str, Any] = Field(
        default_factory=dict,
        description="Task input data",
    )
    priority: str = Field(
        default="medium",
        pattern="^(low|medium|high|critical)$",
    )


class AgentStatusResponse(BaseSchema):
    """
    Current status of an agent.
    
    Used by: GET /agents/{id}/status
    """
    
    id: UUID
    name: str
    status: AgentStatus
    is_available: bool
    current_task_id: Optional[UUID] = None
    current_task_title: Optional[str] = None
    last_run_at: Optional[datetime] = None
    total_tasks: int = 0
    tasks_today: int = 0


class AgentCloneRequest(BaseModel):
    """
    Request to clone an agent.
    
    Used by: POST /agents/{id}/clone
    """
    
    name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Name for the cloned agent",
    )
    slug: Optional[str] = Field(
        default=None,
        max_length=255,
    )
    include_permissions: bool = Field(
        default=True,
        description="Copy permission settings",
    )


# =============================================================================
# VERSION SCHEMAS
# =============================================================================

class AgentVersionResponse(BaseSchema):
    """Agent version history entry."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    version_number: int
    change_summary: Optional[str]
    config_snapshot: dict[str, Any]
    created_by_id: Optional[UUID]
    created_at: datetime


# =============================================================================
# LIST SCHEMAS
# =============================================================================

class AgentListResponse(PaginatedResponse):
    """Paginated list of agents."""
    
    items: list[AgentWithStatsResponse]


class AgentFilterParams(BaseModel):
    """Query parameters for filtering agents."""
    
    category: Optional[AgentCategory] = None
    agent_type: Optional[AgentType] = None
    status: Optional[AgentStatus] = None
    search: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Search in name/description",
    )
    is_template: Optional[bool] = None


# =============================================================================
# TEMPLATE SCHEMAS
# =============================================================================

class AgentTemplateResponse(BaseSchema):
    """Pre-built agent template."""
    
    id: str = Field(description="Template ID (e.g., 'developer-agent')")
    name: str
    description: str
    category: AgentCategory
    agent_type: AgentType
    default_model: str
    default_tools: list[str]
    preview_instructions: str = Field(description="First 500 chars of instructions")
