"""
Approval Service - Business logic for approval management.

WHAT:
    Service class containing all approval business logic.
    Handles approval creation, resolution, and task integration.

WHY:
    - Human-in-the-Loop: Enable human oversight of agent actions
    - Safety: Prevent irreversible actions without review
    - Integration: Connect approvals with task lifecycle
    - Notifications: Alert users when approval is needed

WHAT IT DOES:
    - create_approval(): Create approval request (called by agent)
    - approve(): Approve an action and resume task
    - reject(): Reject an action and fail task
    - get_pending(): Get approvals needing attention
    - expire_overdue(): Handle expired approvals
"""

import structlog
from datetime import datetime, timezone, timedelta
from typing import Optional, Sequence, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import (
    BadRequestException,
    ForbiddenException,
    NotFoundException,
)
from src.models.approval import Approval, ApprovalStatus, ApprovalType, ApprovalUrgency
from src.models.task import TaskStatus
from src.models.user import User
from src.repositories.approval import ApprovalRepository
from src.repositories.organization import MembershipRepository
from src.repositories.task import TaskRepository
from src.repositories.agent import AgentRepository
from src.schemas.approval import ApprovalCreate
from src.services.base import BaseService

logger = structlog.get_logger()


class ApprovalService(BaseService[Approval, ApprovalRepository]):
    """
    Service for approval management operations.
    
    Handles:
    - Approval CRUD with organization scoping
    - Approval/rejection with task integration
    - Expiry handling
    - Statistics and metrics
    """
    
    def __init__(self, db: AsyncSession):
        """
        Initialize approval service.
        
        Args:
            db: Async database session
        """
        super().__init__(ApprovalRepository(db))
        self.approval_repo = self.repository
        self.task_repo = TaskRepository(db)
        self.agent_repo = AgentRepository(db)
        self.membership_repo = MembershipRepository(db)
    
    # =========================================================================
    # APPROVAL CREATION (Internal use by agent service)
    # =========================================================================
    
    async def create_approval(
        self,
        org_id: UUID,
        data: ApprovalCreate,
    ) -> Approval:
        """
        Create a new approval request.
        
        Called internally when an agent needs human approval.
        
        Flow:
        1. Validate task exists and is running
        2. Create approval with expiry
        3. Update task status to WAITING_APPROVAL
        4. (TODO) Send notifications
        
        Args:
            org_id: Organization ID
            data: Approval creation data
            
        Returns:
            Created approval
            
        Raises:
            NotFoundException: If task/agent not found
            BadRequestException: If task is not running
        """
        # Validate task
        task = await self.task_repo.get(data.task_id)
        if not task or task.organization_id != org_id:
            raise NotFoundException(resource="Task", resource_id=str(data.task_id))
        
        if task.status != TaskStatus.RUNNING:
            raise BadRequestException(
                f"Task must be running to request approval. Current status: {task.status}"
            )
        
        # Validate agent
        agent = await self.agent_repo.get(data.agent_id)
        if not agent or agent.organization_id != org_id:
            raise NotFoundException(resource="Agent", resource_id=str(data.agent_id))
        
        # Calculate expiry time
        expires_at = None
        if data.expires_in_minutes:
            expires_at = datetime.now(timezone.utc) + timedelta(minutes=data.expires_in_minutes)
        
        # Create approval
        approval = await self.approval_repo.create({
            "title": data.title,
            "description": data.description,
            "approval_type": data.approval_type,
            "urgency": data.urgency,
            "action_data": data.action_data,
            "context": data.context,
            "impact_summary": data.impact_summary,
            "expires_at": expires_at,
            "organization_id": org_id,
            "task_id": data.task_id,
            "agent_id": data.agent_id,
            "requested_by_id": data.requested_by_id,
        })
        
        # Update task status
        await self.task_repo.set_waiting_approval(
            task.id,
            checkpoint_id=str(approval.id),  # Store approval ID
            current_step="approval",
        )
        
        logger.info(
            "approval_created",
            approval_id=str(approval.id),
            task_id=str(data.task_id),
            agent_id=str(data.agent_id),
            type=data.approval_type.value,
            urgency=data.urgency.value,
        )
        
        # TODO: Send notification to org members
        
        return approval
    
    # =========================================================================
    # APPROVAL RETRIEVAL
    # =========================================================================
    
    async def get_approval(
        self,
        approval_id: UUID,
        org_id: UUID,
        user: User,
    ) -> Optional[Approval]:
        """
        Get approval by ID with org validation.
        
        Args:
            approval_id: Approval ID
            org_id: Organization ID
            user: User requesting
            
        Returns:
            Approval if found and accessible
        """
        # Verify membership
        if not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        approval = await self.approval_repo.get_with_relations(approval_id)
        
        if not approval or approval.organization_id != org_id:
            return None
        
        return approval
    
    async def list_approvals(
        self,
        org_id: UUID,
        user: User,
        *,
        page: int = 1,
        page_size: int = 20,
        status: Optional[ApprovalStatus] = None,
        approval_type: Optional[ApprovalType] = None,
        urgency: Optional[ApprovalUrgency] = None,
        agent_id: Optional[UUID] = None,
        pending_only: bool = False,
    ) -> Tuple[Sequence[Approval], int]:
        """
        List approvals for an organization.
        
        Args:
            org_id: Organization ID
            user: User requesting
            + filtering options
            
        Returns:
            Tuple of (approvals, total count)
        """
        # Verify membership
        if not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        skip = (page - 1) * page_size
        
        approvals = await self.approval_repo.get_by_org(
            org_id,
            skip=skip,
            limit=page_size,
            status=status,
            approval_type=approval_type,
            urgency=urgency,
            agent_id=agent_id,
            pending_only=pending_only,
        )
        
        total = await self.approval_repo.count_by_org(
            org_id,
            status=status,
            approval_type=approval_type,
            urgency=urgency,
            agent_id=agent_id,
            pending_only=pending_only,
        )
        
        return approvals, total
    
    async def get_pending_for_task(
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
        return await self.approval_repo.get_by_task(task_id)
    
    # =========================================================================
    # APPROVAL RESOLUTION
    # =========================================================================
    
    async def approve(
        self,
        approval_id: UUID,
        org_id: UUID,
        user: User,
        note: Optional[str] = None,
    ) -> Approval:
        """
        Approve an approval request.
        
        Flow:
        1. Validate approval exists and is pending
        2. Mark as approved
        3. Resume task (change status back to RUNNING)
        4. (TODO) Notify agent to continue
        
        Args:
            approval_id: Approval ID
            org_id: Organization ID
            user: User approving
            note: Optional approval note
            
        Returns:
            Updated approval
            
        Raises:
            NotFoundException: If approval not found
            BadRequestException: If not pending
        """
        approval = await self.get_approval(approval_id, org_id, user)
        if not approval:
            raise NotFoundException(resource="Approval", resource_id=str(approval_id))
        
        if approval.status != ApprovalStatus.PENDING:
            raise BadRequestException(
                f"Approval is not pending. Current status: {approval.status}"
            )
        
        # Check if expired
        if approval.is_expired:
            await self.approval_repo.expire(approval_id)
            raise BadRequestException("Approval has expired")
        
        # Approve
        approved = await self.approval_repo.approve(approval_id, user.id, note)
        
        # Resume task
        task = await self.task_repo.get(approval.task_id)
        if task and task.status == TaskStatus.WAITING_APPROVAL:
            task.status = TaskStatus.RUNNING
            await self.task_repo.db.commit()
        
        logger.info(
            "approval_approved",
            approval_id=str(approval_id),
            task_id=str(approval.task_id),
            approved_by=str(user.id),
        )
        
        # TODO: Notify agent to resume execution
        
        return approved
    
    async def reject(
        self,
        approval_id: UUID,
        org_id: UUID,
        user: User,
        reason: str,
        note: Optional[str] = None,
    ) -> Approval:
        """
        Reject an approval request.
        
        Flow:
        1. Validate approval exists and is pending
        2. Mark as rejected
        3. Fail the task with rejection reason
        
        Args:
            approval_id: Approval ID
            org_id: Organization ID
            user: User rejecting
            reason: Rejection reason
            note: Optional additional note
            
        Returns:
            Updated approval
            
        Raises:
            NotFoundException: If approval not found
            BadRequestException: If not pending
        """
        approval = await self.get_approval(approval_id, org_id, user)
        if not approval:
            raise NotFoundException(resource="Approval", resource_id=str(approval_id))
        
        if approval.status != ApprovalStatus.PENDING:
            raise BadRequestException(
                f"Approval is not pending. Current status: {approval.status}"
            )
        
        # Reject
        rejected = await self.approval_repo.reject(approval_id, user.id, reason, note)
        
        # Fail task
        await self.task_repo.fail_task(
            approval.task_id,
            error_message=f"Approval rejected: {reason}",
            error_details={
                "rejection_reason": reason,
                "rejected_by": str(user.id),
                "approval_id": str(approval_id),
            },
        )
        
        logger.info(
            "approval_rejected",
            approval_id=str(approval_id),
            task_id=str(approval.task_id),
            rejected_by=str(user.id),
            reason=reason,
        )
        
        return rejected
    
    # =========================================================================
    # EXPIRY HANDLING
    # =========================================================================
    
    async def expire_overdue(self) -> int:
        """
        Expire all overdue approvals and fail their tasks.
        
        This should be called periodically (e.g., by a background worker).
        
        Returns:
            Number of approvals expired
        """
        # Get expired approvals first (to fail their tasks)
        expired_approvals = await self.approval_repo.get_expired_approvals()
        
        for approval in expired_approvals:
            # Expire the approval
            await self.approval_repo.expire(approval.id)
            
            # Fail the task
            await self.task_repo.fail_task(
                approval.task_id,
                error_message="Approval request expired",
                error_details={
                    "approval_id": str(approval.id),
                    "expired_at": approval.expires_at.isoformat() if approval.expires_at else None,
                },
            )
            
            logger.info(
                "approval_expired",
                approval_id=str(approval.id),
                task_id=str(approval.task_id),
            )
        
        return len(expired_approvals)
    
    # =========================================================================
    # CANCELLATION
    # =========================================================================
    
    async def cancel_for_task(
        self,
        task_id: UUID,
    ) -> Optional[Approval]:
        """
        Cancel the pending approval for a task.
        
        Called when a task is cancelled.
        
        Args:
            task_id: Task ID
            
        Returns:
            Cancelled approval if exists
        """
        approval = await self.approval_repo.get_by_task(task_id)
        if not approval:
            return None
        
        cancelled = await self.approval_repo.cancel(approval.id)
        
        if cancelled:
            logger.info(
                "approval_cancelled",
                approval_id=str(approval.id),
                task_id=str(task_id),
            )
        
        return cancelled
    
    # =========================================================================
    # STATISTICS
    # =========================================================================
    
    async def get_stats(
        self,
        org_id: UUID,
        user: User,
    ) -> dict:
        """
        Get approval statistics for an organization.
        
        Args:
            org_id: Organization ID
            user: User requesting
            
        Returns:
            Statistics dictionary
        """
        # Verify membership
        if not user.is_superuser:
            is_member = await self.membership_repo.exists_for_user_and_org(user.id, org_id)
            if not is_member:
                raise ForbiddenException("Not a member of this organization")
        
        return await self.approval_repo.get_stats(org_id)
    
    async def get_pending_count(
        self,
        org_id: UUID,
    ) -> int:
        """
        Get count of pending approvals.
        
        Args:
            org_id: Organization ID
            
        Returns:
            Number of pending approvals
        """
        return await self.approval_repo.get_pending_count(org_id)
