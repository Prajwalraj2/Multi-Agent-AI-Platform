# Multi-Agentic Company Platform
## Agent System Architecture - LangGraph Deep Dive

> **Purpose**: Complete specification of the AI Agent system built with LangGraph, including state management, tools, memory, and human-in-the-loop.

---

# Table of Contents

1. [Overview](#1-overview)
2. [LangGraph Fundamentals](#2-langgraph-fundamentals)
3. [Agent State Management](#3-agent-state-management)
4. [Core Agent Architecture](#4-core-agent-architecture)
5. [Tool System](#5-tool-system)
6. [Memory System](#6-memory-system)
7. [Human-in-the-Loop](#7-human-in-the-loop)
8. [Agent Orchestrator](#8-agent-orchestrator)
9. [Pre-built Agent Graphs](#9-pre-built-agent-graphs)
10. [Multi-Agent Coordination](#10-multi-agent-coordination)
11. [Error Handling & Recovery](#11-error-handling--recovery)
12. [Production Considerations](#12-production-considerations)

---

# 1. Overview

## Agent System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           AGENT SYSTEM OVERVIEW                              │
└─────────────────────────────────────────────────────────────────────────────┘

                              ┌─────────────────┐
                              │   TASK QUEUE    │
                              │   (Redis)       │
                              └────────┬────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           AGENT ORCHESTRATOR                                 │
│                                                                             │
│   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐      │
│   │   Agent     │  │    Task     │  │   State     │  │  Trigger    │      │
│   │  Registry   │  │   Router    │  │  Manager    │  │  Handler    │      │
│   └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘      │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           LANGGRAPH RUNTIME                                  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                        AGENT EXECUTOR                                │  │
│   │                                                                      │  │
│   │   ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐        │  │
│   │   │  Graph  │ ─→ │   LLM   │ ─→ │  Tool   │ ─→ │ Output  │        │  │
│   │   │  State  │    │  Node   │    │  Node   │    │  Node   │        │  │
│   │   └─────────┘    └─────────┘    └─────────┘    └─────────┘        │  │
│   │        │              │              │              │              │  │
│   │        └──────────────┴──────────────┴──────────────┘              │  │
│   │                              │                                      │  │
│   │                    ┌─────────┴─────────┐                           │  │
│   │                    │   CHECKPOINTER    │                           │  │
│   │                    │   (PostgreSQL)    │                           │  │
│   │                    └───────────────────┘                           │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐          │
│   │     TOOLS       │  │     MEMORY      │  │  HUMAN-IN-LOOP  │          │
│   │   (20+ tools)   │  │ (Short + Long)  │  │   (Approvals)   │          │
│   └─────────────────┘  └─────────────────┘  └─────────────────┘          │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                    ┌──────────────────┼──────────────────┐
                    ▼                  ▼                  ▼
            ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
            │  LLM APIs   │    │ Integrations│    │  Knowledge  │
            │ (OpenAI,    │    │  (GitHub,   │    │    Base     │
            │  Anthropic) │    │   Slack)    │    │  (Qdrant)   │
            └─────────────┘    └─────────────┘    └─────────────┘
```

## Key Concepts

| Concept | Description |
|---------|-------------|
| **Graph** | State machine defining agent behavior |
| **Node** | A function that processes and updates state |
| **Edge** | Connection between nodes (can be conditional) |
| **State** | The data passed between nodes |
| **Checkpointer** | Persists state for recovery and human-in-loop |
| **Tool** | External capability the agent can use |
| **Memory** | Short-term (context) and long-term (learned) |

---

# 2. LangGraph Fundamentals

## Basic Graph Structure

```python
# src/agents/graphs/base.py
from typing import TypedDict, Annotated, Literal, Sequence
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

# 1. Define State
class AgentState(TypedDict):
    """Base state for all agents."""
    messages: Annotated[Sequence[BaseMessage], add_messages]
    task_id: str
    task_input: dict
    current_step: str
    tool_calls: list[dict]
    tool_results: list[dict]
    final_output: dict | None
    error: str | None
    needs_approval: bool
    approval_data: dict | None


# 2. Define Nodes (Functions)
async def reasoning_node(state: AgentState) -> AgentState:
    """LLM reasoning step."""
    # Process messages, decide next action
    return {"current_step": "reasoning", ...}


async def tool_node(state: AgentState) -> AgentState:
    """Execute tool calls."""
    # Execute tools, return results
    return {"tool_results": results, ...}


async def output_node(state: AgentState) -> AgentState:
    """Generate final output."""
    return {"final_output": output, ...}


# 3. Define Conditional Edges
def should_continue(state: AgentState) -> Literal["tools", "output", "approval", "end"]:
    """Determine next step based on state."""
    if state.get("error"):
        return "end"
    if state.get("needs_approval"):
        return "approval"
    if state.get("tool_calls"):
        return "tools"
    return "output"


# 4. Build Graph
def build_base_graph() -> StateGraph:
    """Build the base agent graph."""
    graph = StateGraph(AgentState)
    
    # Add nodes
    graph.add_node("reason", reasoning_node)
    graph.add_node("tools", tool_node)
    graph.add_node("output", output_node)
    
    # Set entry point
    graph.set_entry_point("reason")
    
    # Add edges
    graph.add_conditional_edges(
        "reason",
        should_continue,
        {
            "tools": "tools",
            "output": "output",
            "approval": END,  # Pause for approval
            "end": END,
        }
    )
    graph.add_edge("tools", "reason")  # Loop back after tools
    graph.add_edge("output", END)
    
    return graph
```

## Graph Visualization

```
                    ┌─────────────────────────────────────────┐
                    │              AGENT GRAPH                │
                    └─────────────────────────────────────────┘

                              ┌─────────┐
                              │  START  │
                              └────┬────┘
                                   │
                                   ▼
                           ┌──────────────┐
                      ┌───→│   REASON     │←──────────────┐
                      │    │  (LLM Call)  │               │
                      │    └──────┬───────┘               │
                      │           │                       │
                      │           ▼                       │
                      │    ┌──────────────┐               │
                      │    │  SHOULD      │               │
                      │    │  CONTINUE?   │               │
                      │    └──────┬───────┘               │
                      │           │                       │
                      │     ┌─────┼─────┬─────────┐      │
                      │     │     │     │         │      │
                      │     ▼     ▼     ▼         ▼      │
                      │  ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐│
                      │  │TOOLS│ │OUTPUT│ │APPRV│ │ERROR││
                      │  └──┬──┘ └──┬──┘ └──┬──┘ └──┬──┘│
                      │     │      │       │       │    │
                      └─────┘      ▼       ▼       ▼    │
                               ┌─────┐  ┌─────┐  ┌─────┐│
                               │ END │  │PAUSE│  │ END ││
                               └─────┘  └─────┘  └─────┘│
                                                        │
                    Loop back to REASON ────────────────┘
```

---

# 3. Agent State Management

## Complete State Definition

```python
# src/agents/state.py
from typing import TypedDict, Annotated, Sequence, Any, Optional
from datetime import datetime
from uuid import UUID
from enum import Enum
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class AgentStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"


class ToolCall(TypedDict):
    """Tool call request."""
    id: str
    name: str
    arguments: dict


class ToolResult(TypedDict):
    """Tool execution result."""
    tool_call_id: str
    name: str
    result: Any
    error: Optional[str]


class ApprovalRequest(TypedDict):
    """Human approval request."""
    type: str  # "content_publish", "code_merge", "send_email", etc.
    title: str
    description: str
    data: dict  # Data to approve
    options: list[str]  # ["approve", "reject", "modify"]


class AgentState(TypedDict):
    """Complete agent state definition."""
    
    # === Identity ===
    agent_id: str
    task_id: str
    org_id: str
    
    # === Messages ===
    messages: Annotated[Sequence[BaseMessage], add_messages]
    
    # === Task Info ===
    task_input: dict
    task_type: str
    priority: str
    
    # === Execution State ===
    status: AgentStatus
    current_step: str
    iteration: int
    max_iterations: int
    
    # === Tool Execution ===
    tool_calls: list[ToolCall]
    tool_results: list[ToolResult]
    pending_tool_calls: list[ToolCall]
    
    # === Context ===
    product_context: dict  # Product info from knowledge base
    relevant_documents: list[dict]  # RAG results
    
    # === Output ===
    intermediate_outputs: list[dict]
    final_output: Optional[dict]
    
    # === Human-in-the-Loop ===
    needs_approval: bool
    approval_request: Optional[ApprovalRequest]
    approval_response: Optional[dict]
    
    # === Error Handling ===
    error: Optional[str]
    error_count: int
    retry_count: int
    
    # === Metadata ===
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    checkpoints: list[str]


# State update helpers
def create_initial_state(
    agent_id: str,
    task_id: str,
    org_id: str,
    task_input: dict,
    task_type: str = "general",
    max_iterations: int = 10,
) -> AgentState:
    """Create initial agent state."""
    return AgentState(
        agent_id=agent_id,
        task_id=task_id,
        org_id=org_id,
        messages=[],
        task_input=task_input,
        task_type=task_type,
        priority="medium",
        status=AgentStatus.RUNNING,
        current_step="init",
        iteration=0,
        max_iterations=max_iterations,
        tool_calls=[],
        tool_results=[],
        pending_tool_calls=[],
        product_context={},
        relevant_documents=[],
        intermediate_outputs=[],
        final_output=None,
        needs_approval=False,
        approval_request=None,
        approval_response=None,
        error=None,
        error_count=0,
        retry_count=0,
        started_at=datetime.utcnow(),
        completed_at=None,
        checkpoints=[],
    )
```

## State Reducers

```python
# src/agents/reducers.py
from typing import Sequence
from langchain_core.messages import BaseMessage


def add_messages_reducer(
    existing: Sequence[BaseMessage],
    new: Sequence[BaseMessage] | BaseMessage,
) -> Sequence[BaseMessage]:
    """Reducer that appends new messages to existing."""
    if isinstance(new, BaseMessage):
        new = [new]
    return list(existing) + list(new)


def replace_reducer(existing: Any, new: Any) -> Any:
    """Reducer that replaces the value."""
    return new


def append_reducer(existing: list, new: list | Any) -> list:
    """Reducer that appends to list."""
    if not isinstance(new, list):
        new = [new]
    return existing + new


def increment_reducer(existing: int, new: int) -> int:
    """Reducer that increments."""
    return existing + new
```

---

# 4. Core Agent Architecture

## Base Agent Class

```python
# src/agents/base.py
from abc import ABC, abstractmethod
from typing import Optional, Type
from uuid import UUID
import structlog

from langgraph.graph import StateGraph
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic

from src.agents.state import AgentState, create_initial_state
from src.agents.tools.registry import ToolRegistry
from src.agents.memory.manager import MemoryManager
from src.config.settings import get_settings

logger = structlog.get_logger()
settings = get_settings()


class BaseAgent(ABC):
    """Base class for all agents."""
    
    def __init__(
        self,
        agent_id: str,
        org_id: str,
        config: dict,
        tool_registry: ToolRegistry,
        memory_manager: MemoryManager,
        checkpointer: AsyncPostgresSaver,
    ):
        self.agent_id = agent_id
        self.org_id = org_id
        self.config = config
        self.tool_registry = tool_registry
        self.memory_manager = memory_manager
        self.checkpointer = checkpointer
        
        # Initialize LLM
        self.llm = self._create_llm()
        
        # Build graph
        self.graph = self._build_graph()
        self.compiled_graph = self.graph.compile(
            checkpointer=checkpointer,
            interrupt_before=self._get_interrupt_points(),
        )
    
    def _create_llm(self):
        """Create LLM instance based on config."""
        model = self.config.get("model", "gpt-4o")
        temperature = self.config.get("temperature", 0.7)
        
        if model.startswith("gpt"):
            return ChatOpenAI(
                model=model,
                temperature=temperature,
                api_key=settings.openai_api_key,
            )
        elif model.startswith("claude"):
            return ChatAnthropic(
                model=model,
                temperature=temperature,
                api_key=settings.anthropic_api_key,
            )
        else:
            raise ValueError(f"Unsupported model: {model}")
    
    @abstractmethod
    def _build_graph(self) -> StateGraph:
        """Build the agent graph. Must be implemented by subclasses."""
        pass
    
    def _get_interrupt_points(self) -> list[str]:
        """Get nodes where execution should pause for approval."""
        return ["human_approval"]
    
    async def run(
        self,
        task_id: str,
        task_input: dict,
        task_type: str = "general",
    ) -> dict:
        """Run the agent on a task."""
        logger.info(
            "Starting agent execution",
            agent_id=self.agent_id,
            task_id=task_id,
        )
        
        # Create initial state
        initial_state = create_initial_state(
            agent_id=self.agent_id,
            task_id=task_id,
            org_id=self.org_id,
            task_input=task_input,
            task_type=task_type,
        )
        
        # Add system message with instructions
        initial_state["messages"] = [
            self._create_system_message(),
            self._create_task_message(task_input),
        ]
        
        # Load relevant context
        initial_state = await self._load_context(initial_state)
        
        # Run graph
        config = {"configurable": {"thread_id": task_id}}
        
        try:
            final_state = await self.compiled_graph.ainvoke(
                initial_state,
                config,
            )
            
            logger.info(
                "Agent execution completed",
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
    
    async def resume(self, task_id: str, approval_response: dict) -> dict:
        """Resume agent after human approval."""
        config = {"configurable": {"thread_id": task_id}}
        
        # Update state with approval
        update = {
            "approval_response": approval_response,
            "needs_approval": False,
        }
        
        final_state = await self.compiled_graph.ainvoke(
            update,
            config,
        )
        
        return final_state
    
    @abstractmethod
    def _create_system_message(self) -> BaseMessage:
        """Create system message with agent instructions."""
        pass
    
    def _create_task_message(self, task_input: dict) -> BaseMessage:
        """Create human message with task details."""
        from langchain_core.messages import HumanMessage
        
        task_description = task_input.get("description", "")
        return HumanMessage(content=f"Task: {task_description}")
    
    async def _load_context(self, state: AgentState) -> AgentState:
        """Load relevant context from knowledge base."""
        # Get product context
        product_id = state["task_input"].get("product_id")
        if product_id:
            product_context = await self.memory_manager.get_product_context(
                product_id
            )
            state["product_context"] = product_context
        
        # Get relevant documents via RAG
        query = state["task_input"].get("description", "")
        if query:
            documents = await self.memory_manager.search_knowledge(
                org_id=self.org_id,
                query=query,
                limit=5,
            )
            state["relevant_documents"] = documents
        
        return state
```

## Agent Nodes Implementation

```python
# src/agents/nodes.py
from typing import Literal
from langchain_core.messages import AIMessage, ToolMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate

from src.agents.state import AgentState, AgentStatus


async def reasoning_node(
    state: AgentState,
    llm,
    tools: list,
) -> dict:
    """
    Main reasoning node - LLM decides what to do next.
    """
    # Check iteration limit
    if state["iteration"] >= state["max_iterations"]:
        return {
            "status": AgentStatus.FAILED,
            "error": "Maximum iterations exceeded",
        }
    
    # Bind tools to LLM
    llm_with_tools = llm.bind_tools(tools)
    
    # Build context
    context_parts = []
    
    if state.get("product_context"):
        context_parts.append(f"Product Context:\n{state['product_context']}")
    
    if state.get("relevant_documents"):
        docs_text = "\n".join([
            f"- {doc['title']}: {doc['content'][:500]}..."
            for doc in state["relevant_documents"]
        ])
        context_parts.append(f"Relevant Documents:\n{docs_text}")
    
    # Add context to messages if available
    messages = list(state["messages"])
    if context_parts:
        context_message = SystemMessage(
            content="Context:\n" + "\n\n".join(context_parts)
        )
        messages.insert(1, context_message)  # After system message
    
    # Call LLM
    response = await llm_with_tools.ainvoke(messages)
    
    # Extract tool calls if any
    tool_calls = []
    if hasattr(response, "tool_calls") and response.tool_calls:
        tool_calls = [
            {
                "id": tc["id"],
                "name": tc["name"],
                "arguments": tc["args"],
            }
            for tc in response.tool_calls
        ]
    
    return {
        "messages": [response],
        "tool_calls": tool_calls,
        "current_step": "reasoning",
        "iteration": state["iteration"] + 1,
    }


async def tool_execution_node(
    state: AgentState,
    tool_registry,
) -> dict:
    """
    Execute tool calls and return results.
    """
    tool_results = []
    
    for tool_call in state["tool_calls"]:
        tool_name = tool_call["name"]
        tool_args = tool_call["arguments"]
        
        try:
            # Get tool from registry
            tool = tool_registry.get_tool(tool_name)
            
            # Execute tool
            result = await tool.ainvoke(tool_args)
            
            tool_results.append({
                "tool_call_id": tool_call["id"],
                "name": tool_name,
                "result": result,
                "error": None,
            })
            
        except Exception as e:
            tool_results.append({
                "tool_call_id": tool_call["id"],
                "name": tool_name,
                "result": None,
                "error": str(e),
            })
    
    # Create tool messages
    tool_messages = [
        ToolMessage(
            content=str(tr["result"]) if tr["result"] else f"Error: {tr['error']}",
            tool_call_id=tr["tool_call_id"],
        )
        for tr in tool_results
    ]
    
    return {
        "messages": tool_messages,
        "tool_results": tool_results,
        "tool_calls": [],  # Clear pending calls
        "current_step": "tool_execution",
    }


async def approval_node(state: AgentState) -> dict:
    """
    Handle approval request - sets state for human review.
    """
    return {
        "status": AgentStatus.WAITING_APPROVAL,
        "current_step": "waiting_approval",
    }


async def output_node(state: AgentState) -> dict:
    """
    Generate final output from agent execution.
    """
    # Get the last AI message as the output
    last_message = None
    for msg in reversed(state["messages"]):
        if isinstance(msg, AIMessage):
            last_message = msg
            break
    
    final_output = {
        "response": last_message.content if last_message else "",
        "tool_results": state.get("tool_results", []),
        "iterations": state["iteration"],
    }
    
    return {
        "final_output": final_output,
        "status": AgentStatus.COMPLETED,
        "current_step": "completed",
    }


def create_router(
    approval_required_tools: list[str] = None,
) -> callable:
    """
    Create router function to determine next step.
    """
    approval_required_tools = approval_required_tools or []
    
    def router(state: AgentState) -> Literal["tools", "output", "approval", "end"]:
        # Check for errors
        if state.get("error"):
            return "end"
        
        # Check iteration limit
        if state["iteration"] >= state["max_iterations"]:
            return "end"
        
        # Check if approval needed
        if state.get("needs_approval"):
            return "approval"
        
        # Check if there are tool calls
        if state.get("tool_calls"):
            # Check if any tool requires approval
            for tc in state["tool_calls"]:
                if tc["name"] in approval_required_tools:
                    return "approval"
            return "tools"
        
        # No more actions, generate output
        return "output"
    
    return router
```

---

# 5. Tool System

## Tool Registry

```python
# src/agents/tools/registry.py
from typing import Dict, List, Optional, Type
from langchain_core.tools import BaseTool
import structlog

logger = structlog.get_logger()


class ToolRegistry:
    """Registry for all available agent tools."""
    
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
        self._categories: Dict[str, List[str]] = {}
    
    def register(
        self,
        tool: BaseTool,
        category: str = "general",
    ) -> None:
        """Register a tool."""
        self._tools[tool.name] = tool
        
        if category not in self._categories:
            self._categories[category] = []
        self._categories[category].append(tool.name)
        
        logger.debug(f"Registered tool: {tool.name} in category: {category}")
    
    def get_tool(self, name: str) -> Optional[BaseTool]:
        """Get a tool by name."""
        return self._tools.get(name)
    
    def get_tools(self, names: List[str]) -> List[BaseTool]:
        """Get multiple tools by name."""
        return [self._tools[name] for name in names if name in self._tools]
    
    def get_category_tools(self, category: str) -> List[BaseTool]:
        """Get all tools in a category."""
        tool_names = self._categories.get(category, [])
        return self.get_tools(tool_names)
    
    def get_all_tools(self) -> List[BaseTool]:
        """Get all registered tools."""
        return list(self._tools.values())
    
    def list_tools(self) -> Dict[str, List[str]]:
        """List all tools by category."""
        return self._categories.copy()


# Global registry instance
tool_registry = ToolRegistry()
```

## Tool Definitions

```python
# src/agents/tools/github.py
from typing import Optional, List
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from src.integrations.github.client import GitHubClient


class CreatePRInput(BaseModel):
    """Input for creating a pull request."""
    repo: str = Field(description="Repository name (owner/repo)")
    title: str = Field(description="PR title")
    body: str = Field(description="PR description")
    head: str = Field(description="Branch with changes")
    base: str = Field(default="main", description="Target branch")


class CommentPRInput(BaseModel):
    """Input for commenting on a PR."""
    repo: str = Field(description="Repository name (owner/repo)")
    pr_number: int = Field(description="Pull request number")
    comment: str = Field(description="Comment text")


@tool(args_schema=CreatePRInput)
async def github_create_pr(
    repo: str,
    title: str,
    body: str,
    head: str,
    base: str = "main",
) -> dict:
    """
    Create a pull request on GitHub.
    
    Use this when you need to submit code changes for review.
    """
    client = GitHubClient()
    result = await client.create_pull_request(
        repo=repo,
        title=title,
        body=body,
        head=head,
        base=base,
    )
    return {
        "success": True,
        "pr_number": result["number"],
        "pr_url": result["html_url"],
    }


@tool(args_schema=CommentPRInput)
async def github_comment_pr(
    repo: str,
    pr_number: int,
    comment: str,
) -> dict:
    """
    Add a comment to a pull request.
    
    Use this to provide feedback or updates on a PR.
    """
    client = GitHubClient()
    await client.create_comment(repo, pr_number, comment)
    return {"success": True, "message": "Comment added"}


@tool
async def github_get_open_prs(repo: str) -> List[dict]:
    """
    Get list of open pull requests.
    
    Use this to see what PRs need attention.
    """
    client = GitHubClient()
    prs = await client.list_pull_requests(repo, state="open")
    return [
        {
            "number": pr["number"],
            "title": pr["title"],
            "author": pr["user"]["login"],
            "created_at": pr["created_at"],
            "url": pr["html_url"],
        }
        for pr in prs
    ]


@tool
async def github_get_pr_diff(repo: str, pr_number: int) -> str:
    """
    Get the diff/changes in a pull request.
    
    Use this to review code changes.
    """
    client = GitHubClient()
    diff = await client.get_pull_request_diff(repo, pr_number)
    return diff


# src/agents/tools/slack.py
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from src.integrations.slack.client import SlackClient


class SendMessageInput(BaseModel):
    channel: str = Field(description="Channel name or ID")
    message: str = Field(description="Message text")
    thread_ts: Optional[str] = Field(default=None, description="Thread timestamp for replies")


@tool(args_schema=SendMessageInput)
async def slack_send_message(
    channel: str,
    message: str,
    thread_ts: Optional[str] = None,
) -> dict:
    """
    Send a message to a Slack channel.
    
    Use this to notify team members or post updates.
    """
    client = SlackClient()
    result = await client.send_message(
        channel=channel,
        text=message,
        thread_ts=thread_ts,
    )
    return {"success": True, "ts": result["ts"]}


# src/agents/tools/knowledge.py
from typing import List
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from src.services.knowledge import KnowledgeService


class KnowledgeQueryInput(BaseModel):
    query: str = Field(description="Search query")
    limit: int = Field(default=5, description="Number of results")


@tool(args_schema=KnowledgeQueryInput)
async def knowledge_search(query: str, limit: int = 5) -> List[dict]:
    """
    Search the knowledge base for relevant information.
    
    Use this to find product documentation, FAQs, or internal knowledge.
    """
    service = KnowledgeService()
    results = await service.search(query=query, limit=limit)
    return [
        {
            "title": r["title"],
            "content": r["content"][:1000],  # Truncate
            "source": r["source"],
            "relevance": r["score"],
        }
        for r in results
    ]


# src/agents/tools/approval.py
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from typing import List


class ApprovalRequestInput(BaseModel):
    type: str = Field(description="Type of approval (content_publish, code_merge, send_email)")
    title: str = Field(description="Short title for the approval")
    description: str = Field(description="What needs to be approved")
    data: dict = Field(description="Data to be approved")


@tool(args_schema=ApprovalRequestInput)
async def request_human_approval(
    type: str,
    title: str,
    description: str,
    data: dict,
) -> dict:
    """
    Request human approval for an action.
    
    Use this when an action requires human oversight before proceeding.
    Common types: content_publish, code_merge, send_email, make_purchase
    """
    # This sets state that will pause the graph
    return {
        "needs_approval": True,
        "approval_request": {
            "type": type,
            "title": title,
            "description": description,
            "data": data,
            "options": ["approve", "reject", "modify"],
        },
    }


# src/agents/tools/delegation.py
from langchain_core.tools import tool
from pydantic import BaseModel, Field


class DelegateTaskInput(BaseModel):
    agent_type: str = Field(description="Type of agent to delegate to")
    task_description: str = Field(description="Task description for the sub-agent")
    context: dict = Field(default={}, description="Additional context")


@tool(args_schema=DelegateTaskInput)
async def delegate_to_agent(
    agent_type: str,
    task_description: str,
    context: dict = {},
) -> dict:
    """
    Delegate a subtask to another specialized agent.
    
    Use this when a task requires expertise from a different agent type.
    Agent types: developer, qa, devops, content, social, research
    """
    from src.agents.orchestrator import AgentOrchestrator
    
    orchestrator = AgentOrchestrator()
    task_id = await orchestrator.create_subtask(
        agent_type=agent_type,
        description=task_description,
        context=context,
    )
    
    return {
        "delegated": True,
        "subtask_id": task_id,
        "agent_type": agent_type,
    }
```

## Complete Tool List

```python
# src/agents/tools/__init__.py
from src.agents.tools.registry import tool_registry

# GitHub Tools
from src.agents.tools.github import (
    github_create_pr,
    github_comment_pr,
    github_get_open_prs,
    github_get_pr_diff,
    github_create_issue,
    github_close_issue,
    github_get_file_content,
    github_update_file,
)

# Slack Tools
from src.agents.tools.slack import (
    slack_send_message,
    slack_create_channel,
    slack_get_channel_history,
)

# Email Tools
from src.agents.tools.email import (
    email_send,
    email_draft,
)

# Knowledge Tools
from src.agents.tools.knowledge import (
    knowledge_search,
    knowledge_get_document,
)

# Web Tools
from src.agents.tools.web import (
    web_search,
    web_scrape,
)

# Approval Tools
from src.agents.tools.approval import (
    request_human_approval,
)

# Delegation Tools
from src.agents.tools.delegation import (
    delegate_to_agent,
)

# File Tools
from src.agents.tools.file import (
    file_read,
    file_write,
    file_list,
)

# Analytics Tools
from src.agents.tools.analytics import (
    get_metrics,
    generate_report,
)


def register_all_tools():
    """Register all tools in the registry."""
    
    # GitHub
    tool_registry.register(github_create_pr, "github")
    tool_registry.register(github_comment_pr, "github")
    tool_registry.register(github_get_open_prs, "github")
    tool_registry.register(github_get_pr_diff, "github")
    tool_registry.register(github_create_issue, "github")
    tool_registry.register(github_close_issue, "github")
    tool_registry.register(github_get_file_content, "github")
    tool_registry.register(github_update_file, "github")
    
    # Slack
    tool_registry.register(slack_send_message, "slack")
    tool_registry.register(slack_create_channel, "slack")
    tool_registry.register(slack_get_channel_history, "slack")
    
    # Email
    tool_registry.register(email_send, "email")
    tool_registry.register(email_draft, "email")
    
    # Knowledge
    tool_registry.register(knowledge_search, "knowledge")
    tool_registry.register(knowledge_get_document, "knowledge")
    
    # Web
    tool_registry.register(web_search, "web")
    tool_registry.register(web_scrape, "web")
    
    # Approval
    tool_registry.register(request_human_approval, "approval")
    
    # Delegation
    tool_registry.register(delegate_to_agent, "delegation")
    
    # File
    tool_registry.register(file_read, "file")
    tool_registry.register(file_write, "file")
    tool_registry.register(file_list, "file")
    
    # Analytics
    tool_registry.register(get_metrics, "analytics")
    tool_registry.register(generate_report, "analytics")


# Tool categories and their tools
TOOL_CATEGORIES = {
    "github": [
        "github_create_pr",
        "github_comment_pr",
        "github_get_open_prs",
        "github_get_pr_diff",
        "github_create_issue",
        "github_close_issue",
        "github_get_file_content",
        "github_update_file",
    ],
    "slack": [
        "slack_send_message",
        "slack_create_channel",
        "slack_get_channel_history",
    ],
    "email": [
        "email_send",
        "email_draft",
    ],
    "knowledge": [
        "knowledge_search",
        "knowledge_get_document",
    ],
    "web": [
        "web_search",
        "web_scrape",
    ],
    "approval": [
        "request_human_approval",
    ],
    "delegation": [
        "delegate_to_agent",
    ],
    "file": [
        "file_read",
        "file_write",
        "file_list",
    ],
    "analytics": [
        "get_metrics",
        "generate_report",
    ],
}

# Tools that require approval before execution
APPROVAL_REQUIRED_TOOLS = [
    "email_send",
    "github_create_pr",
    "slack_send_message",  # When sending to external channels
]
```

---

# 6. Memory System

## Memory Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           MEMORY SYSTEM                                      │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                        SHORT-TERM MEMORY (Redis)                             │
│                                                                             │
│   ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐           │
│   │  Conversation   │  │   Task Context  │  │  Tool Results   │           │
│   │    History      │  │                 │  │                 │           │
│   │                 │  │  - Current task │  │  - Recent calls │           │
│   │  - Messages     │  │  - Input data   │  │  - Results      │           │
│   │  - Last N turns │  │  - Product ctx  │  │  - Errors       │           │
│   └─────────────────┘  └─────────────────┘  └─────────────────┘           │
│                                                                             │
│   TTL: Session-based (cleared after task completion)                        │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                        LONG-TERM MEMORY (Qdrant)                             │
│                                                                             │
│   ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐           │
│   │   Task Memory   │  │  Product Memory │  │  Learned Facts  │           │
│   │                 │  │                 │  │                 │           │
│   │  - Summaries    │  │  - Features     │  │  - Patterns     │           │
│   │  - Outcomes     │  │  - Competitors  │  │  - Preferences  │           │
│   │  - Patterns     │  │  - Docs         │  │  - Corrections  │           │
│   └─────────────────┘  └─────────────────┘  └─────────────────┘           │
│                                                                             │
│   Retention: Permanent (with relevance decay)                               │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                       EPISODIC MEMORY (Qdrant)                               │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │  Past Experiences                                                    │  │
│   │                                                                      │  │
│   │  - Similar tasks the agent has done before                          │  │
│   │  - How they were solved                                             │  │
│   │  - What worked / what didn't                                        │  │
│   │                                                                      │  │
│   │  Retrieved by: Semantic similarity to current task                  │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Memory Manager Implementation

```python
# src/agents/memory/manager.py
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import json
import hashlib

from redis.asyncio import Redis
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)
from langchain_openai import OpenAIEmbeddings

from src.config.settings import get_settings

settings = get_settings()


class MemoryManager:
    """Manages agent memory (short-term, long-term, episodic)."""
    
    def __init__(
        self,
        redis: Redis,
        qdrant: AsyncQdrantClient,
    ):
        self.redis = redis
        self.qdrant = qdrant
        self.embeddings = OpenAIEmbeddings(
            model=settings.default_embedding_model,
            api_key=settings.openai_api_key,
        )
        
        # Collection names
        self.TASK_MEMORY = "agent_task_memory"
        self.PRODUCT_MEMORY = "product_knowledge"
        self.EPISODIC_MEMORY = "agent_episodes"
    
    # =========================================================================
    # SHORT-TERM MEMORY (Redis)
    # =========================================================================
    
    async def save_conversation(
        self,
        agent_id: str,
        task_id: str,
        messages: List[dict],
        ttl: int = 3600,  # 1 hour
    ) -> None:
        """Save conversation history to short-term memory."""
        key = f"memory:conversation:{agent_id}:{task_id}"
        await self.redis.setex(
            key,
            ttl,
            json.dumps(messages, default=str),
        )
    
    async def get_conversation(
        self,
        agent_id: str,
        task_id: str,
    ) -> List[dict]:
        """Get conversation history from short-term memory."""
        key = f"memory:conversation:{agent_id}:{task_id}"
        data = await self.redis.get(key)
        if data:
            return json.loads(data)
        return []
    
    async def save_task_context(
        self,
        agent_id: str,
        task_id: str,
        context: dict,
        ttl: int = 3600,
    ) -> None:
        """Save task context to short-term memory."""
        key = f"memory:context:{agent_id}:{task_id}"
        await self.redis.setex(
            key,
            ttl,
            json.dumps(context, default=str),
        )
    
    async def get_task_context(
        self,
        agent_id: str,
        task_id: str,
    ) -> dict:
        """Get task context from short-term memory."""
        key = f"memory:context:{agent_id}:{task_id}"
        data = await self.redis.get(key)
        if data:
            return json.loads(data)
        return {}
    
    async def clear_short_term(
        self,
        agent_id: str,
        task_id: str,
    ) -> None:
        """Clear short-term memory for a task."""
        pattern = f"memory:*:{agent_id}:{task_id}"
        async for key in self.redis.scan_iter(match=pattern):
            await self.redis.delete(key)
    
    # =========================================================================
    # LONG-TERM MEMORY (Qdrant)
    # =========================================================================
    
    async def save_task_summary(
        self,
        agent_id: str,
        org_id: str,
        task_summary: dict,
    ) -> None:
        """Save task summary to long-term memory for future reference."""
        # Create embedding
        text = f"{task_summary['description']} {task_summary['outcome']}"
        embedding = await self.embeddings.aembed_query(text)
        
        # Create point
        point_id = hashlib.md5(
            f"{agent_id}:{task_summary['task_id']}".encode()
        ).hexdigest()
        
        point = PointStruct(
            id=point_id,
            vector=embedding,
            payload={
                "agent_id": agent_id,
                "org_id": org_id,
                "task_id": task_summary["task_id"],
                "description": task_summary["description"],
                "outcome": task_summary["outcome"],
                "success": task_summary["success"],
                "tools_used": task_summary.get("tools_used", []),
                "created_at": datetime.utcnow().isoformat(),
            },
        )
        
        await self.qdrant.upsert(
            collection_name=self.TASK_MEMORY,
            points=[point],
        )
    
    async def get_similar_tasks(
        self,
        agent_id: str,
        org_id: str,
        query: str,
        limit: int = 5,
    ) -> List[dict]:
        """Find similar past tasks for reference."""
        embedding = await self.embeddings.aembed_query(query)
        
        results = await self.qdrant.search(
            collection_name=self.TASK_MEMORY,
            query_vector=embedding,
            query_filter=Filter(
                must=[
                    FieldCondition(
                        key="org_id",
                        match=MatchValue(value=org_id),
                    ),
                    FieldCondition(
                        key="agent_id",
                        match=MatchValue(value=agent_id),
                    ),
                ]
            ),
            limit=limit,
        )
        
        return [
            {
                "task_id": r.payload["task_id"],
                "description": r.payload["description"],
                "outcome": r.payload["outcome"],
                "success": r.payload["success"],
                "similarity": r.score,
            }
            for r in results
        ]
    
    # =========================================================================
    # PRODUCT KNOWLEDGE
    # =========================================================================
    
    async def get_product_context(
        self,
        product_id: str,
    ) -> dict:
        """Get product context for agent."""
        # This would fetch from the product service
        from src.services.product import ProductService
        
        service = ProductService()
        product = await service.get(product_id)
        
        if not product:
            return {}
        
        return {
            "name": product.name,
            "description": product.description,
            "features": product.features,
            "competitors": product.competitors,
            "target_audience": product.settings.get("target_audience", ""),
            "tone_of_voice": product.settings.get("tone_of_voice", "professional"),
        }
    
    async def search_knowledge(
        self,
        org_id: str,
        query: str,
        limit: int = 5,
        product_id: Optional[str] = None,
    ) -> List[dict]:
        """Search knowledge base via RAG."""
        embedding = await self.embeddings.aembed_query(query)
        
        # Build filter
        filter_conditions = [
            FieldCondition(
                key="org_id",
                match=MatchValue(value=org_id),
            ),
        ]
        
        if product_id:
            filter_conditions.append(
                FieldCondition(
                    key="product_id",
                    match=MatchValue(value=product_id),
                )
            )
        
        results = await self.qdrant.search(
            collection_name=self.PRODUCT_MEMORY,
            query_vector=embedding,
            query_filter=Filter(must=filter_conditions),
            limit=limit,
        )
        
        return [
            {
                "title": r.payload.get("title", ""),
                "content": r.payload.get("content", ""),
                "source": r.payload.get("source", ""),
                "score": r.score,
            }
            for r in results
        ]
    
    # =========================================================================
    # EPISODIC MEMORY
    # =========================================================================
    
    async def save_episode(
        self,
        agent_id: str,
        org_id: str,
        episode: dict,
    ) -> None:
        """
        Save an episode (complete task execution) for future learning.
        """
        # Create rich embedding from episode
        text = f"""
        Task: {episode['task_description']}
        Approach: {episode['approach']}
        Outcome: {episode['outcome']}
        Learnings: {episode.get('learnings', '')}
        """
        
        embedding = await self.embeddings.aembed_query(text)
        
        point_id = hashlib.md5(
            f"episode:{agent_id}:{episode['task_id']}".encode()
        ).hexdigest()
        
        point = PointStruct(
            id=point_id,
            vector=embedding,
            payload={
                "agent_id": agent_id,
                "org_id": org_id,
                "task_id": episode["task_id"],
                "task_description": episode["task_description"],
                "approach": episode["approach"],
                "outcome": episode["outcome"],
                "success": episode["success"],
                "learnings": episode.get("learnings", ""),
                "duration_seconds": episode.get("duration_seconds", 0),
                "tools_used": episode.get("tools_used", []),
                "created_at": datetime.utcnow().isoformat(),
            },
        )
        
        await self.qdrant.upsert(
            collection_name=self.EPISODIC_MEMORY,
            points=[point],
        )
    
    async def recall_episodes(
        self,
        agent_id: str,
        org_id: str,
        situation: str,
        limit: int = 3,
    ) -> List[dict]:
        """
        Recall relevant past episodes for current situation.
        """
        embedding = await self.embeddings.aembed_query(situation)
        
        results = await self.qdrant.search(
            collection_name=self.EPISODIC_MEMORY,
            query_vector=embedding,
            query_filter=Filter(
                must=[
                    FieldCondition(
                        key="org_id",
                        match=MatchValue(value=org_id),
                    ),
                    FieldCondition(
                        key="agent_id",
                        match=MatchValue(value=agent_id),
                    ),
                    FieldCondition(
                        key="success",
                        match=MatchValue(value=True),
                    ),
                ]
            ),
            limit=limit,
        )
        
        return [
            {
                "task_description": r.payload["task_description"],
                "approach": r.payload["approach"],
                "outcome": r.payload["outcome"],
                "learnings": r.payload.get("learnings", ""),
                "relevance": r.score,
            }
            for r in results
        ]
```

---

# 7. Human-in-the-Loop

## Approval System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       HUMAN-IN-THE-LOOP FLOW                                 │
└─────────────────────────────────────────────────────────────────────────────┘

    Agent Running
         │
         ▼
    ┌─────────────────┐
    │ Agent needs to  │
    │ publish content │
    └────────┬────────┘
             │
             ▼
    ┌─────────────────┐
    │ Calls tool:     │
    │ request_human_  │
    │ approval()      │
    └────────┬────────┘
             │
             ▼
    ┌─────────────────┐
    │ Graph hits      │
    │ interrupt_before│
    │ ["approval"]    │
    └────────┬────────┘
             │
             ▼
    ┌─────────────────┐
    │ State saved to  │
    │ PostgreSQL via  │
    │ checkpointer    │
    └────────┬────────┘
             │
             ▼
    ┌─────────────────┐
    │ Approval record │
    │ created in DB   │
    └────────┬────────┘
             │
             ▼
    ┌─────────────────┐
    │ Notification    │
    │ sent to user    │
    │ (Slack, Email)  │
    └────────┬────────┘
             │
             ▼
    ┌─────────────────┐
    │   USER SEES     │
    │   APPROVAL IN   │
    │   DASHBOARD     │
    └────────┬────────┘
             │
     ┌───────┴───────┐
     │               │
     ▼               ▼
┌─────────┐    ┌─────────┐
│ APPROVE │    │ REJECT  │
└────┬────┘    └────┬────┘
     │              │
     ▼              ▼
┌─────────────────────────────┐
│ API: POST /approvals/{id}/  │
│       approve or reject     │
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│ Agent.resume(task_id,       │
│   approval_response)        │
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│ Graph resumes from          │
│ checkpoint with new state   │
└─────────────┬───────────────┘
              │
              ▼
         Agent Continues
```

## Approval Implementation

```python
# src/agents/approval.py
from typing import Optional, Literal
from uuid import UUID
from datetime import datetime
import structlog

from src.models.approval import Approval, ApprovalStatus
from src.repositories.approval import ApprovalRepository
from src.services.notification import NotificationService
from src.agents.state import ApprovalRequest

logger = structlog.get_logger()


class ApprovalManager:
    """Manages human-in-the-loop approvals."""
    
    def __init__(
        self,
        approval_repo: ApprovalRepository,
        notification_service: NotificationService,
    ):
        self.approval_repo = approval_repo
        self.notification_service = notification_service
    
    async def create_approval_request(
        self,
        org_id: str,
        task_id: str,
        agent_id: str,
        request: ApprovalRequest,
    ) -> Approval:
        """Create an approval request and notify users."""
        # Create approval record
        approval = await self.approval_repo.create({
            "org_id": org_id,
            "task_id": task_id,
            "agent_id": agent_id,
            "type": request["type"],
            "title": request["title"],
            "description": request["description"],
            "data": request["data"],
            "status": ApprovalStatus.PENDING,
        })
        
        logger.info(
            "Created approval request",
            approval_id=approval.id,
            task_id=task_id,
            type=request["type"],
        )
        
        # Notify relevant users
        await self.notification_service.notify_approval_needed(
            org_id=org_id,
            approval=approval,
        )
        
        return approval
    
    async def process_decision(
        self,
        approval_id: str,
        decision: Literal["approve", "reject", "modify"],
        user_id: str,
        feedback: Optional[str] = None,
        modified_data: Optional[dict] = None,
    ) -> dict:
        """Process user's approval decision."""
        approval = await self.approval_repo.get(approval_id)
        
        if not approval:
            raise ValueError(f"Approval {approval_id} not found")
        
        if approval.status != ApprovalStatus.PENDING:
            raise ValueError(f"Approval {approval_id} already processed")
        
        # Update approval
        update_data = {
            "status": ApprovalStatus.APPROVED if decision == "approve" 
                      else ApprovalStatus.REJECTED,
            "decision": decision,
            "decided_by_id": user_id,
            "decided_at": datetime.utcnow(),
            "feedback": feedback,
        }
        
        if decision == "modify" and modified_data:
            update_data["data"] = modified_data
            update_data["status"] = ApprovalStatus.APPROVED
        
        await self.approval_repo.update(approval, update_data)
        
        logger.info(
            "Processed approval decision",
            approval_id=approval_id,
            decision=decision,
            user_id=user_id,
        )
        
        # Return response for agent
        return {
            "approved": decision in ["approve", "modify"],
            "decision": decision,
            "feedback": feedback,
            "modified_data": modified_data,
        }


# Approval types and their configurations
APPROVAL_CONFIGS = {
    "content_publish": {
        "title_template": "Approve content for publishing",
        "description_template": "Review and approve this content before it goes live.",
        "timeout_hours": 24,
        "notify_channels": ["slack", "email"],
    },
    "code_merge": {
        "title_template": "Approve code merge",
        "description_template": "Review these code changes before merging.",
        "timeout_hours": 48,
        "notify_channels": ["slack"],
    },
    "send_email": {
        "title_template": "Approve email",
        "description_template": "Review this email before sending.",
        "timeout_hours": 12,
        "notify_channels": ["slack", "email"],
    },
    "make_purchase": {
        "title_template": "Approve purchase",
        "description_template": "Approve this purchase request.",
        "timeout_hours": 72,
        "notify_channels": ["slack", "email"],
        "requires_role": ["admin", "owner"],
    },
}
```

## Graph with Approval Interrupts

```python
# src/agents/graphs/with_approval.py
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from src.agents.state import AgentState
from src.agents.nodes import (
    reasoning_node,
    tool_execution_node,
    output_node,
    create_router,
)


def build_agent_graph_with_approval(
    checkpointer: AsyncPostgresSaver,
    approval_required_tools: list[str] = None,
) -> StateGraph:
    """
    Build agent graph with human-in-the-loop approval support.
    """
    approval_required_tools = approval_required_tools or [
        "email_send",
        "github_create_pr",
        "content_publish",
    ]
    
    graph = StateGraph(AgentState)
    
    # Add nodes
    graph.add_node("reason", reasoning_node)
    graph.add_node("tools", tool_execution_node)
    graph.add_node("check_approval", check_approval_node)
    graph.add_node("output", output_node)
    
    # Entry
    graph.set_entry_point("reason")
    
    # Edges
    graph.add_conditional_edges(
        "reason",
        create_router(approval_required_tools),
        {
            "tools": "tools",
            "output": "output",
            "end": END,
        }
    )
    
    # After tools, check if approval needed
    graph.add_edge("tools", "check_approval")
    
    graph.add_conditional_edges(
        "check_approval",
        lambda s: "wait" if s.get("needs_approval") else "continue",
        {
            "wait": END,  # Graph pauses here
            "continue": "reason",
        }
    )
    
    graph.add_edge("output", END)
    
    # Compile with interrupt
    compiled = graph.compile(
        checkpointer=checkpointer,
        interrupt_before=["check_approval"],  # Interrupt before approval check
    )
    
    return compiled


async def check_approval_node(state: AgentState) -> dict:
    """
    Check tool results for approval requests.
    """
    # Look for approval request in tool results
    for result in state.get("tool_results", []):
        if isinstance(result.get("result"), dict):
            if result["result"].get("needs_approval"):
                return {
                    "needs_approval": True,
                    "approval_request": result["result"]["approval_request"],
                }
    
    return {"needs_approval": False}
```

---

# 8. Agent Orchestrator

## Orchestrator Implementation

```python
# src/agents/orchestrator.py
from typing import Dict, Optional, List
from uuid import UUID
import asyncio
import structlog

from src.agents.base import BaseAgent
from src.agents.registry import AgentRegistry
from src.agents.state import AgentState, create_initial_state
from src.agents.memory.manager import MemoryManager
from src.agents.tools.registry import tool_registry
from src.agents.approval import ApprovalManager
from src.models.task import Task, TaskStatus
from src.repositories.task import TaskRepository
from src.services.notification import NotificationService
from src.config.redis import get_redis
from src.config.database import get_db

logger = structlog.get_logger()


class AgentOrchestrator:
    """
    Central orchestrator for managing agent lifecycle and execution.
    """
    
    def __init__(self):
        self.agent_registry = AgentRegistry()
        self.active_agents: Dict[str, BaseAgent] = {}
        self.running_tasks: Dict[str, asyncio.Task] = {}
    
    async def initialize(self):
        """Initialize the orchestrator."""
        # Load registered agents
        await self.agent_registry.load_agents()
        
        # Initialize memory manager
        redis = await get_redis()
        self.memory_manager = MemoryManager(redis=redis, qdrant=get_qdrant())
        
        logger.info("Agent orchestrator initialized")
    
    async def execute_task(
        self,
        task_id: str,
    ) -> dict:
        """
        Execute a task with the appropriate agent.
        """
        async with get_db() as db:
            task_repo = TaskRepository(db)
            task = await task_repo.get(task_id)
            
            if not task:
                raise ValueError(f"Task {task_id} not found")
            
            # Update task status
            await task_repo.update(task, {"status": TaskStatus.RUNNING})
            
            try:
                # Get or create agent instance
                agent = await self._get_agent_instance(
                    agent_id=str(task.agent_id),
                    org_id=str(task.org_id),
                )
                
                # Execute
                result = await agent.run(
                    task_id=str(task.id),
                    task_input=task.input,
                    task_type=task.type,
                )
                
                # Check if waiting for approval
                if result.get("status") == "waiting_approval":
                    await task_repo.update(task, {
                        "status": TaskStatus.WAITING_APPROVAL,
                    })
                    
                    # Create approval request
                    approval_manager = ApprovalManager(...)
                    await approval_manager.create_approval_request(
                        org_id=str(task.org_id),
                        task_id=str(task.id),
                        agent_id=str(task.agent_id),
                        request=result["approval_request"],
                    )
                    
                    return result
                
                # Task completed
                await task_repo.update(task, {
                    "status": TaskStatus.COMPLETED,
                    "output": result.get("final_output"),
                    "completed_at": datetime.utcnow(),
                })
                
                # Save to long-term memory
                await self._save_task_memory(task, result)
                
                return result
                
            except Exception as e:
                logger.error(
                    "Task execution failed",
                    task_id=task_id,
                    error=str(e),
                )
                
                await task_repo.update(task, {
                    "status": TaskStatus.FAILED,
                    "error": str(e),
                })
                
                raise
    
    async def resume_task(
        self,
        task_id: str,
        approval_response: dict,
    ) -> dict:
        """
        Resume a task after human approval.
        """
        async with get_db() as db:
            task_repo = TaskRepository(db)
            task = await task_repo.get(task_id)
            
            if task.status != TaskStatus.WAITING_APPROVAL:
                raise ValueError(f"Task {task_id} is not waiting for approval")
            
            # Update status
            await task_repo.update(task, {"status": TaskStatus.RUNNING})
            
            # Get agent and resume
            agent = await self._get_agent_instance(
                agent_id=str(task.agent_id),
                org_id=str(task.org_id),
            )
            
            result = await agent.resume(
                task_id=str(task.id),
                approval_response=approval_response,
            )
            
            # Update final status
            final_status = (
                TaskStatus.COMPLETED 
                if result.get("status") == "completed" 
                else TaskStatus.FAILED
            )
            
            await task_repo.update(task, {
                "status": final_status,
                "output": result.get("final_output"),
                "completed_at": datetime.utcnow(),
            })
            
            return result
    
    async def create_subtask(
        self,
        parent_task_id: str,
        agent_type: str,
        description: str,
        context: dict,
    ) -> str:
        """
        Create a subtask delegated to another agent.
        """
        async with get_db() as db:
            task_repo = TaskRepository(db)
            parent_task = await task_repo.get(parent_task_id)
            
            # Find agent of the requested type
            agent_config = await self.agent_registry.get_by_type(
                org_id=str(parent_task.org_id),
                agent_type=agent_type,
            )
            
            if not agent_config:
                raise ValueError(f"No agent of type {agent_type} found")
            
            # Create subtask
            subtask = await task_repo.create({
                "org_id": parent_task.org_id,
                "agent_id": agent_config.id,
                "parent_task_id": parent_task.id,
                "type": "delegated",
                "title": f"Delegated: {description[:100]}",
                "description": description,
                "input": {
                    "description": description,
                    "context": context,
                    "parent_task_id": str(parent_task.id),
                },
                "status": TaskStatus.PENDING,
                "priority": parent_task.priority,
            })
            
            # Queue for execution
            await self._enqueue_task(str(subtask.id))
            
            return str(subtask.id)
    
    async def _get_agent_instance(
        self,
        agent_id: str,
        org_id: str,
    ) -> BaseAgent:
        """Get or create an agent instance."""
        cache_key = f"{org_id}:{agent_id}"
        
        if cache_key in self.active_agents:
            return self.active_agents[cache_key]
        
        # Load agent config
        config = await self.agent_registry.get(agent_id)
        
        # Create agent instance
        agent = await self.agent_registry.create_agent_instance(
            config=config,
            org_id=org_id,
            memory_manager=self.memory_manager,
            tool_registry=tool_registry,
        )
        
        self.active_agents[cache_key] = agent
        return agent
    
    async def _enqueue_task(self, task_id: str) -> None:
        """Add task to execution queue."""
        redis = await get_redis()
        await redis.lpush("task_queue", task_id)
    
    async def _save_task_memory(
        self,
        task: Task,
        result: dict,
    ) -> None:
        """Save task execution to long-term memory."""
        summary = {
            "task_id": str(task.id),
            "description": task.description,
            "outcome": result.get("final_output", {}).get("response", ""),
            "success": result.get("status") == "completed",
            "tools_used": [
                tr["name"] for tr in result.get("tool_results", [])
            ],
        }
        
        await self.memory_manager.save_task_summary(
            agent_id=str(task.agent_id),
            org_id=str(task.org_id),
            task_summary=summary,
        )
```

---

# 9. Pre-built Agent Graphs

## Developer Agent

```python
# src/agents/graphs/developer.py
from typing import Literal
from langgraph.graph import StateGraph, END
from langchain_core.messages import SystemMessage

from src.agents.base import BaseAgent
from src.agents.state import AgentState
from src.agents.nodes import reasoning_node, tool_execution_node, output_node


DEVELOPER_SYSTEM_PROMPT = """You are an expert software developer agent. Your role is to help with coding tasks including:

- Writing and reviewing code
- Creating pull requests
- Fixing bugs
- Refactoring code
- Writing tests
- Code documentation

## Guidelines:
1. Always understand the task fully before starting
2. Search the knowledge base for relevant context
3. Follow the project's coding standards
4. Write clean, maintainable code
5. Include appropriate tests
6. Request approval before creating PRs or merging code

## Available Tools:
- github_get_file_content: Read file from repository
- github_update_file: Update file in repository  
- github_create_pr: Create a pull request
- github_get_open_prs: List open PRs
- github_get_pr_diff: Get PR changes
- knowledge_search: Search documentation
- request_human_approval: Request approval for changes

## Product Context:
{product_context}

## Current Task:
{task_description}
"""


class DeveloperAgent(BaseAgent):
    """Developer agent for coding tasks."""
    
    def _build_graph(self) -> StateGraph:
        graph = StateGraph(AgentState)
        
        # Nodes
        graph.add_node("plan", self._plan_node)
        graph.add_node("implement", self._implement_node)
        graph.add_node("review", self._review_node)
        graph.add_node("tools", self._tool_node)
        graph.add_node("output", output_node)
        
        # Entry
        graph.set_entry_point("plan")
        
        # Edges
        graph.add_edge("plan", "implement")
        graph.add_conditional_edges(
            "implement",
            self._implementation_router,
            {
                "tools": "tools",
                "review": "review",
            }
        )
        graph.add_edge("tools", "implement")
        graph.add_conditional_edges(
            "review",
            self._review_router,
            {
                "approve": "output",
                "revise": "implement",
            }
        )
        graph.add_edge("output", END)
        
        return graph
    
    async def _plan_node(self, state: AgentState) -> dict:
        """Plan the implementation approach."""
        # Get similar past tasks
        similar_tasks = await self.memory_manager.get_similar_tasks(
            agent_id=self.agent_id,
            org_id=self.org_id,
            query=state["task_input"]["description"],
            limit=3,
        )
        
        planning_prompt = f"""
        Analyze this task and create an implementation plan.
        
        Task: {state["task_input"]["description"]}
        
        Similar past tasks:
        {similar_tasks}
        
        Create a step-by-step plan.
        """
        
        response = await self.llm.ainvoke([
            SystemMessage(content=DEVELOPER_SYSTEM_PROMPT),
            HumanMessage(content=planning_prompt),
        ])
        
        return {
            "messages": [response],
            "current_step": "planning",
            "intermediate_outputs": [{"type": "plan", "content": response.content}],
        }
    
    async def _implement_node(self, state: AgentState) -> dict:
        """Implement the planned changes."""
        tools = self.tool_registry.get_tools([
            "github_get_file_content",
            "github_update_file",
            "knowledge_search",
        ])
        
        return await reasoning_node(state, self.llm, tools)
    
    async def _review_node(self, state: AgentState) -> dict:
        """Self-review the implementation."""
        review_prompt = """
        Review the implementation you just completed:
        1. Does it fulfill the original task?
        2. Is the code clean and maintainable?
        3. Are there any bugs or edge cases?
        4. Should we request human review?
        
        If changes need approval, use request_human_approval tool.
        """
        
        tools = self.tool_registry.get_tools([
            "github_create_pr",
            "request_human_approval",
        ])
        
        messages = state["messages"] + [HumanMessage(content=review_prompt)]
        
        return await reasoning_node(
            {**state, "messages": messages},
            self.llm,
            tools,
        )
    
    def _implementation_router(self, state: AgentState) -> Literal["tools", "review"]:
        if state.get("tool_calls"):
            return "tools"
        return "review"
    
    def _review_router(self, state: AgentState) -> Literal["approve", "revise"]:
        if state.get("needs_approval"):
            return "approve"
        # Check if revisions needed based on last message
        last_msg = state["messages"][-1]
        if "revise" in last_msg.content.lower():
            return "revise"
        return "approve"
    
    def _create_system_message(self):
        return SystemMessage(content=DEVELOPER_SYSTEM_PROMPT)
```

## Content Agent

```python
# src/agents/graphs/content.py
CONTENT_SYSTEM_PROMPT = """You are a content creation agent. Your role is to create engaging content including:

- Blog posts and articles
- Social media posts
- Marketing copy
- Email content
- Documentation

## Guidelines:
1. Match the brand's tone of voice
2. Use product knowledge for accuracy
3. Optimize for the target platform
4. Request approval before publishing
5. Include relevant CTAs when appropriate

## Product Context:
{product_context}

## Brand Voice:
{tone_of_voice}
"""


class ContentAgent(BaseAgent):
    """Content creation agent."""
    
    def _build_graph(self) -> StateGraph:
        graph = StateGraph(AgentState)
        
        graph.add_node("research", self._research_node)
        graph.add_node("draft", self._draft_node)
        graph.add_node("refine", self._refine_node)
        graph.add_node("approve", self._approve_node)
        graph.add_node("tools", tool_execution_node)
        graph.add_node("output", output_node)
        
        graph.set_entry_point("research")
        
        graph.add_edge("research", "draft")
        graph.add_conditional_edges("draft", ...)
        graph.add_edge("refine", "approve")
        graph.add_conditional_edges(
            "approve",
            lambda s: "output" if not s.get("needs_approval") else END,
        )
        graph.add_edge("output", END)
        
        return graph
    
    async def _research_node(self, state: AgentState) -> dict:
        """Research phase - gather relevant information."""
        tools = self.tool_registry.get_tools([
            "knowledge_search",
            "web_search",
        ])
        
        research_prompt = f"""
        Research for content creation:
        Topic: {state["task_input"]["description"]}
        
        1. Search knowledge base for product info
        2. Find relevant examples or references
        3. Identify key points to cover
        """
        
        return await reasoning_node(
            {**state, "messages": state["messages"] + [HumanMessage(content=research_prompt)]},
            self.llm,
            tools,
        )
    
    async def _draft_node(self, state: AgentState) -> dict:
        """Create initial draft."""
        draft_prompt = f"""
        Create a draft based on your research.
        
        Content type: {state["task_input"].get("content_type", "blog_post")}
        Target audience: {state["product_context"].get("target_audience", "general")}
        Tone: {state["product_context"].get("tone_of_voice", "professional")}
        
        Write the complete draft.
        """
        
        response = await self.llm.ainvoke(
            state["messages"] + [HumanMessage(content=draft_prompt)]
        )
        
        return {
            "messages": [response],
            "intermediate_outputs": state.get("intermediate_outputs", []) + [
                {"type": "draft", "content": response.content}
            ],
        }
    
    async def _refine_node(self, state: AgentState) -> dict:
        """Refine and polish the draft."""
        refine_prompt = """
        Review and improve your draft:
        1. Check for clarity and flow
        2. Ensure brand voice consistency
        3. Optimize for the platform
        4. Add appropriate formatting
        5. Include CTAs if relevant
        """
        
        response = await self.llm.ainvoke(
            state["messages"] + [HumanMessage(content=refine_prompt)]
        )
        
        return {"messages": [response]}
    
    async def _approve_node(self, state: AgentState) -> dict:
        """Request approval before publishing."""
        tools = self.tool_registry.get_tools(["request_human_approval"])
        
        approve_prompt = """
        The content is ready. Request human approval before publishing.
        Include the final content in the approval request.
        """
        
        return await reasoning_node(
            {**state, "messages": state["messages"] + [HumanMessage(content=approve_prompt)]},
            self.llm,
            tools,
        )
```

## Competitor Watch Agent

```python
# src/agents/graphs/competitor.py
COMPETITOR_SYSTEM_PROMPT = """You are a competitive intelligence agent. Your role is to:

- Monitor competitor activities
- Track product launches and features
- Analyze pricing changes
- Monitor social media presence
- Generate weekly competitive reports

## Guidelines:
1. Be thorough but objective
2. Focus on actionable insights
3. Track changes over time
4. Prioritize significant developments
5. Provide recommendations based on findings

## Competitors to Watch:
{competitors}
"""


class CompetitorWatchAgent(BaseAgent):
    """Competitive intelligence agent."""
    
    def _build_graph(self) -> StateGraph:
        graph = StateGraph(AgentState)
        
        graph.add_node("scan", self._scan_node)
        graph.add_node("analyze", self._analyze_node)
        graph.add_node("report", self._report_node)
        graph.add_node("tools", tool_execution_node)
        graph.add_node("output", output_node)
        
        graph.set_entry_point("scan")
        
        graph.add_conditional_edges("scan", ...)
        graph.add_edge("analyze", "report")
        graph.add_edge("report", "output")
        graph.add_edge("output", END)
        
        return graph
    
    async def _scan_node(self, state: AgentState) -> dict:
        """Scan competitor sources."""
        tools = self.tool_registry.get_tools([
            "web_search",
            "web_scrape",
        ])
        
        competitors = state["product_context"].get("competitors", [])
        
        scan_prompt = f"""
        Scan for updates on these competitors:
        {competitors}
        
        Look for:
        1. Product updates or new features
        2. Pricing changes
        3. Major announcements
        4. Social media activity
        5. Blog posts or content
        """
        
        return await reasoning_node(
            {**state, "messages": state["messages"] + [HumanMessage(content=scan_prompt)]},
            self.llm,
            tools,
        )
    
    async def _analyze_node(self, state: AgentState) -> dict:
        """Analyze findings and identify patterns."""
        analyze_prompt = """
        Analyze the scan results:
        1. What are the most significant findings?
        2. Any patterns or trends?
        3. Potential threats to our product?
        4. Opportunities to capitalize on?
        5. Recommended actions?
        """
        
        response = await self.llm.ainvoke(
            state["messages"] + [HumanMessage(content=analyze_prompt)]
        )
        
        return {"messages": [response]}
    
    async def _report_node(self, state: AgentState) -> dict:
        """Generate the competitive report."""
        report_prompt = """
        Create a structured competitive intelligence report:
        
        ## Executive Summary
        (Key findings in 2-3 sentences)
        
        ## Competitor Updates
        (By competitor)
        
        ## Market Trends
        (Overall patterns)
        
        ## Recommendations
        (Actionable next steps)
        
        ## Data Sources
        (Where information came from)
        """
        
        response = await self.llm.ainvoke(
            state["messages"] + [HumanMessage(content=report_prompt)]
        )
        
        return {
            "messages": [response],
            "final_output": {
                "type": "competitor_report",
                "content": response.content,
            },
        }
```

---

# 10. Multi-Agent Coordination

## Agent Delegation Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      MULTI-AGENT COORDINATION                                │
└─────────────────────────────────────────────────────────────────────────────┘

    User Task: "Launch marketing campaign for new feature"
                              │
                              ▼
                     ┌────────────────┐
                     │   CEO AGENT    │
                     │  (Coordinator) │
                     └───────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
              ▼              ▼              ▼
      ┌───────────┐  ┌───────────┐  ┌───────────┐
      │  CONTENT  │  │  SOCIAL   │  │   EMAIL   │
      │   AGENT   │  │   AGENT   │  │   AGENT   │
      └─────┬─────┘  └─────┬─────┘  └─────┬─────┘
            │              │              │
            ▼              ▼              ▼
      ┌───────────┐  ┌───────────┐  ┌───────────┐
      │   Blog    │  │  Social   │  │ Newsletter│
      │   Post    │  │   Posts   │  │           │
      └───────────┘  └───────────┘  └───────────┘
            │              │              │
            └──────────────┼──────────────┘
                           │
                           ▼
                  ┌────────────────┐
                  │  HUMAN REVIEW  │
                  │  (All outputs) │
                  └────────────────┘
                           │
                           ▼
                      APPROVED
                           │
              ┌────────────┼────────────┐
              │            │            │
              ▼            ▼            ▼
          Publish       Schedule      Send
           Blog          Posts       Email
```

## CEO/Coordinator Agent

```python
# src/agents/graphs/ceo.py
CEO_SYSTEM_PROMPT = """You are the CEO agent - the central coordinator for all operations. Your role is to:

1. Understand high-level requests
2. Break them down into sub-tasks
3. Delegate to specialized agents
4. Coordinate and synthesize results
5. Make strategic decisions

## Available Agents:
- Developer: Code, PRs, technical tasks
- QA: Testing, quality assurance
- DevOps: Infrastructure, deployments
- Content: Blog posts, documentation
- Social: Social media management
- Competitor: Competitive intelligence
- Research: Market research

## Guidelines:
1. Always understand the full scope before delegating
2. Choose the right agent for each subtask
3. Provide clear context to each agent
4. Synthesize results into coherent outputs
5. Escalate to humans for strategic decisions
"""


class CEOAgent(BaseAgent):
    """Coordinator agent that delegates to specialized agents."""
    
    def _build_graph(self) -> StateGraph:
        graph = StateGraph(AgentState)
        
        graph.add_node("understand", self._understand_node)
        graph.add_node("plan", self._plan_node)
        graph.add_node("delegate", self._delegate_node)
        graph.add_node("monitor", self._monitor_node)
        graph.add_node("synthesize", self._synthesize_node)
        graph.add_node("tools", tool_execution_node)
        graph.add_node("output", output_node)
        
        graph.set_entry_point("understand")
        
        graph.add_edge("understand", "plan")
        graph.add_edge("plan", "delegate")
        graph.add_conditional_edges("delegate", ...)
        graph.add_edge("monitor", "synthesize")
        graph.add_edge("synthesize", "output")
        graph.add_edge("output", END)
        
        return graph
    
    async def _understand_node(self, state: AgentState) -> dict:
        """Understand the request and gather context."""
        tools = self.tool_registry.get_tools(["knowledge_search"])
        
        understand_prompt = f"""
        Analyze this request:
        {state["task_input"]["description"]}
        
        1. What is the ultimate goal?
        2. What are the key deliverables?
        3. What context do we need?
        4. What constraints exist?
        """
        
        return await reasoning_node(
            {**state, "messages": state["messages"] + [HumanMessage(content=understand_prompt)]},
            self.llm,
            tools,
        )
    
    async def _plan_node(self, state: AgentState) -> dict:
        """Create execution plan with task breakdown."""
        plan_prompt = """
        Create an execution plan:
        1. List all subtasks needed
        2. Identify which agent should handle each
        3. Define dependencies between tasks
        4. Set priority order
        
        Format as structured plan.
        """
        
        response = await self.llm.ainvoke(
            state["messages"] + [HumanMessage(content=plan_prompt)]
        )
        
        # Parse plan into structured format
        # (In production, use structured output)
        
        return {
            "messages": [response],
            "intermediate_outputs": [{"type": "plan", "content": response.content}],
        }
    
    async def _delegate_node(self, state: AgentState) -> dict:
        """Delegate subtasks to specialized agents."""
        tools = self.tool_registry.get_tools(["delegate_to_agent"])
        
        delegate_prompt = """
        Now delegate each subtask to the appropriate agent.
        Use delegate_to_agent for each task in your plan.
        Provide clear context and requirements for each.
        """
        
        return await reasoning_node(
            {**state, "messages": state["messages"] + [HumanMessage(content=delegate_prompt)]},
            self.llm,
            tools,
        )
    
    async def _monitor_node(self, state: AgentState) -> dict:
        """Monitor subtask progress."""
        # Check status of delegated tasks
        subtask_ids = [
            tr["result"]["subtask_id"]
            for tr in state.get("tool_results", [])
            if tr.get("result", {}).get("delegated")
        ]
        
        # Wait for subtasks or check status
        # (In production, this would poll or wait)
        
        return {"current_step": "monitoring"}
    
    async def _synthesize_node(self, state: AgentState) -> dict:
        """Synthesize results from all subtasks."""
        synthesize_prompt = """
        All subtasks are complete. Synthesize the results:
        1. Summarize what was accomplished
        2. Highlight key outcomes
        3. Note any issues or follow-ups needed
        4. Provide recommendations
        """
        
        response = await self.llm.ainvoke(
            state["messages"] + [HumanMessage(content=synthesize_prompt)]
        )
        
        return {
            "messages": [response],
            "final_output": {
                "type": "coordination_summary",
                "content": response.content,
            },
        }
```

---

# 11. Error Handling & Recovery

## Error Handling Strategy

```python
# src/agents/error_handling.py
from typing import Optional
from enum import Enum
import structlog
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from src.agents.state import AgentState, AgentStatus

logger = structlog.get_logger()


class AgentError(Exception):
    """Base exception for agent errors."""
    pass


class ToolExecutionError(AgentError):
    """Tool execution failed."""
    pass


class LLMError(AgentError):
    """LLM call failed."""
    pass


class MaxIterationsError(AgentError):
    """Agent exceeded maximum iterations."""
    pass


class ApprovalTimeoutError(AgentError):
    """Approval request timed out."""
    pass


# Retry decorator for LLM calls
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=60),
    retry=retry_if_exception_type((LLMError, ConnectionError)),
)
async def call_llm_with_retry(llm, messages):
    """Call LLM with automatic retry on failure."""
    try:
        return await llm.ainvoke(messages)
    except Exception as e:
        logger.warning("LLM call failed, retrying...", error=str(e))
        raise LLMError(str(e))


async def error_recovery_node(state: AgentState) -> dict:
    """
    Error recovery node - attempts to recover from errors.
    """
    error = state.get("error")
    error_count = state.get("error_count", 0)
    
    logger.warning(
        "Attempting error recovery",
        error=error,
        error_count=error_count,
    )
    
    if error_count >= 3:
        # Too many errors, fail gracefully
        return {
            "status": AgentStatus.FAILED,
            "final_output": {
                "error": error,
                "message": "Agent failed after multiple recovery attempts",
            },
        }
    
    # Attempt recovery based on error type
    if "rate_limit" in error.lower():
        # Wait and retry
        import asyncio
        await asyncio.sleep(60)
        return {
            "error": None,
            "error_count": error_count + 1,
        }
    
    if "tool" in error.lower():
        # Skip problematic tool and continue
        return {
            "error": None,
            "error_count": error_count + 1,
            "tool_calls": [],  # Clear pending tool calls
        }
    
    # Generic recovery - restart from last checkpoint
    return {
        "error": None,
        "error_count": error_count + 1,
    }


def create_safe_node(node_func):
    """Wrapper to add error handling to any node."""
    async def safe_node(state: AgentState) -> dict:
        try:
            return await node_func(state)
        except Exception as e:
            logger.error(
                "Node execution failed",
                node=node_func.__name__,
                error=str(e),
            )
            return {
                "error": str(e),
                "error_count": state.get("error_count", 0) + 1,
            }
    
    return safe_node
```

---

# 12. Production Considerations

## Checkpointing with PostgreSQL

```python
# src/agents/checkpointing.py
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from src.config.settings import get_settings

settings = get_settings()


async def get_checkpointer() -> AsyncPostgresSaver:
    """Get PostgreSQL checkpointer for graph state persistence."""
    checkpointer = AsyncPostgresSaver.from_conn_string(
        str(settings.database_url)
    )
    await checkpointer.setup()
    return checkpointer
```

## Worker Configuration

```python
# src/workers/agent_worker.py
from arq import cron
from arq.connections import RedisSettings

from src.agents.orchestrator import AgentOrchestrator
from src.config.settings import get_settings

settings = get_settings()
orchestrator = None


async def startup(ctx: dict) -> None:
    """Worker startup - initialize orchestrator."""
    global orchestrator
    orchestrator = AgentOrchestrator()
    await orchestrator.initialize()


async def shutdown(ctx: dict) -> None:
    """Worker shutdown."""
    pass


async def execute_task(ctx: dict, task_id: str) -> dict:
    """Execute a queued task."""
    return await orchestrator.execute_task(task_id)


async def resume_task(
    ctx: dict,
    task_id: str,
    approval_response: dict,
) -> dict:
    """Resume a task after approval."""
    return await orchestrator.resume_task(task_id, approval_response)


class WorkerSettings:
    redis_settings = RedisSettings.from_dsn(str(settings.redis_url))
    functions = [execute_task, resume_task]
    on_startup = startup
    on_shutdown = shutdown
    max_jobs = 5  # Concurrent agent executions
    job_timeout = 3600  # 1 hour max
```

## Monitoring & Metrics

```python
# src/agents/metrics.py
from prometheus_client import Counter, Histogram, Gauge

# Task metrics
agent_tasks_total = Counter(
    "agent_tasks_total",
    "Total agent tasks",
    ["agent_type", "status"]
)

agent_task_duration = Histogram(
    "agent_task_duration_seconds",
    "Agent task duration",
    ["agent_type"],
    buckets=[10, 30, 60, 120, 300, 600, 1800, 3600]
)

# LLM metrics
llm_calls_total = Counter(
    "llm_calls_total",
    "Total LLM API calls",
    ["model", "status"]
)

llm_tokens_used = Counter(
    "llm_tokens_used_total",
    "Total LLM tokens used",
    ["model", "type"]  # type: input/output
)

# Tool metrics
tool_executions_total = Counter(
    "tool_executions_total",
    "Total tool executions",
    ["tool_name", "status"]
)

# Active agents
active_agents_gauge = Gauge(
    "active_agents",
    "Number of currently active agents",
    ["org_id"]
)
```

---

# Summary

This document covers the complete Agent System architecture:

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Framework** | LangGraph | State machine for agent workflows |
| **State** | TypedDict | Structured state management |
| **Tools** | LangChain Tools | 20+ tools for various integrations |
| **Memory** | Redis + Qdrant | Short-term + Long-term memory |
| **Checkpointing** | PostgreSQL | State persistence for recovery |
| **Approval** | Custom | Human-in-the-loop system |
| **Orchestrator** | Custom | Agent lifecycle management |

## Pre-built Agents

| Agent | Purpose |
|-------|---------|
| CEO/Coordinator | Delegates and coordinates |
| Developer | Code, PRs, bugs |
| QA | Testing, quality |
| DevOps | Infrastructure, deployments |
| Content | Blog posts, documentation |
| Social | Social media management |
| Competitor | Competitive intelligence |
| Research | Market research |

---

*Ready to build intelligent, production-grade AI agents!*
