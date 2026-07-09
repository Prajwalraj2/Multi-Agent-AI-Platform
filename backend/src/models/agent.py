"""
Agent Model - AI Agent configuration and state.

WHAT:
    SQLAlchemy ORM models for AI Agents. Agents are the core entities that
    perform automated tasks using LLM-powered workflows (LangGraph).

WHY:
    - Central AI Feature: Agents are the "employees" of the platform
    - Configuration Storage: Persist agent settings and behavior
    - State Management: Track agent status and execution state
    - Multi-tenancy: Agents belong to organizations
    - Audit Trail: Track who created/modified agents

WHAT IT DOES:
    - Agent: Core agent configuration (model, tools, instructions)
    - AgentVersion: Track configuration changes for rollback
    - AgentCategory/Type/Status: Enums for classification
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import BaseModel, SoftDeleteMixin

if TYPE_CHECKING:
    from src.models.organization import Organization
    from src.models.user import User
    from src.models.task import Task


class AgentCategory(str, Enum):
    """
    High-level categorization of agents by business function.
    
    Used for filtering and organizing agents in the UI.
    """
    SDLC = "sdlc"              # Software Development Lifecycle
    MARKETING = "marketing"    # Marketing and content
    BUSINESS = "business"      # Business operations
    SUPPORT = "support"        # Customer support
    LEGAL = "legal"            # Legal and compliance
    EXECUTIVE = "executive"    # Executive/strategic
    CUSTOM = "custom"          # User-defined


class AgentType(str, Enum):
    """
    Specific agent type determining its capabilities and tools.
    
    Each type has pre-configured tools and default prompts.
    """
    # SDLC Agents
    DEVELOPER = "developer"    # Code generation, PR reviews
    QA = "qa"                  # Testing, quality assurance
    DEVOPS = "devops"          # CI/CD, infrastructure
    SECURITY = "security"      # Security scanning, audits
    RELEASE = "release"        # Release management
    
    # Marketing Agents
    CONTENT = "content"        # Content creation
    SOCIAL = "social"          # Social media management
    ADS = "ads"                # Ad campaigns
    ENGAGEMENT = "engagement"  # Community engagement
    
    # Business Agents
    COMPETITOR = "competitor"  # Competitive analysis
    RESEARCH = "research"      # Market research
    
    # Executive Agents
    CEO = "ceo"                # Strategic oversight
    
    # Custom
    CUSTOM = "custom"          # User-defined type


class AgentStatus(str, Enum):
    """
    Runtime status of an agent.
    
    Determines whether agent can accept new tasks.
    """
    IDLE = "idle"              # Ready, not running
    RUNNING = "running"        # Currently executing a task
    PAUSED = "paused"          # Temporarily paused
    ERROR = "error"            # Last task failed
    DISABLED = "disabled"      # Manually disabled


class Agent(BaseModel, SoftDeleteMixin):
    """
    AI Agent configuration model.
    
    An agent represents an AI-powered worker that can:
    - Execute tasks using LLM (GPT-4, Claude, etc.)
    - Use tools (GitHub, Slack, email, etc.)
    - Follow instructions (system prompts)
    - Request human approval when needed
    
    Agents belong to organizations and are created by users.
    """

    __tablename__ = "agents"

    # =========================================================================
    # Identity
    # =========================================================================
    
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Display name of the agent",
    )
    
    slug: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="URL-friendly identifier (unique within org)",
    )
    
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Agent description for users",
    )

    # =========================================================================
    # Classification
    # =========================================================================
    
    category: Mapped[AgentCategory] = mapped_column(
        SQLEnum(AgentCategory),
        default=AgentCategory.CUSTOM,
        nullable=False,
        comment="High-level category (sdlc, marketing, etc.)",
    )
    
    agent_type: Mapped[AgentType] = mapped_column(
        SQLEnum(AgentType),
        default=AgentType.CUSTOM,
        nullable=False,
        comment="Specific agent type (developer, qa, etc.)",
    )

    # =========================================================================
    # LLM Configuration
    # =========================================================================
    
    instructions: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="You are a helpful AI assistant.",
        comment="System prompt / instructions for the agent",
    )
    
    model: Mapped[str] = mapped_column(
        String(100),
        default="gpt-4o",
        nullable=False,
        comment="LLM model identifier (gpt-4o, claude-3-opus, etc.)",
    )
    
    temperature: Mapped[float] = mapped_column(
        Float,
        default=0.7,
        nullable=False,
        comment="LLM temperature (0.0-2.0)",
    )
    
    max_tokens: Mapped[int] = mapped_column(
        Integer,
        default=4000,
        nullable=False,
        comment="Maximum tokens in LLM response",
    )

    # =========================================================================
    # Tools and Permissions
    # =========================================================================
    
    tools: Mapped[list] = mapped_column(
        JSONB,
        default=list,
        nullable=False,
        comment="List of enabled tool IDs ['github', 'slack', ...]",
    )
    
    permissions: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
        comment="Permission config: {require_approval: [...], limits: {...}}",
    )

    # =========================================================================
    # Status
    # =========================================================================
    
    status: Mapped[AgentStatus] = mapped_column(
        SQLEnum(AgentStatus),
        default=AgentStatus.IDLE,
        nullable=False,
        comment="Current runtime status",
    )
    
    is_system: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="True if this is a pre-built system agent",
    )
    
    is_template: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="True if this agent can be cloned as template",
    )

    # =========================================================================
    # Metadata
    # =========================================================================
    
    metadata_: Mapped[dict] = mapped_column(
        "metadata",
        JSONB,
        default=dict,
        nullable=False,
        comment="Additional metadata (icons, colors, etc.)",
    )
    
    version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
        comment="Configuration version number",
    )
    
    last_run_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When the agent last executed a task",
    )
    
    total_tasks: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Total number of tasks executed",
    )
    
    successful_tasks: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Number of successful tasks",
    )

    # =========================================================================
    # Foreign Keys
    # =========================================================================
    
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        comment="Organization this agent belongs to",
    )
    
    created_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        comment="User who created this agent",
    )
    
    parent_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agents.id", ondelete="SET NULL"),
        nullable=True,
        comment="Parent agent for hierarchical agents (CEO -> Developer)",
    )

    # =========================================================================
    # Relationships
    # =========================================================================
    
    organization: Mapped["Organization"] = relationship(
        "Organization",
        back_populates="agents",
        lazy="joined",
    )
    
    created_by: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[created_by_id],
        lazy="joined",
    )
    
    parent: Mapped[Optional["Agent"]] = relationship(
        "Agent",
        remote_side="Agent.id",
        foreign_keys=[parent_id],
        backref="children",
    )
    
    tasks: Mapped[list["Task"]] = relationship(
        "Task",
        back_populates="agent",
        lazy="selectin",
    )
    
    versions: Mapped[list["AgentVersion"]] = relationship(
        "AgentVersion",
        back_populates="agent",
        lazy="selectin",
        order_by="desc(AgentVersion.version_number)",
    )

    # =========================================================================
    # Indexes
    # =========================================================================
    
    __table_args__ = (
        Index("ix_agents_org_slug", "organization_id", "slug", unique=True),
        Index("ix_agents_org_status", "organization_id", "status"),
        Index("ix_agents_org_category", "organization_id", "category"),
    )

    def __repr__(self) -> str:
        return f"<Agent(id={self.id}, name={self.name}, status={self.status})>"
    
    @property
    def is_available(self) -> bool:
        """Check if agent can accept new tasks."""
        return self.status == AgentStatus.IDLE
    
    @property
    def success_rate(self) -> float:
        """Calculate task success rate."""
        if self.total_tasks == 0:
            return 0.0
        return (self.successful_tasks / self.total_tasks) * 100


class AgentVersion(BaseModel):
    """
    Agent version history for configuration tracking.
    
    Stores a snapshot of agent configuration whenever it changes,
    allowing rollback to previous versions.
    """

    __tablename__ = "agent_versions"

    # =========================================================================
    # Version Info
    # =========================================================================
    
    version_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Version number (incremented on each change)",
    )
    
    change_summary: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="Description of what changed",
    )

    # =========================================================================
    # Configuration Snapshot
    # =========================================================================
    
    config_snapshot: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        comment="Full configuration at this version",
    )

    # =========================================================================
    # Foreign Keys
    # =========================================================================
    
    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False,
    )
    
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # =========================================================================
    # Relationships
    # =========================================================================
    
    agent: Mapped["Agent"] = relationship(
        "Agent",
        back_populates="versions",
    )
    
    created_by: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[created_by_id],
    )

    # =========================================================================
    # Indexes
    # =========================================================================
    
    __table_args__ = (
        Index("ix_agent_versions_agent_version", "agent_id", "version_number", unique=True),
    )

    def __repr__(self) -> str:
        return f"<AgentVersion(agent_id={self.agent_id}, version={self.version_number})>"
