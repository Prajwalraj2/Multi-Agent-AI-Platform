"""
Task Tools - Task management and delegation.

WHAT:
    Tools for managing tasks and delegating work
    to other agents.

WHY:
    - Collaboration: Agents can work together
    - Specialization: Use the right agent for the job
    - Tracking: Keep tasks organized

WHAT IT DOES:
    - delegate_task: Create a subtask for another agent
    - get_task_status: Check status of delegated tasks
    - create_followup: Create a follow-up task
"""

from typing import Optional, Any
import structlog
from langchain_core.tools import tool

from src.agents.tools.registry import register_tool, ToolCategory

logger = structlog.get_logger()


@tool
@register_tool(category=ToolCategory.DELEGATION)
async def delegate_task(
    agent_type: str,
    title: str,
    description: str,
    input_data: Optional[dict[str, Any]] = None,
    priority: str = "medium",
) -> str:
    """
    Delegate a subtask to another specialized agent.
    
    Use this when a task requires expertise from a different
    agent type (e.g., a content agent needs code review from
    a developer agent).
    
    Available agent types:
    - general: General-purpose tasks
    - developer: Code and technical tasks
    - content: Content creation and marketing
    - ceo: Business decisions and coordination
    
    Args:
        agent_type: Type of agent to handle the task
        title: Brief title for the subtask
        description: Detailed description of what needs to be done
        input_data: Any data the delegated agent needs
        priority: Task priority ("low", "medium", "high", "critical")
        
    Returns:
        Confirmation with subtask ID to track status
    """
    logger.info(
        "Task delegation requested",
        agent_type=agent_type,
        title=title,
        priority=priority,
    )
    
    # Note: In production, this would create a real task via TaskService
    # For now, return a structured response that the orchestrator will handle
    return f"""DELEGATE_TASK:
agent_type: {agent_type}
title: {title}
description: {description}
input_data: {input_data or {}}
priority: {priority}

Task delegation request registered. The appropriate agent will handle this subtask."""


@tool
@register_tool(category=ToolCategory.TASK)
async def get_task_status(task_id: str) -> str:
    """
    Check the status of a delegated subtask.
    
    Use this to monitor progress of tasks you've delegated
    to other agents.
    
    Args:
        task_id: The ID of the task to check
        
    Returns:
        Current status and any available results
    """
    # Note: Would query TaskRepository in production
    logger.debug("Task status check", task_id=task_id)
    
    return f"Task {task_id}: Status check would be performed here in production."


@tool
@register_tool(category=ToolCategory.TASK)
def create_followup_task(
    title: str,
    description: str,
    scheduled_for: Optional[str] = None,
    priority: str = "medium",
) -> str:
    """
    Create a follow-up task for later execution.
    
    Use this when you identify work that should be done
    but not immediately (e.g., "check results in 24 hours").
    
    Args:
        title: Brief title for the follow-up task
        description: What needs to be done in the follow-up
        scheduled_for: When to run (ISO format, optional)
        priority: Task priority
        
    Returns:
        Confirmation of follow-up task creation
    """
    logger.info(
        "Follow-up task requested",
        title=title,
        scheduled_for=scheduled_for,
    )
    
    return f"""FOLLOWUP_TASK:
title: {title}
description: {description}
scheduled_for: {scheduled_for or 'as soon as possible'}
priority: {priority}

Follow-up task will be created and scheduled."""


@tool
@register_tool(category=ToolCategory.TASK)
def report_progress(
    status: str,
    message: str,
    percentage: Optional[int] = None,
    details: Optional[dict] = None,
) -> str:
    """
    Report progress on the current task.
    
    Use this to keep the user informed about long-running
    tasks. Updates will be shown in the task logs.
    
    Args:
        status: Current status (e.g., "working", "halfway", "almost_done")
        message: Human-readable progress message
        percentage: Optional completion percentage (0-100)
        details: Optional additional details
        
    Returns:
        Confirmation that progress was reported
    """
    logger.info(
        "Progress reported",
        status=status,
        message=message,
        percentage=percentage,
    )
    
    return f"Progress reported: {message}"
