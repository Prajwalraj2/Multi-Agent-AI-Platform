"""
Agent State Definition - Core data structure for LangGraph agents.

WHAT:
    TypedDict definitions for agent state that flows through
    the LangGraph state machine. This is the "memory" of the
    agent during a single task execution.

WHY:
    - Type Safety: Strong typing for state transitions
    - Predictability: Consistent state structure across all agents
    - Debugging: Clear visibility into agent state at any point
    - Checkpointing: Serializable state for pause/resume

WHAT IT DOES:
    - AgentState: Main state passed between graph nodes
    - ToolCall/ToolResult: Tool execution tracking
    - ApprovalRequest: Human-in-the-loop data
    - State creation helpers
"""

from typing import TypedDict, Annotated, Sequence, Any, Optional
from datetime import datetime
from enum import Enum

from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class ExecutionStatus(str, Enum):
    """Status of agent execution."""
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"


class ToolCall(TypedDict):
    """
    Tool call request from the LLM.
    
    When the LLM decides to use a tool, it returns
    one or more ToolCall objects.
    """
    id: str                    # Unique ID for this call
    name: str                  # Tool name (e.g., "knowledge_search")
    arguments: dict[str, Any]  # Arguments to pass to the tool


class ToolResult(TypedDict):
    """
    Result from executing a tool.
    
    After a tool executes, the result is stored here
    and added to the conversation for the LLM to see.
    """
    tool_call_id: str          # Links back to ToolCall.id
    name: str                  # Tool name
    result: Any                # Tool output
    error: Optional[str]       # Error message if failed


class ApprovalRequest(TypedDict):
    """
    Human approval request data.
    
    When an agent needs human approval, it creates this
    request which is saved and shown to the user.
    """
    type: str                  # e.g., "content_publish", "code_merge"
    title: str                 # Short title for the approval
    description: str           # What needs to be approved
    data: dict[str, Any]       # The actual data to approve
    options: list[str]         # Usually ["approve", "reject", "modify"]
    urgency: str               # "low", "medium", "high", "critical"


class ApprovalResponse(TypedDict):
    """Response after human reviews an approval request."""
    approved: bool
    decision: str              # "approve", "reject", "modify"
    feedback: Optional[str]    # User's feedback/comments
    modified_data: Optional[dict]  # If user modified the data


class AgentState(TypedDict):
    """
    Complete agent state for LangGraph execution.
    
    This state flows through all nodes in the graph.
    The `messages` field uses a reducer that appends
    new messages rather than replacing.
    
    Sections:
    - Identity: Who is this agent and what task
    - Messages: LLM conversation history
    - Execution: Current status and iteration tracking
    - Tools: Tool calls and results
    - Context: Product info, documents for RAG
    - Output: Intermediate and final results
    - Approval: Human-in-the-loop state
    - Error: Error tracking for recovery
    - Metadata: Timing and checkpoint info
    """
    
    # =========================================================================
    # Identity
    # =========================================================================
    agent_id: str              # Agent configuration ID
    task_id: str               # Task being executed
    org_id: str                # Organization context
    
    # =========================================================================
    # Messages (LLM conversation)
    # =========================================================================
    messages: Annotated[Sequence[BaseMessage], add_messages]
    
    # =========================================================================
    # Task Info
    # =========================================================================
    task_input: dict[str, Any]  # Input data from the task
    task_type: str              # e.g., "manual", "scheduled", "delegated"
    
    # =========================================================================
    # Execution State
    # =========================================================================
    status: ExecutionStatus
    current_step: str          # Name of current graph node
    iteration: int             # Current iteration count
    max_iterations: int        # Maximum allowed iterations
    
    # =========================================================================
    # Tool Execution
    # =========================================================================
    tool_calls: list[ToolCall]      # Pending tool calls from LLM
    tool_results: list[ToolResult]  # Results from executed tools
    
    # =========================================================================
    # Context (for RAG and product awareness)
    # =========================================================================
    product_context: dict[str, Any]   # Product info if relevant
    relevant_documents: list[dict]    # RAG search results
    similar_tasks: list[dict]         # Past similar tasks (episodic memory)
    
    # =========================================================================
    # Output
    # =========================================================================
    intermediate_outputs: list[dict]  # Step-by-step outputs (plans, drafts)
    final_output: Optional[dict]      # Final task result
    
    # =========================================================================
    # Human-in-the-Loop
    # =========================================================================
    needs_approval: bool
    approval_request: Optional[ApprovalRequest]
    approval_response: Optional[ApprovalResponse]
    
    # =========================================================================
    # Error Handling
    # =========================================================================
    error: Optional[str]       # Error message if any
    error_count: int           # Count of errors (for retry logic)
    
    # =========================================================================
    # Metadata
    # =========================================================================
    started_at: Optional[str]     # ISO timestamp
    completed_at: Optional[str]   # ISO timestamp
    tokens_used: int              # LLM tokens consumed
    


def create_initial_state(
    agent_id: str,
    task_id: str,
    org_id: str,
    task_input: dict[str, Any],
    task_type: str = "manual",
    max_iterations: int = 15,
) -> AgentState:
    """
    Create initial agent state for a new task execution.
    
    Args:
        agent_id: Agent configuration ID
        task_id: Task ID being executed
        org_id: Organization ID
        task_input: Task input data (description, parameters, etc.)
        task_type: How task was triggered
        max_iterations: Maximum iterations before timeout
        
    Returns:
        Initialized AgentState
    """
    return AgentState(
        # Identity
        agent_id=agent_id,
        task_id=task_id,
        org_id=org_id,
        
        # Messages (starts empty, will be populated)
        messages=[],
        
        # Task
        task_input=task_input,
        task_type=task_type,
        
        # Execution
        status=ExecutionStatus.RUNNING,
        current_step="init",
        iteration=0,
        max_iterations=max_iterations,
        
        # Tools
        tool_calls=[],
        tool_results=[],
        
        # Context
        product_context={},
        relevant_documents=[],
        similar_tasks=[],
        
        # Output
        intermediate_outputs=[],
        final_output=None,
        
        # Approval
        needs_approval=False,
        approval_request=None,
        approval_response=None,
        
        # Errors
        error=None,
        error_count=0,
        
        # Metadata
        started_at=datetime.utcnow().isoformat(),
        completed_at=None,
        tokens_used=0,
    )


def state_to_dict(state: AgentState) -> dict:
    """
    Convert AgentState to a plain dict for serialization.
    
    Useful for saving to database or logging.
    """
    return {
        "agent_id": state.get("agent_id"),
        "task_id": state.get("task_id"),
        "org_id": state.get("org_id"),
        "status": state.get("status", ExecutionStatus.RUNNING).value,
        "current_step": state.get("current_step"),
        "iteration": state.get("iteration", 0),
        "error": state.get("error"),
        "final_output": state.get("final_output"),
        "started_at": state.get("started_at"),
        "completed_at": state.get("completed_at"),
        "tokens_used": state.get("tokens_used", 0),
    }
