"""
AI Agents Package.

WHAT:
    Complete AI agent system built on LangGraph,
    providing autonomous task execution with
    human-in-the-loop oversight.

WHY:
    - Autonomous Work: Agents handle complex tasks
    - Safety: Human approval for sensitive actions
    - Learning: Agents improve from experience
    - Coordination: Multi-agent collaboration

PACKAGE STRUCTURE:
    - state.py: AgentState and related types
    - base.py: BaseAgent abstract class
    - nodes.py: LangGraph node functions
    - orchestrator.py: Agent execution coordinator
    - tools/: Tool implementations
    - memory/: Memory management
    - graphs/: Specific agent implementations
    - prompts/: System prompts (templates)

USAGE:
    from src.agents import AgentOrchestrator
    
    orchestrator = AgentOrchestrator(db)
    result = await orchestrator.run_task(...)
"""

from src.agents.state import (
    AgentState,
    ExecutionStatus,
    ToolCall,
    ToolResult,
    ApprovalRequest,
    ApprovalResponse,
    create_initial_state,
    state_to_dict,
)

from src.agents.base import BaseAgent

from src.agents.orchestrator import (
    AgentOrchestrator,
    get_orchestrator,
)

from src.agents.graphs import (
    GeneralPurposeAgent,
    DeveloperAgent,
    ContentAgent,
    CEOAgent,
)

from src.agents.memory import MemoryManager, get_memory_manager

from src.agents.tools import (
    ToolRegistry,
    ToolCategory,
    tool_registry,
)

__all__ = [
    # State
    "AgentState",
    "ExecutionStatus",
    "ToolCall",
    "ToolResult",
    "ApprovalRequest",
    "ApprovalResponse",
    "create_initial_state",
    "state_to_dict",
    
    # Base
    "BaseAgent",
    
    # Orchestrator
    "AgentOrchestrator",
    "get_orchestrator",
    
    # Agents
    "GeneralPurposeAgent",
    "DeveloperAgent",
    "ContentAgent",
    "CEOAgent",
    
    # Memory
    "MemoryManager",
    "get_memory_manager",
    
    # Tools
    "ToolRegistry",
    "ToolCategory",
    "tool_registry",
]
