"""
Tool Registry - Central registration and management of agent tools.

WHAT:
    A registry system for managing tools available to agents.
    Tools are registered by category and can be filtered
    based on agent permissions.

WHY:
    - Centralization: All tools defined in one place
    - Permission Control: Filter tools by agent capabilities
    - Discovery: Agents can see what tools are available
    - Extensibility: Easy to add new tools

WHAT IT DOES:
    - Registers tools with metadata
    - Filters tools by category/permission
    - Provides tool documentation for LLMs
"""

from typing import Any, Callable, Optional
from dataclasses import dataclass, field
from enum import Enum
import structlog

logger = structlog.get_logger()


class ToolCategory(str, Enum):
    """Categories for organizing tools."""
    KNOWLEDGE = "knowledge"        # RAG, search, memory
    APPROVAL = "approval"          # Human-in-the-loop
    TASK = "task"                  # Task management
    DELEGATION = "delegation"      # Delegate to other agents
    INTEGRATION = "integration"    # External services (GitHub, Slack)
    CONTENT = "content"            # Content generation
    CODE = "code"                  # Code operations
    DATA = "data"                  # Data processing


@dataclass
class ToolDefinition:
    """
    Metadata about a registered tool.
    
    Used for filtering and documentation.
    """
    name: str                       # Unique tool name
    description: str                # What the tool does
    category: ToolCategory          # Category for filtering
    func: Callable                  # The actual tool function
    requires_approval: bool = False # Does this tool need human approval?
    dangerous: bool = False         # Is this tool potentially destructive?
    tags: list[str] = field(default_factory=list)


class ToolRegistry:
    """
    Central registry for all agent tools.
    
    Usage:
        registry = ToolRegistry()
        registry.register(knowledge_search, category=ToolCategory.KNOWLEDGE)
        
        # Get tools for an agent
        tools = registry.get_tools(categories=[ToolCategory.KNOWLEDGE])
    """
    
    _instance: Optional["ToolRegistry"] = None
    
    def __new__(cls):
        """Singleton pattern - only one registry."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._tools = {}
        return cls._instance
    
    def register(
        self,
        func: Callable,
        name: Optional[str] = None,
        description: Optional[str] = None,
        category: ToolCategory = ToolCategory.KNOWLEDGE,
        requires_approval: bool = False,
        dangerous: bool = False,
        tags: Optional[list[str]] = None,
    ) -> Callable:
        """
        Register a tool in the registry.
        
        Can be used as a decorator:
            @registry.register(category=ToolCategory.KNOWLEDGE)
            def my_tool(query: str) -> str:
                ...
        
        Args:
            func: The tool function
            name: Override the function name
            description: Override the docstring
            category: Tool category
            requires_approval: Whether tool needs human approval
            dangerous: Whether tool is potentially destructive
            tags: Additional tags for filtering
            
        Returns:
            The original function (for decorator use)
        """
        tool_name = name or func.__name__
        tool_desc = description or func.__doc__ or "No description"
        
        self._tools[tool_name] = ToolDefinition(
            name=tool_name,
            description=tool_desc,
            category=category,
            func=func,
            requires_approval=requires_approval,
            dangerous=dangerous,
            tags=tags or [],
        )
        
        logger.debug(
            "Tool registered",
            name=tool_name,
            category=category.value,
        )
        
        return func
    
    def get(self, name: str) -> Optional[ToolDefinition]:
        """Get a tool by name."""
        return self._tools.get(name)
    
    def get_tools(
        self,
        categories: Optional[list[ToolCategory]] = None,
        include_dangerous: bool = True,
        tags: Optional[list[str]] = None,
    ) -> list[Callable]:
        """
        Get tool functions filtered by criteria.
        
        Args:
            categories: Only include these categories
            include_dangerous: Include dangerous tools
            tags: Only include tools with these tags
            
        Returns:
            List of tool functions
        """
        results = []
        
        for tool in self._tools.values():
            # Filter by category
            if categories and tool.category not in categories:
                continue
            
            # Filter dangerous tools
            if not include_dangerous and tool.dangerous:
                continue
            
            # Filter by tags
            if tags and not any(t in tool.tags for t in tags):
                continue
            
            results.append(tool.func)
        
        return results
    
    def get_definitions(
        self,
        categories: Optional[list[ToolCategory]] = None,
    ) -> list[ToolDefinition]:
        """
        Get tool definitions (metadata) filtered by category.
        
        Args:
            categories: Only include these categories
            
        Returns:
            List of ToolDefinition objects
        """
        if categories is None:
            return list(self._tools.values())
        
        return [
            tool for tool in self._tools.values()
            if tool.category in categories
        ]
    
    def list_all(self) -> list[str]:
        """List all registered tool names."""
        return list(self._tools.keys())
    
    def clear(self) -> None:
        """Clear all registered tools (mainly for testing)."""
        self._tools.clear()


# Global registry instance
tool_registry = ToolRegistry()


def register_tool(
    category: ToolCategory = ToolCategory.KNOWLEDGE,
    requires_approval: bool = False,
    dangerous: bool = False,
    tags: Optional[list[str]] = None,
) -> Callable:
    """
    Decorator to register a tool.
    
    Usage:
        @register_tool(category=ToolCategory.KNOWLEDGE)
        def my_tool(query: str) -> str:
            '''Search the knowledge base.'''
            ...
    """
    def decorator(func: Callable) -> Callable:
        tool_registry.register(
            func=func,
            category=category,
            requires_approval=requires_approval,
            dangerous=dangerous,
            tags=tags,
        )
        return func
    return decorator
