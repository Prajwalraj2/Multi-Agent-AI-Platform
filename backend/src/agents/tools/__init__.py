"""
Agent Tools Package.

WHAT:
    Collection of tools available to AI agents for
    interacting with the system and external services.

WHY:
    - Capabilities: Give agents the ability to take action
    - Safety: Controlled interface to system functions
    - Extensibility: Easy to add new tools

TOOL CATEGORIES:
    - Knowledge: RAG search, memory, web search
    - Approval: Human-in-the-loop
    - Task: Task management, delegation
    - Code: Code analysis, generation, review
    - Content: Content generation and editing
    - Integration: External services (GitHub, Slack, etc.)
"""

from src.agents.tools.registry import (
    ToolRegistry,
    ToolCategory,
    ToolDefinition,
    tool_registry,
    register_tool,
)

from src.agents.tools.knowledge import (
    knowledge_search,
    memory_search,
    save_to_memory,
)

from src.agents.tools.approval import (
    request_human_approval,
    format_approval_summary,
)

from src.agents.tools.task import (
    delegate_task,
    get_task_status,
    create_followup_task,
    report_progress,
)

from src.agents.tools.code import (
    analyze_code,
    generate_code,
    review_code,
    suggest_tests,
    explain_code,
)

from src.agents.tools.content import (
    generate_blog_post,
    generate_social_post,
    generate_email,
    seo_analyze,
    improve_content,
)

from src.agents.tools.strategy import (
    analyze_request,
    create_execution_plan,
    prioritize_tasks,
    synthesize_results,
)

from src.agents.tools.web import (
    web_search,
    fetch_url,
    research_topic,
)

__all__ = [
    # Registry
    "ToolRegistry",
    "ToolCategory",
    "ToolDefinition",
    "tool_registry",
    "register_tool",
    
    # Knowledge tools
    "knowledge_search",
    "memory_search",
    "save_to_memory",
    
    # Approval tools
    "request_human_approval",
    "format_approval_summary",
    
    # Task tools
    "delegate_task",
    "get_task_status",
    "create_followup_task",
    "report_progress",
    
    # Code tools
    "analyze_code",
    "generate_code",
    "review_code",
    "suggest_tests",
    "explain_code",
    
    # Content tools
    "generate_blog_post",
    "generate_social_post",
    "generate_email",
    "seo_analyze",
    "improve_content",
    
    # Strategy tools
    "analyze_request",
    "create_execution_plan",
    "prioritize_tasks",
    "synthesize_results",
    
    # Web tools
    "web_search",
    "fetch_url",
    "research_topic",
]


def get_all_tools() -> list:
    """Get all registered tools."""
    return tool_registry.get_tools()


def get_tools_by_category(category: ToolCategory) -> list:
    """Get tools filtered by category."""
    return tool_registry.get_tools(categories=[category])
