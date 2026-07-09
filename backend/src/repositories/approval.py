"""
Approval Repository - Database operations for Approval model.

WHAT:
    Repository class for approval database operations.
    Handles all direct database interactions for approvals.

WHY:
    - Encapsulation: All approval queries in one place
    - Organization Scope: All queries respect org boundaries
    - Performance: Optimized queries for common operations
    - Statistics: Aggregate queries for metrics

WHAT IT DOES:
    - CRUD operations (inherited from BaseRepository)
    - Filter by status, type, urgency
    - Get pending approvals for user/org
    - Statistics and metrics
    - Expiry handling
"""

from datetime import datetime, timezone, timedelta
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import and_, case, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models.approval import Approval, ApprovalStatus, ApprovalType, ApprovalUrgency
from src.models.agent import Agent
from src.models.task import Task
from src.repositories.base import BaseRepository


class ApprovalRepository(BaseRepository[Approval]):
    """
    Repository for Approval model database operations.
    
    Provides:
    - Standard CRUD operations (inherited)
    - Organization-scoped queries
    - Pending approval queries
    - Status transitions
    - Statistics
    """
    
    def __init__(self, db: AsyncSession):
        """Initialize Approval repository."""
        super().__init__(Approval, db)
    
    # =========================================================================
    # LOOKUP QUERIES
    # =========================================================================
    
    async def get_by_task(
        self,
        task_id: UUID,
    ) -> Optional[Approval]:
        """
        Get the pending approval for a task.
        
        Args:
            task_id: Task ID
            
        Returns:
            Pending approval if exists
        """
        query = select(Approval).where(
            Approval.task_id == task_id,
            Approval.status == ApprovalStatus.PENDING,
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_with_relations(
        self,
        approval_id: UUID,
    ) -> Optional[Approval]:
        """
        Get approval with all related entities loaded.
        
        Args:
            approval_id: Approval ID
            
        Returns:
            Approval with relations
        """
        query = (
            select(Approval)
            .options(
                selectinload(Approval.task),
                selectinload(Approval.agent),
                selectinload(Approval.requested_by),
                selectinload(Approval.resolved_by),
            )
            .where(Approval.id == approval_id)
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    # =========================================================================
    # ORGANIZATION QUERIES
    # =========================================================================
    
    async def get_by_org(
        self,
        org_id: UUID,
        *,
        skip: int = 0,
        limit: int = 100,
        status: Optional[ApprovalStatus] = None,
        approval_type: Optional[ApprovalType] = None,
        urgency: Optional[ApprovalUrgency] = None,
        agent_id: Optional[UUID] = None,
        pending_only: bool = False,
    ) -> Sequence[Approval]:
        """
        Get approvals for an organization with filtering.
        
        Args:
            org_id: Organization ID
            skip: Pagination offset
            limit: Max results
            status: Filter by status
            approval_type: Filter by type
            urgency: Filter by urgency
            agent_id: Filter by agent
            pending_only: Only pending approvals
            
        Returns:
            List of approvals
        """
        query = (
            select(Approval)
            .options(
                selectinload(Approval.task),
                selectinload(Approval.agent),
            )
            .where(Approval.organization_id == org_id)
        )
        
        if status:
            query = query.where(Approval.status == status)
        elif pending_only:
            query = query.where(Approval.status == ApprovalStatus.PENDING)
        
        if approval_type:
            query = query.where(Approval.approval_type == approval_type)
        
        if urgency:
            query = query.where(Approval.urgency == urgency)
        
        if agent_id:
            query = query.where(Approval.agent_id == agent_id)
        
        # Order by urgency (critical first), then creation time
        urgency_order = case(
            (Approval.urgency == ApprovalUrgency.CRITICAL, 1),
            (Approval.urgency == ApprovalUrgency.HIGH, 2),
            (Approval.urgency == ApprovalUrgency.MEDIUM, 3),
            (Approval.urgency == ApprovalUrgency.LOW, 4),
            else_=5,
        )
        
        query = query.order_by(urgency_order, Approval.created_at.desc())
        query = query.offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def count_by_org(
        self,
        org_id: UUID,
        *,
        status: Optional[ApprovalStatus] = None,
        approval_type: Optional[ApprovalType] = None,
        urgency: Optional[ApprovalUrgency] = None,
        agent_id: Optional[UUID] = None,
        pending_only: bool = False,
    ) -> int:
        """
        Count approvals for an organization with filtering.
        """
        query = select(func.count()).select_from(Approval).where(
            Approval.organization_id == org_id
        )
        
        if status:
            query = query.where(Approval.status == status)
        elif pending_only:
            query = query.where(Approval.status == ApprovalStatus.PENDING)
        
        if approval_type:
            query = query.where(Approval.approval_type == approval_type)
        
        if urgency:
            query = query.where(Approval.urgency == urgency)
        
        if agent_id:
            query = query.where(Approval.agent_id == agent_id)
        
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    # =========================================================================
    # PENDING APPROVALS
    # =========================================================================
    
    async def get_pending_count(
        self,
        org_id: UUID,
    ) -> int:
        """
        Get count of pending approvals for an organization.
        
        Args:
            org_id: Organization ID
            
        Returns:
            Number of pending approvals
        """
        query = select(func.count()).select_from(Approval).where(
            Approval.organization_id == org_id,
            Approval.status == ApprovalStatus.PENDING,
        )
        result = await self.db.execute(query)
        return result.scalar() or 0
    
    async def get_pending_by_urgency(
        self,
        org_id: UUID,
    ) -> dict[str, int]:
        """
        Get pending approvals count grouped by urgency.
        
        Args:
            org_id: Organization ID
            
        Returns:
            Dict of urgency -> count
        """
        query = (
            select(Approval.urgency, func.count())
            .where(
                Approval.organization_id == org_id,
                Approval.status == ApprovalStatus.PENDING,
            )
            .group_by(Approval.urgency)
        )
        result = await self.db.execute(query)
        return {str(row[0].value): row[1] for row in result.all()}
    
    # =========================================================================
    # STATUS TRANSITIONS
    # =========================================================================
    
    async def approve(
        self,
        approval_id: UUID,
        resolved_by_id: UUID,
        note: Optional[str] = None,
    ) -> Optional[Approval]:
        """
        Approve an approval request.
        
        Args:
            approval_id: Approval ID
            resolved_by_id: User approving
            note: Optional note
            
        Returns:
            Updated approval
        """
        approval = await self.get(approval_id)
        if not approval or approval.status != ApprovalStatus.PENDING:
            return None
        
        approval.status = ApprovalStatus.APPROVED
        approval.resolved_at = datetime.now(timezone.utc)
        approval.resolved_by_id = resolved_by_id
        approval.resolution_note = note
        
        await self.db.commit()
        await self.db.refresh(approval)
        return approval
    
    async def reject(
        self,
        approval_id: UUID,
        resolved_by_id: UUID,
        reason: str,
        note: Optional[str] = None,
    ) -> Optional[Approval]:
        """
        Reject an approval request.
        
        Args:
            approval_id: Approval ID
            resolved_by_id: User rejecting
            reason: Rejection reason
            note: Optional note
            
        Returns:
            Updated approval
        """
        approval = await self.get(approval_id)
        if not approval or approval.status != ApprovalStatus.PENDING:
            return None
        
        approval.status = ApprovalStatus.REJECTED
        approval.resolved_at = datetime.now(timezone.utc)
        approval.resolved_by_id = resolved_by_id
        approval.rejection_reason = reason
        approval.resolution_note = note
        
        await self.db.commit()
        await self.db.refresh(approval)
        return approval
    
    async def cancel(
        self,
        approval_id: UUID,
    ) -> Optional[Approval]:
        """
        Cancel an approval (when task is cancelled).
        
        Args:
            approval_id: Approval ID
            
        Returns:
            Updated approval
        """
        approval = await self.get(approval_id)
        if not approval or approval.status != ApprovalStatus.PENDING:
            return None
        
        approval.status = ApprovalStatus.CANCELLED
        approval.resolved_at = datetime.now(timezone.utc)
        
        await self.db.commit()
        await self.db.refresh(approval)
        return approval
    
    async def expire(
        self,
        approval_id: UUID,
    ) -> Optional[Approval]:
        """
        Mark approval as expired.
        
        Args:
            approval_id: Approval ID
            
        Returns:
            Updated approval
        """
        approval = await self.get(approval_id)
        if not approval or approval.status != ApprovalStatus.PENDING:
            return None
        
        approval.status = ApprovalStatus.EXPIRED
        approval.resolved_at = datetime.now(timezone.utc)
        
        await self.db.commit()
        await self.db.refresh(approval)
        return approval
    
    # =========================================================================
    # EXPIRY HANDLING
    # =========================================================================
    
    async def get_expired_approvals(self) -> Sequence[Approval]:
        """
        Get all pending approvals that have expired.
        
        Returns:
            List of expired approvals
        """
        now = datetime.now(timezone.utc)
        query = select(Approval).where(
            Approval.status == ApprovalStatus.PENDING,
            Approval.expires_at.is_not(None),
            Approval.expires_at < now,
        )
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def expire_all_expired(self) -> int:
        """
        Expire all pending approvals that have passed their expiry.
        
        Returns:
            Number of approvals expired
        """
        now = datetime.now(timezone.utc)
        stmt = (
            update(Approval)
            .where(
                Approval.status == ApprovalStatus.PENDING,
                Approval.expires_at.is_not(None),
                Approval.expires_at < now,
            )
            .values(
                status=ApprovalStatus.EXPIRED,
                resolved_at=now,
            )
        )
        result = await self.db.execute(stmt)
        await self.db.commit()
        return result.rowcount
    
    # =========================================================================
    # STATISTICS
    # =========================================================================
    
    async def get_stats(
        self,
        org_id: UUID,
    ) -> dict:
        """
        Get approval statistics for an organization.
        
        Args:
            org_id: Organization ID
            
        Returns:
            Statistics dictionary
        """
        # Count by status
        status_query = (
            select(Approval.status, func.count())
            .where(Approval.organization_id == org_id)
            .group_by(Approval.status)
        )
        status_result = await self.db.execute(status_query)
        status_counts = {str(row[0].value): row[1] for row in status_result.all()}
        
        # Count by urgency (pending only)
        urgency_query = (
            select(Approval.urgency, func.count())
            .where(
                Approval.organization_id == org_id,
                Approval.status == ApprovalStatus.PENDING,
            )
            .group_by(Approval.urgency)
        )
        urgency_result = await self.db.execute(urgency_query)
        by_urgency = {str(row[0].value): row[1] for row in urgency_result.all()}
        
        # Count by type
        type_query = (
            select(Approval.approval_type, func.count())
            .where(Approval.organization_id == org_id)
            .group_by(Approval.approval_type)
        )
        type_result = await self.db.execute(type_query)
        by_type = {str(row[0].value): row[1] for row in type_result.all()}
        
        # Average resolution time (for resolved approvals)
        avg_time_query = (
            select(func.avg(
                func.extract('epoch', Approval.resolved_at - Approval.created_at) / 60
            ))
            .where(
                Approval.organization_id == org_id,
                Approval.status.in_([ApprovalStatus.APPROVED, ApprovalStatus.REJECTED]),
                Approval.resolved_at.is_not(None),
            )
        )
        avg_time_result = await self.db.execute(avg_time_query)
        avg_resolution_minutes = avg_time_result.scalar()
        
        # Calculate totals
        total = sum(status_counts.values())
        approved = status_counts.get("approved", 0)
        rejected = status_counts.get("rejected", 0)
        resolved = approved + rejected
        
        return {
            "total": total,
            "pending": status_counts.get("pending", 0),
            "approved": approved,
            "rejected": rejected,
            "expired": status_counts.get("expired", 0),
            "cancelled": status_counts.get("cancelled", 0),
            "approval_rate": (approved / resolved * 100) if resolved > 0 else 0,
            "avg_resolution_minutes": float(avg_resolution_minutes) if avg_resolution_minutes else None,
            "by_urgency": by_urgency,
            "by_type": by_type,
        }
