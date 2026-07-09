"""
Analytics Service - Business logic for analytics and metrics.

WHAT:
    Service class for analytics operations.
    Provides dashboard metrics and performance insights.

WHY:
    - Visibility: Understand system performance
    - Optimization: Identify bottlenecks and issues
    - Planning: Data-driven capacity planning

WHAT IT DOES:
    - get_dashboard(): Main dashboard metrics
    - get_task_analytics(): Task performance details
    - get_agent_analytics(): Agent performance details
    - get_usage_analytics(): Token/cost tracking
"""

import structlog
from datetime import date, datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ForbiddenException
from src.models.user import User
from src.repositories.analytics import AnalyticsRepository
from src.repositories.organization import MembershipRepository
from src.schemas.analytics import (
    DashboardOverview,
    TaskAnalytics,
    TaskStatusBreakdown,
    AgentAnalytics,
    AgentPerformance,
    UsageSummary,
    UsageAnalytics,
)

logger = structlog.get_logger()


class AnalyticsService:
    """
    Service for analytics and metrics operations.
    
    Handles:
    - Dashboard overview metrics
    - Task performance analytics
    - Agent performance analytics
    - Usage and cost analytics
    """
    
    def __init__(self, db: AsyncSession):
        """
        Initialize analytics service.
        
        Args:
            db: Async database session
        """
        self.analytics_repo = AnalyticsRepository(db)
        self.membership_repo = MembershipRepository(db)
    
    # =========================================================================
    # HELPER METHODS
    # =========================================================================
    
    async def _validate_org_access(self, user: User, org_id: UUID) -> None:
        """Validate user has access to organization."""
        if not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
    
    def _get_date_range(
        self,
        period: Optional[str],
        start_date: Optional[date],
        end_date: Optional[date],
    ) -> tuple[date, date]:
        """
        Get date range from period preset or explicit dates.
        
        Args:
            period: Preset period (today, week, month, etc.)
            start_date: Explicit start date
            end_date: Explicit end date
            
        Returns:
            Tuple of (start_date, end_date)
        """
        today = datetime.now(timezone.utc).date()
        
        if period:
            if period == "today":
                return today, today
            elif period == "yesterday":
                yesterday = today - timedelta(days=1)
                return yesterday, yesterday
            elif period == "week":
                start = today - timedelta(days=7)
                return start, today
            elif period == "month":
                start = today - timedelta(days=30)
                return start, today
            elif period == "quarter":
                start = today - timedelta(days=90)
                return start, today
            elif period == "year":
                start = today - timedelta(days=365)
                return start, today
        
        # Use explicit dates or defaults
        if not start_date:
            start_date = today - timedelta(days=30)
        if not end_date:
            end_date = today
        
        return start_date, end_date
    
    # =========================================================================
    # DASHBOARD
    # =========================================================================
    
    async def get_dashboard_overview(
        self,
        org_id: UUID,
        user: User,
    ) -> DashboardOverview:
        """
        Get main dashboard overview metrics.
        
        Args:
            org_id: Organization ID
            user: Current user
            
        Returns:
            Dashboard overview metrics
        """
        await self._validate_org_access(user, org_id)
        
        metrics = await self.analytics_repo.get_dashboard_overview(org_id)
        
        logger.debug(
            "dashboard_overview_fetched",
            org_id=str(org_id),
            user_id=str(user.id),
        )
        
        return DashboardOverview(**metrics)
    
    # =========================================================================
    # TASK ANALYTICS
    # =========================================================================
    
    async def get_task_analytics(
        self,
        org_id: UUID,
        user: User,
        *,
        period: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        agent_id: Optional[UUID] = None,
    ) -> TaskAnalytics:
        """
        Get detailed task analytics.
        
        Args:
            org_id: Organization ID
            user: Current user
            period: Preset period
            start_date: Custom start date
            end_date: Custom end date
            agent_id: Filter by agent
            
        Returns:
            Task analytics
        """
        await self._validate_org_access(user, org_id)
        
        start, end = self._get_date_range(period, start_date, end_date)
        
        metrics = await self.analytics_repo.get_task_analytics(
            org_id, start, end, agent_id
        )
        
        logger.debug(
            "task_analytics_fetched",
            org_id=str(org_id),
            start=start.isoformat(),
            end=end.isoformat(),
        )
        
        return TaskAnalytics(
            total=metrics["total"],
            status_breakdown=TaskStatusBreakdown(**metrics["status_breakdown"]),
            by_type=metrics["by_type"],
            by_priority=metrics["by_priority"],
            success_rate=metrics["success_rate"],
            average_duration_seconds=metrics["average_duration_seconds"],
            median_duration_seconds=metrics["median_duration_seconds"],
            p95_duration_seconds=metrics["p95_duration_seconds"],
        )
    
    # =========================================================================
    # AGENT ANALYTICS
    # =========================================================================
    
    async def get_agent_analytics(
        self,
        org_id: UUID,
        user: User,
        *,
        period: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        limit: int = 10,
    ) -> AgentAnalytics:
        """
        Get agent performance analytics.
        
        Args:
            org_id: Organization ID
            user: Current user
            period: Preset period
            start_date: Custom start date
            end_date: Custom end date
            limit: Max agents to return
            
        Returns:
            Agent analytics
        """
        await self._validate_org_access(user, org_id)
        
        start, end = self._get_date_range(period, start_date, end_date)
        
        agents = await self.analytics_repo.get_agent_performance(
            org_id, start, end, limit
        )
        
        # Get overall agent counts from dashboard
        dashboard = await self.analytics_repo.get_dashboard_overview(org_id)
        
        # Build response
        agent_list = [AgentPerformance(**a) for a in agents]
        
        # Sort by different criteria
        top_by_tasks = sorted(agent_list, key=lambda x: x.total_tasks, reverse=True)
        top_by_success = sorted(
            [a for a in agent_list if a.total_tasks > 0],
            key=lambda x: x.success_rate,
            reverse=True,
        )
        
        # Build distribution dicts
        tasks_by_agent = {a.agent_name: a.total_tasks for a in agent_list}
        tokens_by_agent = {a.agent_name: a.total_tokens_used for a in agent_list}
        
        logger.debug(
            "agent_analytics_fetched",
            org_id=str(org_id),
            agent_count=len(agents),
        )
        
        return AgentAnalytics(
            total_agents=dashboard["total_agents"],
            active_agents=dashboard["active_agents"],
            top_agents_by_tasks=top_by_tasks[:limit],
            top_agents_by_success=top_by_success[:limit],
            tasks_by_agent=tasks_by_agent,
            tokens_by_agent=tokens_by_agent,
        )
    
    # =========================================================================
    # USAGE ANALYTICS
    # =========================================================================
    
    async def get_usage_analytics(
        self,
        org_id: UUID,
        user: User,
        *,
        period: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> UsageAnalytics:
        """
        Get usage and cost analytics.
        
        Args:
            org_id: Organization ID
            user: Current user
            period: Preset period
            start_date: Custom start date
            end_date: Custom end date
            
        Returns:
            Usage analytics with trend comparison
        """
        await self._validate_org_access(user, org_id)
        
        start, end = self._get_date_range(period, start_date, end_date)
        
        # Current period
        current = await self.analytics_repo.get_usage_summary(org_id, start, end)
        
        # Previous period (same duration before start)
        duration = end - start
        prev_end = start - timedelta(days=1)
        prev_start = prev_end - duration
        previous = await self.analytics_repo.get_usage_summary(org_id, prev_start, prev_end)
        
        # Calculate trends
        tokens_trend = 0
        cost_trend = 0
        
        if previous["total_tokens"] > 0:
            tokens_trend = (
                (current["total_tokens"] - previous["total_tokens"]) 
                / previous["total_tokens"] * 100
            )
        
        if previous["total_cost_usd"] > 0:
            cost_trend = (
                (current["total_cost_usd"] - previous["total_cost_usd"]) 
                / previous["total_cost_usd"] * 100
            )
        
        logger.debug(
            "usage_analytics_fetched",
            org_id=str(org_id),
            tokens=current["total_tokens"],
            cost=current["total_cost_usd"],
        )
        
        return UsageAnalytics(
            current=UsageSummary(**current),
            previous=UsageSummary(**previous),
            tokens_trend=round(tokens_trend, 2),
            cost_trend=round(cost_trend, 2),
        )
