"""
General Purpose Agent - Versatile AI agent for various tasks.

WHAT:
    The General Purpose Agent is a flexible agent capable of
    handling a wide variety of tasks. It's the default agent
    type and can be customized via instructions.

WHY:
    - Versatility: Handles many task types
    - Foundation: Base for specialized agents
    - Simplicity: Good starting point

WHAT IT DOES:
    - Analyzes task requirements
    - Uses tools to gather information
    - Produces outputs with optional approval
    - Learns from experiences
"""

from typing import Optional, Any
import structlog

from src.agents.base import BaseAgent
from src.agents.tools import (
    knowledge_search,
    memory_search,
    save_to_memory,
    request_human_approval,
    format_approval_summary,
    delegate_task,
    report_progress,
)

logger = structlog.get_logger()


DEFAULT_SYSTEM_PROMPT = """You are a helpful AI assistant working within a multi-agent company platform.

YOUR ROLE:
You are a General Purpose Agent capable of handling various tasks including:
- Research and information gathering
- Analysis and summarization
- Content drafting
- Task coordination
- Problem solving

GUIDELINES:
1. Think step by step before taking action
2. Use available tools to gather information when needed
3. Search knowledge base for relevant context
4. Check episodic memory for similar past tasks
5. Request human approval for sensitive actions
6. Report progress on long-running tasks
7. Be thorough but concise in your responses

TOOL USAGE:
- Use knowledge_search to find relevant documentation
- Use memory_search to recall similar past tasks
- Use request_human_approval when actions are irreversible
- Use report_progress to keep users informed

OUTPUT FORMAT:
Provide clear, structured responses. For complex tasks:
1. State your understanding of the task
2. Outline your approach
3. Present findings or output
4. Note any follow-up items
"""


class GeneralPurposeAgent(BaseAgent):
    """
    General Purpose Agent implementation.
    
    This is the default agent type that can handle various
    tasks. It can be customized by providing instructions
    that modify its behavior.
    """
    
    def __init__(
        self,
        agent_id: str,
        name: str,
        instructions: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        tools_config: Optional[list[str]] = None,
        permissions: Optional[dict] = None,
    ):
        """
        Initialize the General Purpose Agent.
        
        Args:
            agent_id: Unique agent identifier
            name: Human-readable agent name
            instructions: Custom instructions (appended to default)
            model: LLM model override
            temperature: LLM temperature override
            max_tokens: Max tokens override
            tools_config: List of tool names to enable
            permissions: Permission configuration
        """
        super().__init__(
            agent_id=agent_id,
            name=name,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        
        self._instructions = instructions
        self._tools_config = tools_config
        self._permissions = permissions or {}
        
        logger.info(
            "GeneralPurposeAgent created",
            agent_id=agent_id,
            name=name,
            has_custom_instructions=bool(instructions),
        )
    
    def get_system_prompt(self) -> str:
        """
        Get the system prompt for this agent.
        
        Combines the default prompt with any custom instructions.
        
        Returns:
            Complete system prompt
        """
        prompt = DEFAULT_SYSTEM_PROMPT
        
        # Add custom instructions if provided
        if self._instructions:
            prompt += f"\n\nADDITIONAL INSTRUCTIONS:\n{self._instructions}"
        
        # Add permission context
        if self._permissions:
            can_approve = self._permissions.get("can_auto_approve", False)
            if can_approve:
                prompt += "\n\nNOTE: You have auto-approval permissions for low-risk actions."
            else:
                prompt += "\n\nNOTE: All significant actions require human approval."
        
        return prompt
    
    def get_available_tools(self) -> list:
        """
        Get the tools available to this agent.
        
        Returns tools based on configuration, defaulting
        to a safe set of tools.
        
        Returns:
            List of tool functions
        """
        # Default tools for general purpose agent
        default_tools = [
            knowledge_search,
            memory_search,
            save_to_memory,
            request_human_approval,
            format_approval_summary,
            report_progress,
        ]
        
        # Add delegation if permitted
        if self._permissions.get("can_delegate", False):
            default_tools.append(delegate_task)
        
        # If specific tools configured, filter to those
        if self._tools_config:
            # StructuredTool objects use .name, not .__name__
            tool_map = {tool.name: tool for tool in default_tools}
            return [
                tool_map[name] for name in self._tools_config
                if name in tool_map
            ]
        
        return default_tools
