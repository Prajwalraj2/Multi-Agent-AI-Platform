"""
Analytics Repository - Aggregation queries for dashboard metrics.

WHAT:
    Repository class for analytics aggregation queries.
    Gathers metrics from tasks, agents, approvals, schedules.

WHY:
    - Performance: Optimized aggregation queries
    - Centralized: All analytics queries in one place
    - Flexibility: Support various time ranges and filters

WHAT IT DOES:
    - Dashboard overview metrics
    - Task performance analytics
    - Agent performance analytics
    - Usage/cost analytics
"""

from datetime import datetime, timedelta, timezone, date
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import and_, case, cast, func, select, Float
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.agent import Agent, AgentStatus
from src.models.approval import Approval, ApprovalStatus, ApprovalUrgency
from src.models.organization import Membership
from src.models.schedule import Schedule, ScheduleRun, ScheduleStatus, ScheduleRunStatus
from src.models.task import Task, TaskStatus, TaskType, TaskPriority


class AnalyticsRepository:
    """
    Repository for analytics aggregation queries.
    
    All methods are organization-scoped for multi-tenancy.
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize analytics repository."""
        self.db = db
    
    # =========================================================================
    # DASHBOARD OVERVIEW
    # =========================================================================
    
    async def get_dashboard_overview(
        self,
        org_id: UUID,
        today: Optional[date] = None,
    ) -> dict:
        """
        Get dashboard overview metrics.
        
        Args:
            org_id: Organization ID
            today: Today's date (default: UTC today)
            
        Returns:
            Dict with overview metrics
        """
        if today is None:
            today = datetime.now(timezone.utc).date()
        
        today_start = datetime.combine(today, datetime.min.time()).replace(tzinfo=timezone.utc)
        today_end = today_start + timedelta(days=1)
        
        # Task counts
        task_stats = await self._get_task_stats(org_id, today_start, today_end)
        
        # Agent counts
        agent_stats = await self._get_agent_stats(org_id)
        
        # Approval counts
        approval_stats = await self._get_approval_stats(org_id)
        
        # Schedule counts
        schedule_stats = await self._get_schedule_stats(org_id, today_start, today_end)
        
        # Member count
        member_count = await self._get_member_count(org_id)
        
        # Performance metrics
        performance = await self._get_performance_metrics(org_id)
        
        return {
            **task_stats,
            **agent_stats,
            **approval_stats,
            **schedule_stats,
            "total_members": member_count,
            **performance,
        }
    
    async def _get_task_stats(
        self,
        org_id: UUID,
        today_start: datetime,
        today_end: datetime,
    ) -> dict:
        """Get task statistics."""
        # Total tasks
        total_query = select(func.count()).select_from(Task).where(
            Task.organization_id == org_id
        )
        total_result = await self.db.execute(total_query)
        total_tasks = total_result.scalar() or 0
        
        # Today's tasks
        today_query = select(func.count()).select_from(Task).where(
            Task.organization_id == org_id,
            Task.created_at >= today_start,
            Task.created_at < today_end,
        )
        today_result = await self.db.execute(today_query)
        tasks_today = today_result.scalar() or 0
        
        # Completed today
        completed_query = select(func.count()).select_from(Task).where(
            Task.organization_id == org_id,
            Task.status == TaskStatus.COMPLETED,
            Task.completed_at >= today_start,
            Task.completed_at < today_end,
        )
        completed_result = await self.db.execute(completed_query)
        completed_today = completed_result.scalar() or 0
        
        # Failed today
        failed_query = select(func.count()).select_from(Task).where(
            Task.organization_id == org_id,
            Task.status == TaskStatus.FAILED,
            Task.completed_at >= today_start,
            Task.completed_at < today_end,
        )
        failed_result = await self.db.execute(failed_query)
        failed_today = failed_result.scalar() or 0
        
        # Pending tasks
        pending_query = select(func.count()).select_from(Task).where(
            Task.organization_id == org_id,
            Task.status == TaskStatus.PENDING,
        )
        pending_result = await self.db.execute(pending_query)
        tasks_pending = pending_result.scalar() or 0
        
        # Running tasks
        running_query = select(func.count()).select_from(Task).where(
            Task.organization_id == org_id,
            Task.status == TaskStatus.RUNNING,
        )
        running_result = await self.db.execute(running_query)
        tasks_running = running_result.scalar() or 0
        
        return {
            "total_tasks": total_tasks,
            "tasks_today": tasks_today,
            "tasks_completed_today": completed_today,
            "tasks_failed_today": failed_today,
            "tasks_pending": tasks_pending,
            "tasks_running": tasks_running,
        }
    
    async def _get_agent_stats(self, org_id: UUID) -> dict:
        """Get agent statistics."""
        # Total agents
        total_query = select(func.count()).select_from(Agent).where(
            Agent.organization_id == org_id,
            Agent.deleted_at.is_(None),
        )
        total_result = await self.db.execute(total_query)
        total_agents = total_result.scalar() or 0
        
        # Active agents (not disabled)
        active_query = select(func.count()).select_from(Agent).where(
            Agent.organization_id == org_id,
            Agent.status != AgentStatus.DISABLED,
            Agent.deleted_at.is_(None),
        )
        active_result = await self.db.execute(active_query)
        active_agents = active_result.scalar() or 0
        
        # Busy agents (with running tasks)
        busy_query = (
            select(func.count(func.distinct(Task.agent_id)))
            .select_from(Task)
            .where(
                Task.organization_id == org_id,
                Task.status == TaskStatus.RUNNING,
            )
        )
        busy_result = await self.db.execute(busy_query)
        busy_agents = busy_result.scalar() or 0
        
        return {
            "total_agents": total_agents,
            "active_agents": active_agents,
            "busy_agents": busy_agents,
        }
    
    async def _get_approval_stats(self, org_id: UUID) -> dict:
        """Get approval statistics."""
        # Pending approvals
        pending_query = select(func.count()).select_from(Approval).where(
            Approval.organization_id == org_id,
            Approval.status == ApprovalStatus.PENDING,
        )
        pending_result = await self.db.execute(pending_query)
        pending_approvals = pending_result.scalar() or 0
        
        # Urgent pending
        urgent_query = select(func.count()).select_from(Approval).where(
            Approval.organization_id == org_id,
            Approval.status == ApprovalStatus.PENDING,
            Approval.urgency.in_([ApprovalUrgency.HIGH, ApprovalUrgency.CRITICAL]),
        )
        urgent_result = await self.db.execute(urgent_query)
        urgent_approvals = urgent_result.scalar() or 0
        
        return {
            "pending_approvals": pending_approvals,
            "urgent_approvals": urgent_approvals,
        }
    
    async def _get_schedule_stats(
        self,
        org_id: UUID,
        today_start: datetime,
        today_end: datetime,
    ) -> dict:
        """Get schedule statistics."""
        # Active schedules
        active_query = select(func.count()).select_from(Schedule).where(
            Schedule.organization_id == org_id,
            Schedule.status == ScheduleStatus.ACTIVE,
            Schedule.deleted_at.is_(None),
        )
        active_result = await self.db.execute(active_query)
        active_schedules = active_result.scalar() or 0
        
        # Runs today
        runs_query = (
            select(func.count())
            .select_from(ScheduleRun)
            .join(Schedule)
            .where(
                Schedule.organization_id == org_id,
                ScheduleRun.created_at >= today_start,
                ScheduleRun.created_at < today_end,
            )
        )
        runs_result = await self.db.execute(runs_query)
        runs_today = runs_result.scalar() or 0
        
        return {
            "active_schedules": active_schedules,
            "schedules_run_today": runs_today,
        }
    
    async def _get_member_count(self, org_id: UUID) -> int:
        """Get member count."""
        query = select(func.count()).select_from(Membership).where(
            Membership.organization_id == org_id
        )
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    async def _get_performance_metrics(self, org_id: UUID) -> dict:
        """Get performance metrics (last 30 days)."""
        thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
        
        # Success rate
        success_query = (
            select(
                func.count().filter(Task.status == TaskStatus.COMPLETED).label("completed"),
                func.count().filter(Task.status.in_([
                    TaskStatus.COMPLETED,
                    TaskStatus.FAILED,
                ])).label("finished"),
            )
            .select_from(Task)
            .where(
                Task.organization_id == org_id,
                Task.created_at >= thirty_days_ago,
            )
        )
        success_result = await self.db.execute(success_query)
        row = success_result.one()
        
        completed = row.completed or 0
        finished = row.finished or 1  # Avoid division by zero
        success_rate = (completed / finished) * 100 if finished > 0 else 0
        
        # Average duration
        duration_query = (
            select(
                func.avg(
                    func.extract("epoch", Task.completed_at - Task.started_at)
                )
            )
            .select_from(Task)
            .where(
                Task.organization_id == org_id,
                Task.status == TaskStatus.COMPLETED,
                Task.started_at.is_not(None),
                Task.completed_at.is_not(None),
            )
        )
        duration_result = await self.db.execute(duration_query)
        avg_duration = duration_result.scalar() or 0
        
        return {
            "task_success_rate": round(success_rate, 2),
            "average_task_duration": round(avg_duration, 2),
        }
    
    # =========================================================================
    # TASK ANALYTICS
    # =========================================================================
    
    async def get_task_analytics(
        self,
        org_id: UUID,
        start_date: date,
        end_date: date,
        agent_id: Optional[UUID] = None,
    ) -> dict:
        """Get detailed task analytics."""
        start = datetime.combine(start_date, datetime.min.time()).replace(tzinfo=timezone.utc)
        end = datetime.combine(end_date, datetime.max.time()).replace(tzinfo=timezone.utc)
        
        conditions = [
            Task.organization_id == org_id,
            Task.created_at >= start,
            Task.created_at <= end,
        ]
        if agent_id:
            conditions.append(Task.agent_id == agent_id)
        
        # Status breakdown
        status_query = (
            select(Task.status, func.count())
            .where(and_(*conditions))
            .group_by(Task.status)
        )
        status_result = await self.db.execute(status_query)
        status_counts = {row[0].value: row[1] for row in status_result.all()}
        
        # By type
        type_query = (
            select(Task.task_type, func.count())
            .where(and_(*conditions))
            .group_by(Task.task_type)
        )
        type_result = await self.db.execute(type_query)
        by_type = {row[0].value: row[1] for row in type_result.all()}
        
        # By priority
        priority_query = (
            select(Task.priority, func.count())
            .where(and_(*conditions))
            .group_by(Task.priority)
        )
        priority_result = await self.db.execute(priority_query)
        by_priority = {row[0].value: row[1] for row in priority_result.all()}
        
        # Total
        total = sum(status_counts.values())
        
        # Performance metrics
        completed = status_counts.get("completed", 0)
        failed = status_counts.get("failed", 0)
        finished = completed + failed
        success_rate = (completed / finished * 100) if finished > 0 else 0
        
        # Duration stats
        duration_stats = await self._get_duration_stats(org_id, start, end, agent_id)
        
        return {
            "total": total,
            "status_breakdown": {
                "pending": status_counts.get("pending", 0),
                "queued": status_counts.get("queued", 0),
                "running": status_counts.get("running", 0),
                "waiting_approval": status_counts.get("waiting_approval", 0),
                "completed": status_counts.get("completed", 0),
                "failed": status_counts.get("failed", 0),
                "cancelled": status_counts.get("cancelled", 0),
            },
            "by_type": by_type,
            "by_priority": by_priority,
            "success_rate": round(success_rate, 2),
            **duration_stats,
        }
    
    async def _get_duration_stats(
        self,
        org_id: UUID,
        start: datetime,
        end: datetime,
        agent_id: Optional[UUID] = None,
    ) -> dict:
        """Get task duration statistics."""
        conditions = [
            Task.organization_id == org_id,
            Task.status == TaskStatus.COMPLETED,
            Task.started_at.is_not(None),
            Task.completed_at.is_not(None),
            Task.created_at >= start,
            Task.created_at <= end,
        ]
        if agent_id:
            conditions.append(Task.agent_id == agent_id)
        
        query = (
            select(
                func.avg(func.extract("epoch", Task.completed_at - Task.started_at)),
                func.percentile_cont(0.5).within_group(
                    func.extract("epoch", Task.completed_at - Task.started_at)
                ),
                func.percentile_cont(0.95).within_group(
                    func.extract("epoch", Task.completed_at - Task.started_at)
                ),
            )
            .where(and_(*conditions))
        )
        
        result = await self.db.execute(query)
        row = result.one()
        
        return {
            "average_duration_seconds": round(row[0] or 0, 2),
            "median_duration_seconds": round(row[1] or 0, 2),
            "p95_duration_seconds": round(row[2] or 0, 2),
        }
    
    # =========================================================================
    # AGENT ANALYTICS
    # =========================================================================
    
    async def get_agent_performance(
        self,
        org_id: UUID,
        start_date: date,
        end_date: date,
        limit: int = 10,
    ) -> list[dict]:
        """Get agent performance rankings."""
        start = datetime.combine(start_date, datetime.min.time()).replace(tzinfo=timezone.utc)
        end = datetime.combine(end_date, datetime.max.time()).replace(tzinfo=timezone.utc)
        
        query = (
            select(
                Agent.id,
                Agent.name,
                func.count(Task.id).label("total_tasks"),
                func.count(Task.id).filter(Task.status == TaskStatus.COMPLETED).label("successful"),
                func.count(Task.id).filter(Task.status == TaskStatus.FAILED).label("failed"),
                func.sum(Task.tokens_used).label("tokens"),
                func.sum(Task.cost_usd).label("cost"),
                func.avg(
                    func.extract("epoch", Task.completed_at - Task.started_at)
                ).filter(
                    Task.status == TaskStatus.COMPLETED,
                    Task.started_at.is_not(None),
                    Task.completed_at.is_not(None),
                ).label("avg_duration"),
            )
            .select_from(Agent)
            .outerjoin(Task, and_(
                Task.agent_id == Agent.id,
                Task.created_at >= start,
                Task.created_at <= end,
            ))
            .where(
                Agent.organization_id == org_id,
                Agent.deleted_at.is_(None),
            )
            .group_by(Agent.id, Agent.name)
            .order_by(func.count(Task.id).desc())
            .limit(limit)
        )
        
        result = await self.db.execute(query)
        rows = result.all()
        
        agents = []
        for row in rows:
            total = row.total_tasks or 0
            successful = row.successful or 0
            success_rate = (successful / total * 100) if total > 0 else 0
            
            agents.append({
                "agent_id": row.id,
                "agent_name": row.name,
                "total_tasks": total,
                "successful_tasks": successful,
                "failed_tasks": row.failed or 0,
                "success_rate": round(success_rate, 2),
                "total_tokens_used": row.tokens or 0,
                "total_cost_usd": float(row.cost or 0),
                "average_duration_seconds": round(row.avg_duration or 0, 2),
            })
        
        return agents
    
    # =========================================================================
    # USAGE ANALYTICS
    # =========================================================================
    
    async def get_usage_summary(
        self,
        org_id: UUID,
        start_date: date,
        end_date: date,
    ) -> dict:
        """Get usage and cost summary."""
        start = datetime.combine(start_date, datetime.min.time()).replace(tzinfo=timezone.utc)
        end = datetime.combine(end_date, datetime.max.time()).replace(tzinfo=timezone.utc)
        
        query = (
            select(
                func.count(Task.id).label("tasks"),
                func.sum(Task.tokens_used).label("tokens"),
                func.sum(Task.cost_usd).label("cost"),
            )
            .where(
                Task.organization_id == org_id,
                Task.created_at >= start,
                Task.created_at <= end,
            )
        )
        
        result = await self.db.execute(query)
        row = result.one()
        
        tasks = row.tasks or 0
        tokens = row.tokens or 0
        cost = float(row.cost or 0)
        
        return {
            "period": f"{start_date.isoformat()} to {end_date.isoformat()}",
            "total_tokens": tokens,
            "prompt_tokens": 0,  # Would need token breakdown stored
            "completion_tokens": 0,
            "total_cost_usd": cost,
            "tasks_count": tasks,
            "average_tokens_per_task": round(tokens / tasks, 2) if tasks > 0 else 0,
            "average_cost_per_task": round(cost / tasks, 4) if tasks > 0 else 0,
        }
