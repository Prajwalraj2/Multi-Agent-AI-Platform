"""
Analytics Schemas - Response DTOs for dashboard metrics.

WHAT:
    Pydantic models for analytics API responses.
    Provides structured data for dashboard visualizations.

WHY:
    - Dashboard: Power data-driven dashboards
    - Insights: Understand agent performance
    - Monitoring: Track system health

WHAT IT DOES:
    - DashboardMetrics: Overview stats for dashboard
    - AgentAnalytics: Agent-specific performance
    - TaskAnalytics: Task execution stats
    - UsageAnalytics: Token/cost tracking
"""

from datetime import datetime, date
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from src.schemas.base import BaseSchema


# =============================================================================
# TIME SERIES
# =============================================================================

class TimeSeriesPoint(BaseModel):
    """Single point in a time series."""
    
    timestamp: datetime
    value: float


class TimeSeries(BaseModel):
    """Time series data for charts."""
    
    label: str
    data: list[TimeSeriesPoint]
    total: float = 0


# =============================================================================
# DASHBOARD OVERVIEW
# =============================================================================

class DashboardOverview(BaseSchema):
    """
    Main dashboard overview metrics.
    
    Provides high-level stats for the organization dashboard.
    """
    
    # Task Stats
    total_tasks: int = Field(description="Total tasks ever")
    tasks_today: int = Field(description="Tasks created today")
    tasks_completed_today: int = Field(description="Tasks completed today")
    tasks_pending: int = Field(description="Currently pending tasks")
    tasks_running: int = Field(description="Currently running tasks")
    tasks_failed_today: int = Field(description="Tasks failed today")
    
    # Agent Stats
    total_agents: int = Field(description="Total agents")
    active_agents: int = Field(description="Agents with status=active")
    busy_agents: int = Field(description="Agents currently running tasks")
    
    # Approval Stats
    pending_approvals: int = Field(description="Approvals awaiting response")
    urgent_approvals: int = Field(description="Urgent approvals pending")
    
    # Schedule Stats
    active_schedules: int = Field(description="Active schedules")
    schedules_run_today: int = Field(description="Schedule runs today")
    
    # User Stats
    total_members: int = Field(description="Organization members")
    
    # Success Metrics
    task_success_rate: float = Field(description="Task success rate %")
    average_task_duration: float = Field(description="Avg task duration in seconds")


class DashboardOverviewWithTrends(DashboardOverview):
    """Dashboard overview with trend comparisons."""
    
    # Trends (vs previous period)
    tasks_trend: float = Field(default=0, description="% change in tasks")
    success_rate_trend: float = Field(default=0, description="% change in success rate")
    duration_trend: float = Field(default=0, description="% change in duration")


# =============================================================================
# TASK ANALYTICS
# =============================================================================

class TaskStatusBreakdown(BaseSchema):
    """Task counts by status."""
    
    pending: int = 0
    queued: int = 0
    running: int = 0
    waiting_approval: int = 0
    completed: int = 0
    failed: int = 0
    cancelled: int = 0


class TaskAnalytics(BaseSchema):
    """
    Detailed task analytics.
    
    Provides task execution insights.
    """
    
    # Counts
    total: int
    status_breakdown: TaskStatusBreakdown
    
    # Time-based
    tasks_by_day: list[TimeSeries] = Field(default_factory=list)
    tasks_by_hour: list[TimeSeriesPoint] = Field(default_factory=list)
    
    # Performance
    success_rate: float
    average_duration_seconds: float
    median_duration_seconds: float
    p95_duration_seconds: float
    
    # By type
    by_type: dict[str, int] = Field(default_factory=dict)
    by_priority: dict[str, int] = Field(default_factory=dict)


class TaskTrends(BaseSchema):
    """Task trends over time."""
    
    period: str = Field(description="Period: day, week, month")
    
    # Counts over time
    completed: list[TimeSeriesPoint]
    failed: list[TimeSeriesPoint]
    
    # Success rate over time
    success_rate: list[TimeSeriesPoint]
    
    # Duration over time
    avg_duration: list[TimeSeriesPoint]


# =============================================================================
# AGENT ANALYTICS
# =============================================================================

class AgentPerformance(BaseSchema):
    """Performance metrics for a single agent."""
    
    agent_id: UUID
    agent_name: str
    
    total_tasks: int
    successful_tasks: int
    failed_tasks: int
    success_rate: float
    
    total_tokens_used: int
    total_cost_usd: float
    
    average_duration_seconds: float


class AgentAnalytics(BaseSchema):
    """
    Organization-wide agent analytics.
    """
    
    total_agents: int
    active_agents: int
    
    # Top performers
    top_agents_by_tasks: list[AgentPerformance]
    top_agents_by_success: list[AgentPerformance]
    
    # Usage distribution
    tasks_by_agent: dict[str, int] = Field(default_factory=dict)
    tokens_by_agent: dict[str, int] = Field(default_factory=dict)


# =============================================================================
# USAGE/COST ANALYTICS
# =============================================================================

class UsageSummary(BaseSchema):
    """Token and cost usage summary."""
    
    period: str = Field(description="Period: day, week, month, all")
    
    total_tokens: int
    prompt_tokens: int
    completion_tokens: int
    
    total_cost_usd: float
    
    tasks_count: int
    average_tokens_per_task: float
    average_cost_per_task: float


class UsageAnalytics(BaseSchema):
    """
    Detailed usage and cost analytics.
    """
    
    # Current period
    current: UsageSummary
    
    # Previous period for comparison
    previous: Optional[UsageSummary] = None
    
    # Trends
    tokens_trend: float = Field(default=0, description="% change")
    cost_trend: float = Field(default=0, description="% change")
    
    # Breakdown
    by_agent: list[dict[str, Any]] = Field(default_factory=list)
    by_model: dict[str, float] = Field(default_factory=dict)
    
    # Time series
    daily_usage: list[TimeSeries] = Field(default_factory=list)


# =============================================================================
# APPROVAL ANALYTICS
# =============================================================================

class ApprovalAnalytics(BaseSchema):
    """Approval workflow analytics."""
    
    total_approvals: int
    pending: int
    approved: int
    rejected: int
    expired: int
    
    average_response_time_seconds: float
    
    by_urgency: dict[str, int] = Field(default_factory=dict)
    by_type: dict[str, int] = Field(default_factory=dict)


# =============================================================================
# SCHEDULE ANALYTICS
# =============================================================================

class ScheduleAnalytics(BaseSchema):
    """Schedule execution analytics."""
    
    total_schedules: int
    active_schedules: int
    
    total_runs: int
    successful_runs: int
    failed_runs: int
    success_rate: float
    
    runs_by_day: list[TimeSeriesPoint] = Field(default_factory=list)


# =============================================================================
# QUERY PARAMETERS
# =============================================================================

class AnalyticsDateRange(BaseModel):
    """Date range for analytics queries."""
    
    start_date: Optional[date] = Field(
        default=None,
        description="Start date (default: 30 days ago)",
    )
    end_date: Optional[date] = Field(
        default=None,
        description="End date (default: today)",
    )
    
    # Preset periods
    period: Optional[str] = Field(
        default=None,
        pattern="^(today|yesterday|week|month|quarter|year)$",
        description="Preset period (overrides start/end dates)",
    )


class AnalyticsFilters(AnalyticsDateRange):
    """Filters for analytics queries."""
    
    agent_id: Optional[UUID] = None
    task_type: Optional[str] = None
    
    group_by: Optional[str] = Field(
        default="day",
        pattern="^(hour|day|week|month)$",
    )
