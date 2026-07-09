"""
LangGraph Node Functions - Core execution units of the agent.

WHAT:
    Node functions that perform specific tasks in the agent's
    execution graph. Each node takes state, processes it, and
    returns updated state.

WHY:
    - Modularity: Each node does one thing well
    - Testability: Nodes can be tested in isolation
    - Debugging: Easy to trace which node caused issues
    - Flexibility: Nodes can be reordered/rewired

WHAT IT DOES:
    - reasoning_node: LLM thinks and decides next action
    - tool_execution_node: Executes tool calls
    - output_node: Formats and validates final output
    - approval_request_node: Prepares human-in-the-loop request
"""

from typing import Any, Callable
from datetime import datetime
import json
import structlog

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage,
    ToolMessage,
)

from src.agents.state import (
    AgentState,
    ExecutionStatus,
    ToolCall,
    ToolResult,
    ApprovalRequest,
)
from src.config.settings import get_settings

logger = structlog.get_logger()
settings = get_settings()


def reasoning_node(agent) -> Callable[[AgentState], AgentState]:
    """
    Create the reasoning node for an agent.
    
    The reasoning node is where the LLM "thinks":
    - Analyzes the current state
    - Decides what to do next
    - May call tools or produce output
    
    Args:
        agent: The BaseAgent instance (to access LLM and tools)
        
    Returns:
        Node function that takes and returns AgentState
    """
    
    async def node(state: AgentState) -> AgentState:
        """
        Execute reasoning step.
        
        1. Build messages for LLM
        2. Call LLM with tools bound
        3. Parse response (tool calls or completion)
        4. Update state accordingly
        """
        logger.debug(
            "Reasoning node started",
            agent_id=state.get("agent_id"),
            iteration=state.get("iteration", 0),
        )
        
        # Increment iteration
        iteration = state.get("iteration", 0) + 1
        
        # Check max iterations
        if iteration > state.get("max_iterations", 15):
            return {
                **state,
                "iteration": iteration,
                "status": ExecutionStatus.FAILED,
                "error": "Maximum iterations exceeded",
            }
        
        # Build messages for the LLM
        messages = _build_messages(agent, state)
        
        # Get tools and bind to LLM
        tools = agent.get_available_tools()
        llm_with_tools = agent.llm.bind_tools(tools) if tools else agent.llm
        
        try:
            # Call LLM
            response = await llm_with_tools.ainvoke(messages)
            
            # Track token usage (estimate from response)
            tokens_used = state.get("tokens_used", 0)
            if hasattr(response, "usage_metadata") and response.usage_metadata:
                tokens_used += response.usage_metadata.get("total_tokens", 0)
            
            # Check if LLM wants to use tools
            if response.tool_calls:
                tool_calls = [
                    ToolCall(
                        id=tc["id"],
                        name=tc["name"],
                        arguments=tc["args"],
                    )
                    for tc in response.tool_calls
                ]
                
                logger.debug(
                    "LLM requested tool calls",
                    agent_id=state.get("agent_id"),
                    tools=[tc["name"] for tc in tool_calls],
                )
                
                return {
                    **state,
                    "messages": [response],  # Add AI message with tool calls
                    "tool_calls": tool_calls,
                    "iteration": iteration,
                    "current_step": "reasoning",
                    "tokens_used": tokens_used,
                }
            
            # No tool calls - LLM has a response
            # Check if it's a completion or needs approval
            content = response.content
            
            # Parse for approval requests (LLM should format these specially)
            if _is_approval_request(content):
                approval_req = _parse_approval_request(content)
                return {
                    **state,
                    "messages": [response],
                    "tool_calls": [],
                    "iteration": iteration,
                    "current_step": "reasoning",
                    "needs_approval": True,
                    "approval_request": approval_req,
                    "status": ExecutionStatus.WAITING_APPROVAL,
                    "tokens_used": tokens_used,
                }
            
            # Regular completion
            return {
                **state,
                "messages": [response],
                "tool_calls": [],
                "iteration": iteration,
                "current_step": "reasoning",
                "status": ExecutionStatus.COMPLETED,
                "final_output": {"response": content},
                "tokens_used": tokens_used,
            }
            
        except Exception as e:
            logger.error(
                "Reasoning node failed",
                agent_id=state.get("agent_id"),
                error=str(e),
            )
            error_count = state.get("error_count", 0) + 1
            
            return {
                **state,
                "iteration": iteration,
                "current_step": "reasoning",
                "error": str(e),
                "error_count": error_count,
                "status": ExecutionStatus.FAILED,
            }
    
    return node


def tool_execution_node(agent) -> Callable[[AgentState], AgentState]:
    """
    Create the tool execution node for an agent.
    
    This node executes tool calls requested by the LLM
    and adds results back to the conversation.
    
    Args:
        agent: The BaseAgent instance (to access tools)
        
    Returns:
        Node function that takes and returns AgentState
    """
    
    async def node(state: AgentState) -> AgentState:
        """
        Execute pending tool calls.
        
        1. Get pending tool calls
        2. Execute each tool
        3. Collect results
        4. Add ToolMessages to conversation
        """
        tool_calls = state.get("tool_calls", [])
        
        if not tool_calls:
            return {
                **state,
                "current_step": "tool_execution",
            }
        
        logger.debug(
            "Tool execution started",
            agent_id=state.get("agent_id"),
            tool_count=len(tool_calls),
        )
        
        tools = {tool.name: tool for tool in agent.get_available_tools()}
        results = []
        tool_messages = []
        
        for tc in tool_calls:
            tool_name = tc.get("name")
            tool_args = tc.get("arguments", {})
            tool_id = tc.get("id")
            
            try:
                # Get the tool function
                tool = tools.get(tool_name)
                if not tool:
                    raise ValueError(f"Unknown tool: {tool_name}")
                
                # Execute the tool
                logger.debug(
                    "Executing tool",
                    tool=tool_name,
                    args=tool_args,
                )
                
                # Tools can be sync or async
                if hasattr(tool, "ainvoke"):
                    result = await tool.ainvoke(tool_args)
                else:
                    result = tool.invoke(tool_args)
                
                results.append(
                    ToolResult(
                        tool_call_id=tool_id,
                        name=tool_name,
                        result=result,
                        error=None,
                    )
                )
                
                # Create ToolMessage for LLM
                tool_messages.append(
                    ToolMessage(
                        content=str(result),
                        tool_call_id=tool_id,
                        name=tool_name,
                    )
                )
                
                logger.debug(
                    "Tool executed successfully",
                    tool=tool_name,
                )
                
            except Exception as e:
                logger.error(
                    "Tool execution failed",
                    tool=tool_name,
                    error=str(e),
                )
                
                results.append(
                    ToolResult(
                        tool_call_id=tool_id,
                        name=tool_name,
                        result=None,
                        error=str(e),
                    )
                )
                
                tool_messages.append(
                    ToolMessage(
                        content=f"Error: {str(e)}",
                        tool_call_id=tool_id,
                        name=tool_name,
                    )
                )
        
        return {
            **state,
            "messages": tool_messages,  # Append tool results to messages
            "tool_calls": [],  # Clear pending calls
            "tool_results": state.get("tool_results", []) + results,
            "current_step": "tool_execution",
        }
    
    return node


def output_node(agent) -> Callable[[AgentState], AgentState]:
    """
    Create the output node for an agent.
    
    This node formats and validates the final output
    before completing the task.
    
    Args:
        agent: The BaseAgent instance
        
    Returns:
        Node function that takes and returns AgentState
    """
    
    async def node(state: AgentState) -> AgentState:
        """
        Format and validate final output.
        
        1. Check if we have a final output
        2. Format it properly
        3. Mark task as completed
        """
        logger.debug(
            "Output node started",
            agent_id=state.get("agent_id"),
        )
        
        final_output = state.get("final_output")
        
        if not final_output:
            # Try to extract from last message
            messages = state.get("messages", [])
            if messages:
                last_message = messages[-1]
                if hasattr(last_message, "content"):
                    final_output = {"response": last_message.content}
        
        return {
            **state,
            "status": ExecutionStatus.COMPLETED,
            "current_step": "output",
            "final_output": final_output or {"response": "Task completed with no output"},
            "completed_at": datetime.utcnow().isoformat(),
        }
    
    return node


def approval_request_node(agent) -> Callable[[AgentState], AgentState]:
    """
    Create the approval request node for an agent.
    
    This node prepares a human-in-the-loop approval request
    and pauses the agent execution.
    
    Args:
        agent: The BaseAgent instance
        
    Returns:
        Node function that takes and returns AgentState
    """
    
    async def node(state: AgentState) -> AgentState:
        """
        Prepare approval request and pause execution.
        
        The graph will end here, and the task will be saved
        in WAITING_APPROVAL status. When the user responds,
        the agent will be resumed.
        """
        logger.info(
            "Approval request node",
            agent_id=state.get("agent_id"),
            task_id=state.get("task_id"),
            approval_type=state.get("approval_request", {}).get("type"),
        )
        
        return {
            **state,
            "status": ExecutionStatus.WAITING_APPROVAL,
            "current_step": "approval_request",
        }
    
    return node


def _build_messages(agent, state: AgentState) -> list:
    """
    Build the message list for LLM invocation.
    
    Constructs:
    - System message with agent instructions
    - Context about the task
    - Conversation history
    
    Args:
        agent: The BaseAgent instance
        state: Current agent state
        
    Returns:
        List of messages for LLM
    """
    messages = []
    
    # System prompt with agent instructions
    system_prompt = agent.get_system_prompt()
    
    # Add context about current task
    task_input = state.get("task_input", {})
    task_context = f"""

CURRENT TASK:
Title: {task_input.get('title', 'Unknown')}
Description: {task_input.get('description', 'No description')}
Type: {state.get('task_type', 'manual')}
"""
    
    # Add product context if available
    product_context = state.get("product_context", {})
    if product_context:
        task_context += f"""
PRODUCT CONTEXT:
{json.dumps(product_context, indent=2)}
"""
    
    # Add relevant documents from RAG
    relevant_docs = state.get("relevant_documents", [])
    if relevant_docs:
        task_context += """
RELEVANT KNOWLEDGE:
"""
        for doc in relevant_docs[:5]:  # Limit to top 5
            task_context += f"- {doc.get('content', '')[:500]}\n"
    
    # Add similar past tasks (episodic memory)
    similar_tasks = state.get("similar_tasks", [])
    if similar_tasks:
        task_context += """
SIMILAR PAST TASKS:
"""
        for task in similar_tasks[:3]:  # Limit to top 3
            task_context += f"- {task.get('description', '')}: {task.get('outcome', '')}\n"
    
    messages.append(SystemMessage(content=system_prompt + task_context))
    
    # Add conversation history
    for msg in state.get("messages", []):
        messages.append(msg)
    
    # If this is the first iteration, add the initial user message
    if state.get("iteration", 0) == 0:
        user_input = task_input.get("description", "Execute the task")
        if task_input.get("input_data"):
            user_input += f"\n\nInput data:\n{json.dumps(task_input['input_data'], indent=2)}"
        messages.append(HumanMessage(content=user_input))
    
    return messages


def _is_approval_request(content: str) -> bool:
    """
    Check if LLM response contains an approval request.
    
    LLMs should use a special format like:
    [APPROVAL_REQUIRED]
    type: content_publish
    title: Publish blog post
    ...
    [/APPROVAL_REQUIRED]
    
    Args:
        content: LLM response content
        
    Returns:
        True if approval is requested
    """
    if not content:
        return False
    return "[APPROVAL_REQUIRED]" in content


def _parse_approval_request(content: str) -> ApprovalRequest:
    """
    Parse approval request from LLM response.
    
    Args:
        content: LLM response content
        
    Returns:
        Parsed ApprovalRequest
    """
    # Extract between markers
    start = content.find("[APPROVAL_REQUIRED]")
    end = content.find("[/APPROVAL_REQUIRED]")
    
    if start == -1 or end == -1:
        return ApprovalRequest(
            type="unknown",
            title="Approval Required",
            description=content,
            data={},
            options=["approve", "reject"],
            urgency="medium",
        )
    
    block = content[start + len("[APPROVAL_REQUIRED]"):end].strip()
    
    # Parse the block (simple key: value format)
    lines = block.split("\n")
    data = {}
    for line in lines:
        if ":" in line:
            key, value = line.split(":", 1)
            data[key.strip().lower()] = value.strip()
    
    return ApprovalRequest(
        type=data.get("type", "unknown"),
        title=data.get("title", "Approval Required"),
        description=data.get("description", ""),
        data={"raw": data},
        options=data.get("options", "approve,reject").split(","),
        urgency=data.get("urgency", "medium"),
    )
