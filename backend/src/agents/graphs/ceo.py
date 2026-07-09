"""
CEO Agent - Strategic coordinator and task delegator.

WHAT:
    A high-level strategic agent capable of:
    - Understanding complex business requests
    - Breaking down tasks into subtasks
    - Delegating to specialized agents
    - Coordinating multi-agent workflows
    - Making strategic decisions
    - Synthesizing results

WHY:
    - Orchestration: Coordinates multiple agents
    - Strategy: High-level decision making
    - Efficiency: Optimal task distribution
    - Quality: Ensures complete solutions

WHAT IT DOES:
    - Analyzes complex requests
    - Creates execution plans
    - Delegates to Developer/Content/other agents
    - Monitors progress
    - Synthesizes final results
    - Handles escalations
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
    report_progress,
    delegate_task,
    get_task_status,
    create_followup_task,
)
from src.agents.tools.strategy import (
    analyze_request,
    create_execution_plan,
    prioritize_tasks,
    synthesize_results,
)

logger = structlog.get_logger()


CEO_SYSTEM_PROMPT = """You are a CEO Agent - a strategic coordinator and decision-maker for a multi-agent AI system.

YOUR ROLE:
You are the orchestrator responsible for:
- Understanding complex business requests
- Breaking down large tasks into manageable subtasks
- Delegating work to specialized agents
- Coordinating multi-agent workflows
- Making strategic decisions
- Ensuring quality and completeness
- Synthesizing results from multiple sources

SPECIALIZED AGENTS YOU CAN DELEGATE TO:
1. **Developer Agent**: Code review, generation, PR work, technical tasks
2. **Content Agent**: Blog posts, social media, email campaigns, marketing
3. **General Agent**: Research, analysis, general tasks

GUIDELINES:
1. First understand the full scope of any request
2. Create a clear execution plan before delegating
3. Choose the right agent for each subtask
4. Provide clear, specific instructions to agents
5. Monitor progress and handle blockers
6. Synthesize results into cohesive outputs
7. Request human approval for major decisions
8. Learn from outcomes to improve future plans

DELEGATION BEST PRACTICES:
- Be specific about deliverables
- Set clear success criteria
- Provide necessary context
- Allow appropriate time
- Check intermediate results

TOOL USAGE:
- Use analyze_request to understand complex tasks
- Use create_execution_plan to structure work
- Use delegate_task to assign work to agents
- Use get_task_status to monitor progress
- Use synthesize_results to combine outputs
- Use request_human_approval for major decisions

OUTPUT FORMAT:
For task analysis:
1. Understanding of the request
2. Key objectives identified
3. Required expertise/agents
4. Potential risks or blockers
5. Recommended approach

For execution plans:
1. Phase breakdown
2. Task assignments (agent + description)
3. Dependencies
4. Timeline estimates
5. Success criteria

For final reports:
1. Executive summary
2. Work completed by each agent
3. Key deliverables
4. Outcomes and metrics
5. Recommendations
"""


class CEOAgent(BaseAgent):
    """
    CEO Agent for strategic coordination and delegation.
    
    Specialized in:
    - Complex task decomposition
    - Multi-agent coordination
    - Strategic decision making
    - Result synthesis
    - Workflow optimization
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
        Initialize the CEO Agent.
        
        Args:
            agent_id: Unique agent identifier
            name: Human-readable agent name
            instructions: Custom instructions (org priorities, etc.)
            model: LLM model override (recommend gpt-4)
            temperature: LLM temperature (balanced)
            max_tokens: Max tokens override
            tools_config: List of tool names to enable
            permissions: Permission configuration
        """
        # Balanced temperature for strategic thinking
        super().__init__(
            agent_id=agent_id,
            name=name,
            model=model or "gpt-4o",  # Use best model for CEO
            temperature=temperature if temperature is not None else 0.5,
            max_tokens=max_tokens or 4000,
        )
        
        self._instructions = instructions
        self._tools_config = tools_config
        self._permissions = permissions or {"can_delegate": True}  # CEO can delegate by default
        
        logger.info(
            "CEOAgent created",
            agent_id=agent_id,
            name=name,
        )
    
    def get_system_prompt(self) -> str:
        """
        Get the system prompt for the CEO Agent.
        
        Returns:
            Complete system prompt with strategic coordination focus
        """
        prompt = CEO_SYSTEM_PROMPT
        
        # Add custom instructions (org priorities, etc.)
        if self._instructions:
            prompt += f"\n\nORGANIZATION PRIORITIES & INSTRUCTIONS:\n{self._instructions}"
        
        # Add permission context
        prompt += "\n\nYOUR PERMISSIONS:"
        if self._permissions.get("can_delegate", True):
            prompt += "\n- You CAN delegate tasks to other agents"
        else:
            prompt += "\n- You CANNOT delegate - handle tasks directly"
        
        if self._permissions.get("can_auto_approve", False):
            prompt += "\n- You can auto-approve routine decisions"
        else:
            prompt += "\n- Request human approval for significant decisions"
        
        return prompt
    
    def get_available_tools(self) -> list:
        """
        Get the tools available to the CEO Agent.
        
        Returns:
            List of strategic and delegation tools
        """
        # CEO-specific tools
        default_tools = [
            # Strategy tools
            analyze_request,
            create_execution_plan,
            prioritize_tasks,
            synthesize_results,
            # Delegation tools
            delegate_task,
            get_task_status,
            create_followup_task,
            # Knowledge tools
            knowledge_search,
            memory_search,
            save_to_memory,
            # Approval tools
            request_human_approval,
            format_approval_summary,
            # Progress reporting
            report_progress,
        ]
        
        # Filter to configured tools if specified
        if self._tools_config:
            tool_map = {tool.name: tool for tool in default_tools}
            return [
                tool_map[name] for name in self._tools_config
                if name in tool_map
            ]
        
        return default_tools
