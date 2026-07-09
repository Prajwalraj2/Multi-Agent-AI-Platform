"""
Approval Tools - Human-in-the-Loop functionality.

WHAT:
    Tools for requesting human approval before taking
    sensitive or irreversible actions.

WHY:
    - Safety: Prevent unwanted actions
    - Compliance: Ensure human oversight
    - Trust: Users maintain control

WHAT IT DOES:
    - request_human_approval: Pause and ask for approval
    - check_approval_status: Check if approval was given
"""

from typing import Optional, Any
import structlog
from langchain_core.tools import tool

from src.agents.tools.registry import register_tool, ToolCategory

logger = structlog.get_logger()


@tool
@register_tool(category=ToolCategory.APPROVAL)
def request_human_approval(
    action_type: str,
    title: str,
    description: str,
    data: dict[str, Any],
    urgency: str = "medium",
    options: Optional[list[str]] = None,
) -> str:
    """
    Request human approval before proceeding with a sensitive action.
    
    Use this tool when you need human verification before:
    - Publishing content
    - Sending communications
    - Making financial decisions
    - Deleting or modifying data
    - Any irreversible action
    
    The agent will PAUSE after calling this tool and wait
    for the human to respond.
    
    Args:
        action_type: Category of action (e.g., "content_publish", "code_merge")
        title: Short, clear title for the approval request
        description: Detailed explanation of what will happen if approved
        data: The actual data/content to be approved (will be shown to user)
        urgency: How urgent is this? ("low", "medium", "high", "critical")
        options: Custom response options (default: ["approve", "reject", "modify"])
        
    Returns:
        Approval request confirmation message
    """
    logger.info(
        "Human approval requested",
        action_type=action_type,
        title=title,
        urgency=urgency,
    )
    
    # Format the approval request
    # This will be parsed by the reasoning node to trigger approval flow
    return f"""[APPROVAL_REQUIRED]
type: {action_type}
title: {title}
description: {description}
urgency: {urgency}
options: {','.join(options or ['approve', 'reject', 'modify'])}
data: {str(data)[:1000]}
[/APPROVAL_REQUIRED]

I need your approval before proceeding with this action. The system will pause here and wait for your response."""


@tool
@register_tool(category=ToolCategory.APPROVAL)
def format_approval_summary(
    action: str,
    key_points: list[str],
    risks: list[str],
    recommendation: str,
) -> str:
    """
    Format a summary to help the human make an approval decision.
    
    Use this before request_human_approval to structure the
    information in a clear, decision-friendly format.
    
    Args:
        action: What action will be taken
        key_points: List of key points about the action
        risks: Potential risks to consider
        recommendation: Your recommendation (approve/reject and why)
        
    Returns:
        Formatted summary for decision-making
    """
    key_points_text = "\n".join(f"  • {point}" for point in key_points)
    risks_text = "\n".join(f"  ⚠️ {risk}" for risk in risks)
    
    return f"""
📋 APPROVAL SUMMARY

ACTION: {action}

KEY POINTS:
{key_points_text}

POTENTIAL RISKS:
{risks_text}

💡 RECOMMENDATION: {recommendation}
"""
