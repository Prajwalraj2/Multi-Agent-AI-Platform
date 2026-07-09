"""
Strategy Tools - Tools for strategic planning and coordination.

WHAT:
    Tools that help agents with strategic tasks:
    - Analyze complex requests
    - Create execution plans
    - Prioritize tasks
    - Synthesize results

WHY:
    - Clarity: Break down complex requests
    - Planning: Create structured approaches
    - Efficiency: Optimize task execution
    - Quality: Ensure complete solutions

WHAT IT DOES:
    - analyze_request: Understand complex tasks
    - create_execution_plan: Structure multi-step work
    - prioritize_tasks: Order tasks by importance
    - synthesize_results: Combine multiple outputs
"""

from typing import Optional, List, Dict, Any
import structlog
from langchain_core.tools import tool

from src.agents.tools.registry import register_tool, ToolCategory

logger = structlog.get_logger()


@tool
@register_tool(category=ToolCategory.TASK)
def analyze_request(
    request: str,
    context: Optional[str] = None,
    constraints: Optional[List[str]] = None,
) -> str:
    """
    Analyze a complex request to understand its components and requirements.
    
    Use this tool when you receive a complex or multi-part request
    that needs to be broken down before execution.
    
    Args:
        request: The original request or task description
        context: Additional context about the situation (optional)
        constraints: Any limitations or requirements (optional)
        
    Returns:
        Structured analysis of the request
    """
    logger.debug("Analyzing request", request_length=len(request))
    
    constraints_str = "\n".join(f"- {c}" for c in constraints) if constraints else "None specified"
    
    prompt = f"""
REQUEST ANALYSIS
================

ORIGINAL REQUEST:
{request}

CONTEXT:
{context or 'No additional context provided'}

CONSTRAINTS:
{constraints_str}

Please analyze and provide:

1. REQUEST UNDERSTANDING
   - What is being asked?
   - Who is the requester/stakeholder?
   - What is the expected outcome?

2. SCOPE ASSESSMENT
   - Is this a single task or multiple tasks?
   - What are the main components?
   - What expertise is needed?

3. REQUIREMENTS IDENTIFICATION
   - Explicit requirements stated
   - Implicit requirements inferred
   - Quality expectations

4. RISK ASSESSMENT
   - Potential challenges
   - Dependencies on external factors
   - Areas of uncertainty

5. AGENT RECOMMENDATIONS
   - Which specialized agents are needed?
   - What should each agent handle?

6. SUCCESS CRITERIA
   - How will we know when this is complete?
   - What defines success?

The agent will provide detailed analysis through reasoning.
"""
    
    return prompt


@tool
@register_tool(category=ToolCategory.TASK)
def create_execution_plan(
    objective: str,
    available_agents: Optional[List[str]] = None,
    deadline: Optional[str] = None,
    priority: str = "medium",
) -> str:
    """
    Create a structured execution plan for achieving an objective.
    
    Use this tool to create a step-by-step plan that can involve
    multiple agents and tasks.
    
    Args:
        objective: The main goal to achieve
        available_agents: List of agent types available (e.g., ["developer", "content"])
        deadline: When this needs to be completed (optional)
        priority: Priority level - "low", "medium", "high", "critical"
        
    Returns:
        Detailed execution plan with phases and tasks
    """
    logger.debug("Creating execution plan", objective=objective[:50], priority=priority)
    
    agents = available_agents or ["developer", "content", "general"]
    agents_str = ", ".join(agents)
    
    prompt = f"""
EXECUTION PLAN REQUEST
======================

OBJECTIVE:
{objective}

AVAILABLE AGENTS: {agents_str}
PRIORITY: {priority}
DEADLINE: {deadline or 'Not specified'}

Please create an execution plan with:

1. EXECUTIVE SUMMARY
   - One paragraph overview of the approach

2. PHASES
   For each phase:
   - Phase name and description
   - Tasks within this phase
   - Dependencies from previous phases
   - Estimated effort

3. TASK BREAKDOWN
   For each task:
   - Task ID and title
   - Assigned agent type
   - Specific deliverable
   - Success criteria
   - Priority (critical path or not)

4. DEPENDENCIES
   - What must happen before what
   - Critical path identification
   - Parallel execution opportunities

5. RISK MITIGATION
   - Identified risks
   - Mitigation strategies
   - Fallback plans

6. CHECKPOINTS
   - When to review progress
   - Decision points
   - Approval gates

EXAMPLE FORMAT:
Phase 1: Research & Planning
  Task 1.1: [general] Gather requirements - 1h
  Task 1.2: [general] Research competitors - 2h

Phase 2: Development
  Task 2.1: [developer] Create API endpoints - 4h
  Task 2.2: [developer] Write tests - 2h
  (depends on 2.1)

Phase 3: Content
  Task 3.1: [content] Write documentation - 2h
  (depends on 2.1)

The agent will provide the actual plan through reasoning.
"""
    
    return prompt


@tool
@register_tool(category=ToolCategory.TASK)
def prioritize_tasks(
    tasks: List[Dict[str, Any]],
    criteria: str = "urgency_importance",
) -> str:
    """
    Prioritize a list of tasks based on specified criteria.
    
    Use this tool when you have multiple tasks and need to
    determine the optimal execution order.
    
    Args:
        tasks: List of tasks with title and details
        criteria: Prioritization method - "urgency_importance", "dependencies", "value"
        
    Returns:
        Prioritized task list with reasoning
    """
    logger.debug("Prioritizing tasks", task_count=len(tasks), criteria=criteria)
    
    tasks_str = "\n".join(
        f"- {t.get('title', 'Untitled')}: {t.get('description', 'No description')}"
        for t in tasks
    )
    
    prompt = f"""
TASK PRIORITIZATION REQUEST
===========================

TASKS TO PRIORITIZE:
{tasks_str}

PRIORITIZATION CRITERIA: {criteria}

Please prioritize using the following framework:

{"URGENCY-IMPORTANCE MATRIX (Eisenhower):" if criteria == "urgency_importance" else ""}
{"1. Urgent + Important: Do first" if criteria == "urgency_importance" else ""}
{"2. Important + Not Urgent: Schedule" if criteria == "urgency_importance" else ""}
{"3. Urgent + Not Important: Delegate" if criteria == "urgency_importance" else ""}
{"4. Neither: Eliminate or defer" if criteria == "urgency_importance" else ""}

{"DEPENDENCY-BASED:" if criteria == "dependencies" else ""}
{"1. Tasks with no dependencies first" if criteria == "dependencies" else ""}
{"2. Critical path tasks next" if criteria == "dependencies" else ""}
{"3. Tasks that unblock others" if criteria == "dependencies" else ""}

{"VALUE-BASED:" if criteria == "value" else ""}
{"1. Highest value tasks first" if criteria == "value" else ""}
{"2. Quick wins (high value, low effort)" if criteria == "value" else ""}
{"3. Long-term value builders" if criteria == "value" else ""}

PROVIDE:
1. Prioritized list (1 = highest priority)
2. Reasoning for each priority
3. Recommended execution approach
4. Any tasks that could be parallel

The agent will provide prioritization through reasoning.
"""
    
    return prompt


@tool
@register_tool(category=ToolCategory.TASK)
def synthesize_results(
    results: List[Dict[str, Any]],
    original_objective: str,
    format_type: str = "summary",
) -> str:
    """
    Synthesize results from multiple tasks or agents into a cohesive output.
    
    Use this tool when you have outputs from multiple sources
    that need to be combined into a final deliverable.
    
    Args:
        results: List of results from different tasks/agents
        original_objective: The original goal these results address
        format_type: Output format - "summary", "report", "action_items"
        
    Returns:
        Synthesized results in the requested format
    """
    logger.debug("Synthesizing results", result_count=len(results), format=format_type)
    
    results_str = "\n\n".join(
        f"SOURCE: {r.get('source', 'Unknown')}\n"
        f"TASK: {r.get('task', 'Unknown')}\n"
        f"OUTPUT: {r.get('output', 'No output')}"
        for r in results
    )
    
    prompt = f"""
RESULT SYNTHESIS REQUEST
========================

ORIGINAL OBJECTIVE:
{original_objective}

RESULTS TO SYNTHESIZE:
{results_str}

OUTPUT FORMAT: {format_type}

{"SUMMARY FORMAT:" if format_type == "summary" else ""}
{"- Executive summary (2-3 paragraphs)" if format_type == "summary" else ""}
{"- Key findings" if format_type == "summary" else ""}
{"- Overall outcome" if format_type == "summary" else ""}

{"REPORT FORMAT:" if format_type == "report" else ""}
{"1. Executive Summary" if format_type == "report" else ""}
{"2. Background & Objective" if format_type == "report" else ""}
{"3. Methodology (what each agent did)" if format_type == "report" else ""}
{"4. Findings (per source)" if format_type == "report" else ""}
{"5. Analysis & Insights" if format_type == "report" else ""}
{"6. Recommendations" if format_type == "report" else ""}
{"7. Next Steps" if format_type == "report" else ""}

{"ACTION ITEMS FORMAT:" if format_type == "action_items" else ""}
{"- Immediate actions required" if format_type == "action_items" else ""}
{"- Owner for each action" if format_type == "action_items" else ""}
{"- Timeline" if format_type == "action_items" else ""}
{"- Success criteria" if format_type == "action_items" else ""}

SYNTHESIS SHOULD:
1. Identify common themes across results
2. Resolve any conflicts or contradictions
3. Highlight key achievements
4. Note gaps or missing elements
5. Provide actionable conclusions

The agent will synthesize through reasoning.
"""
    
    return prompt
