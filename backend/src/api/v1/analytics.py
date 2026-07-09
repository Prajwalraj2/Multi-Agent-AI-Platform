"""
Analytics API Routes - HTTP endpoints for dashboard metrics.

WHAT:
    FastAPI router for all analytics-related HTTP endpoints.
    Provides data for dashboards and reports.

WHY:
    - Visibility: Surface system performance data
    - Insights: Help users understand agent behavior
    - Optimization: Enable data-driven decisions

ENDPOINTS:
    GET /analytics/dashboard     - Dashboard overview
    GET /analytics/tasks         - Task analytics
    GET /analytics/agents        - Agent analytics
    GET /analytics/usage         - Usage/cost analytics
"""

from datetime import date
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.core.dependencies import CurrentUser
from src.schemas.analytics import (
    DashboardOverview,
    TaskAnalytics,
    AgentAnalytics,
    UsageAnalytics,
)
from src.services.analytics import AnalyticsService

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Not authorized"},
    },
)


# =============================================================================
# DASHBOARD
# =============================================================================

@router.get(
    "/dashboard",
    response_model=DashboardOverview,
    summary="Dashboard overview",
    description="Get main dashboard metrics for the organization.",
)
async def get_dashboard(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
):
    """
    Get dashboard overview metrics.
    
    Returns high-level metrics including:
    - Task counts (total, today, pending, running, failed)
    - Agent counts (total, active, busy)
    - Approval counts (pending, urgent)
    - Schedule counts (active, runs today)
    - Performance metrics (success rate, avg duration)
    """
    analytics_service = AnalyticsService(db)
    return await analytics_service.get_dashboard_overview(x_org_id, current_user)


# =============================================================================
# TASK ANALYTICS
# =============================================================================

@router.get(
    "/tasks",
    response_model=TaskAnalytics,
    summary="Task analytics",
    description="Get detailed task execution analytics.",
)
async def get_task_analytics(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
    period: Annotated[Optional[str], Query(
        pattern="^(today|yesterday|week|month|quarter|year)$",
        description="Preset period"
    )] = None,
    start_date: Annotated[Optional[date], Query(
        description="Start date (YYYY-MM-DD)"
    )] = None,
    end_date: Annotated[Optional[date], Query(
        description="End date (YYYY-MM-DD)"
    )] = None,
    agent_id: Annotated[Optional[UUID], Query(
        description="Filter by agent"
    )] = None,
):
    """
    Get detailed task analytics.
    
    Returns task metrics including:
    - Total tasks and status breakdown
    - Tasks by type and priority
    - Success rate
    - Duration statistics (average, median, p95)
    
    Use `period` for preset ranges or `start_date`/`end_date` for custom.
    """
    analytics_service = AnalyticsService(db)
    return await analytics_service.get_task_analytics(
        x_org_id,
        current_user,
        period=period,
        start_date=start_date,
        end_date=end_date,
        agent_id=agent_id,
    )


# =============================================================================
# AGENT ANALYTICS
# =============================================================================

@router.get(
    "/agents",
    response_model=AgentAnalytics,
    summary="Agent analytics",
    description="Get agent performance analytics.",
)
async def get_agent_analytics(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
    period: Annotated[Optional[str], Query(
        pattern="^(today|yesterday|week|month|quarter|year)$"
    )] = None,
    start_date: Annotated[Optional[date], Query()] = None,
    end_date: Annotated[Optional[date], Query()] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
):
    """
    Get agent performance analytics.
    
    Returns agent metrics including:
    - Total and active agent counts
    - Top agents by task count
    - Top agents by success rate
    - Task distribution by agent
    - Token usage by agent
    """
    analytics_service = AnalyticsService(db)
    return await analytics_service.get_agent_analytics(
        x_org_id,
        current_user,
        period=period,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
    )


# =============================================================================
# USAGE ANALYTICS
# =============================================================================

@router.get(
    "/usage",
    response_model=UsageAnalytics,
    summary="Usage analytics",
    description="Get token and cost usage analytics.",
)
async def get_usage_analytics(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: CurrentUser,
    x_org_id: Annotated[UUID, Header(alias="X-Org-ID")],
    period: Annotated[Optional[str], Query(
        pattern="^(today|yesterday|week|month|quarter|year)$"
    )] = None,
    start_date: Annotated[Optional[date], Query()] = None,
    end_date: Annotated[Optional[date], Query()] = None,
):
    """
    Get usage and cost analytics.
    
    Returns usage metrics including:
    - Total tokens used
    - Total cost
    - Tasks count
    - Averages per task
    - Comparison to previous period
    - Trends (tokens, cost)
    """
    analytics_service = AnalyticsService(db)
    return await analytics_service.get_usage_analytics(
        x_org_id,
        current_user,
        period=period,
        start_date=start_date,
        end_date=end_date,
    )
