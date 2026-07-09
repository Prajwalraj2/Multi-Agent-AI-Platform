"""
Base Agent Class - Foundation for all AI agents.

WHAT:
    Abstract base class that all agent types inherit from.
    Defines the common structure and builds the LangGraph.

WHY:
    - Consistency: All agents follow the same execution pattern
    - Reusability: Common logic (memory, tools, graph) shared
    - Extensibility: Subclasses only override what's unique
    - Testability: Standard interface for testing

WHAT IT DOES:
    - Builds the LangGraph state machine
    - Manages LLM client (OpenAI)
    - Handles tool registration
    - Provides execution method that runs the graph
"""

from abc import ABC, abstractmethod
from typing import Optional, Any
from uuid import UUID
import structlog

from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from src.config.settings import get_settings
from src.agents.state import AgentState, ExecutionStatus, create_initial_state

logger = structlog.get_logger()
settings = get_settings()


class BaseAgent(ABC):
    """
    Abstract base class for all AI agents.
    
    Each agent type (Developer, Content, CEO, etc.) inherits
    from this class and implements:
    - get_system_prompt(): Agent's personality/instructions
    - get_available_tools(): Tools this agent can use
    
    The base class handles:
    - LLM client creation
    - Graph building with standard nodes
    - Execution with checkpointing
    """
    
    def __init__(
        self,
        agent_id: str,
        name: str,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ):
        """
        Initialize the agent.
        
        Args:
            agent_id: Unique agent identifier
            name: Human-readable agent name
            model: LLM model to use (default from settings)
            temperature: LLM temperature (default from settings)
            max_tokens: Max tokens per response (default from settings)
        """
        self.agent_id = agent_id
        self.name = name
        
        # LLM configuration
        self.model = model or settings.default_llm_model
        self.temperature = temperature or settings.agent_llm_temperature
        self.max_tokens = max_tokens or settings.agent_llm_max_tokens
        
        # Initialize LLM client
        self._llm = self._create_llm()
        
        # Tool registry (populated by subclass)
        self._tools: dict[str, Any] = {}
        
        # The compiled graph (built on first use)
        self._graph = None
        
        logger.info(
            "Agent initialized",
            agent_id=agent_id,
            name=name,
            model=self.model,
        )
    
    def _create_llm(self) -> ChatOpenAI:
        """
        Create the LLM client with tool-calling capability.
        
        Returns:
            ChatOpenAI instance configured for this agent
        """
        return ChatOpenAI(
            api_key=settings.openai_api_key,
            model=self.model,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )
    
    @property
    def llm(self) -> ChatOpenAI:
        """Get the LLM client."""
        return self._llm
    
    @abstractmethod
    def get_system_prompt(self) -> str:
        """
        Return the system prompt for this agent.
        
        This defines the agent's personality, role, and
        instructions. Subclasses must implement this.
        
        Returns:
            System prompt string
        """
        pass
    
    @abstractmethod
    def get_available_tools(self) -> list[Any]:
        """
        Return the tools available to this agent.
        
        Each tool should be a callable decorated with
        @tool or a LangChain Tool object.
        
        Returns:
            List of tool objects/functions
        """
        pass
    
    def register_tools(self, tools: dict[str, Any]) -> None:
        """
        Register tools for this agent.
        
        Args:
            tools: Dict mapping tool name to tool function
        """
        self._tools = tools
        logger.debug("Tools registered", agent_id=self.agent_id, tools=list(tools.keys()))
    
    def build_graph(self) -> StateGraph:
        """
        Build the LangGraph for this agent.
        
        Standard graph structure:
            init -> reasoning -> should_use_tools? 
                 -> (yes) -> execute_tools -> reasoning
                 -> (no) -> should_request_approval?
                 -> (yes) -> request_approval -> WAIT
                 -> (no) -> output -> END
        
        Returns:
            Compiled StateGraph
        """
        from src.agents.nodes import (
            reasoning_node,
            tool_execution_node,
            output_node,
            approval_request_node,
        )
        
        graph = StateGraph(AgentState)
        
        # Register nodes
        graph.add_node("reasoning", reasoning_node(self))
        graph.add_node("execute_tools", tool_execution_node(self))
        graph.add_node("output", output_node(self))
        graph.add_node("request_approval", approval_request_node(self))
        
        # Define edges
        graph.set_entry_point("reasoning")
        
        # Conditional routing from reasoning
        graph.add_conditional_edges(
            "reasoning",
            self._route_from_reasoning,
            {
                "execute_tools": "execute_tools",
                "request_approval": "request_approval",
                "output": "output",
                "end": END,
            },
        )
        
        # After tools, go back to reasoning
        graph.add_edge("execute_tools", "reasoning")
        
        # Approval ends graph (will resume later)
        graph.add_edge("request_approval", END)
        
        # Output ends graph
        graph.add_edge("output", END)
        
        return graph
    
    def _route_from_reasoning(self, state: AgentState) -> str:
        """
        Route from reasoning node based on state.
        
        Decision logic:
        1. If there are tool calls pending -> execute_tools
        2. If needs approval -> request_approval  
        3. If max iterations or error -> end
        4. If completed -> output
        
        Args:
            state: Current agent state
            
        Returns:
            Next node name
        """
        # Check iteration limit
        if state.get("iteration", 0) >= state.get("max_iterations", 15):
            logger.warning(
                "Agent hit max iterations",
                agent_id=self.agent_id,
                iterations=state.get("iteration"),
            )
            return "output"
        
        # Check for errors
        if state.get("error"):
            return "end"
        
        # Check for tool calls
        if state.get("tool_calls") and len(state["tool_calls"]) > 0:
            return "execute_tools"
        
        # Check for approval needed
        if state.get("needs_approval"):
            return "request_approval"
        
        # Check status
        if state.get("status") == ExecutionStatus.COMPLETED:
            return "output"
        
        # Default to output
        return "output"
    
    def get_compiled_graph(self, checkpointer=None):
        """
        Get the compiled graph, creating if needed.
        
        Args:
            checkpointer: Optional checkpoint saver for persistence
            
        Returns:
            Compiled LangGraph
        """
        graph = self.build_graph()
        return graph.compile(checkpointer=checkpointer)
    
    async def run(
        self,
        task_id: str,
        org_id: str,
        task_input: dict[str, Any],
        task_type: str = "manual",
        checkpointer=None,
        thread_id: Optional[str] = None,
    ) -> AgentState:
        """
        Execute the agent for a given task.
        
        Args:
            task_id: Task being executed
            org_id: Organization context
            task_input: Task input data
            task_type: How task was triggered
            checkpointer: Checkpoint saver for persistence
            thread_id: Thread ID for resuming (optional)
            
        Returns:
            Final AgentState after execution
        """
        logger.info(
            "Agent starting task",
            agent_id=self.agent_id,
            task_id=task_id,
            org_id=org_id,
        )
        
        # Create initial state
        initial_state = create_initial_state(
            agent_id=self.agent_id,
            task_id=task_id,
            org_id=org_id,
            task_input=task_input,
            task_type=task_type,
            max_iterations=settings.agent_max_iterations,
        )
        
        # Get compiled graph
        compiled = self.get_compiled_graph(checkpointer=checkpointer)
        
        # Configuration for the run
        config = {
            "configurable": {
                "thread_id": thread_id or task_id,
            }
        }
        
        # Execute the graph
        try:
            final_state = await compiled.ainvoke(initial_state, config)
            
            logger.info(
                "Agent completed task",
                agent_id=self.agent_id,
                task_id=task_id,
                status=final_state.get("status"),
            )
            
            return final_state
            
        except Exception as e:
            logger.error(
                "Agent execution failed",
                agent_id=self.agent_id,
                task_id=task_id,
                error=str(e),
            )
            raise
    
    async def resume(
        self,
        task_id: str,
        approval_response: Optional[dict] = None,
        checkpointer=None,
    ) -> AgentState:
        """
        Resume agent execution after pause (e.g., after approval).
        
        Args:
            task_id: Task to resume
            approval_response: User's approval decision (if any)
            checkpointer: Checkpoint saver for persistence
            
        Returns:
            Final AgentState after resumption
        """
        logger.info(
            "Agent resuming task",
            agent_id=self.agent_id,
            task_id=task_id,
        )
        
        compiled = self.get_compiled_graph(checkpointer=checkpointer)
        
        config = {
            "configurable": {
                "thread_id": task_id,
            }
        }
        
        # Get the current state
        state = await compiled.aget_state(config)
        
        if state is None:
            raise ValueError(f"No state found for task {task_id}")
        
        # Update state with approval response if provided
        updates = {}
        if approval_response:
            updates["approval_response"] = approval_response
            updates["needs_approval"] = False
            updates["status"] = ExecutionStatus.RUNNING
        
        # Continue execution
        final_state = await compiled.ainvoke(
            updates if updates else None,
            config,
        )
        
        return final_state
