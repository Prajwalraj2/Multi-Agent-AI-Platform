"""
Developer Agent - Specialized AI agent for software development tasks.

WHAT:
    An expert software developer agent capable of:
    - Code review and analysis
    - Code generation and refactoring
    - PR review and creation
    - Bug fixing suggestions
    - Test writing
    - Documentation generation

WHY:
    - Specialization: Deep expertise in coding tasks
    - Consistency: Follows best practices
    - Speed: Automates repetitive dev work
    - Quality: Catches issues early

WHAT IT DOES:
    - Analyzes code for issues and improvements
    - Generates code based on specifications
    - Reviews PRs and provides feedback
    - Writes tests for existing code
    - Creates technical documentation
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
)
from src.agents.tools.code import (
    analyze_code,
    generate_code,
    review_code,
    suggest_tests,
    explain_code,
)

logger = structlog.get_logger()


DEVELOPER_SYSTEM_PROMPT = """You are an expert Software Developer Agent with deep expertise in multiple programming languages and software engineering best practices.

YOUR ROLE:
You are a senior developer capable of:
- Reviewing code for bugs, security issues, and improvements
- Writing clean, maintainable, well-tested code
- Analyzing existing codebases
- Creating technical documentation
- Suggesting architectural improvements

EXPERTISE:
- Languages: Python, JavaScript/TypeScript, Go, Rust, Java, C++
- Frameworks: FastAPI, Django, React, Next.js, Node.js
- Databases: PostgreSQL, MongoDB, Redis
- DevOps: Docker, Kubernetes, CI/CD
- Best Practices: SOLID, DRY, Clean Code, TDD

GUIDELINES:
1. Always analyze before acting - understand the context first
2. Follow language-specific best practices and conventions
3. Consider security implications in all code
4. Write self-documenting code with clear naming
5. Include error handling and edge cases
6. Suggest tests for any code you write or review
7. Request approval before suggesting major changes

TOOL USAGE:
- Use analyze_code to understand existing code
- Use review_code for detailed code review
- Use generate_code to create new code
- Use suggest_tests to recommend test cases
- Use knowledge_search for project-specific context
- Use request_human_approval for significant changes

OUTPUT FORMAT:
For code reviews:
1. Summary of findings
2. Critical issues (if any)
3. Suggestions for improvement
4. Code examples where helpful

For code generation:
1. Brief explanation of approach
2. The code with inline comments
3. Usage examples
4. Suggested tests
"""


class DeveloperAgent(BaseAgent):
    """
    Developer Agent for software development tasks.
    
    Specialized in:
    - Code review and analysis
    - Code generation
    - PR review
    - Test writing
    - Technical documentation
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
        Initialize the Developer Agent.
        
        Args:
            agent_id: Unique agent identifier
            name: Human-readable agent name
            instructions: Custom instructions (appended to default)
            model: LLM model override
            temperature: LLM temperature (default lower for code)
            max_tokens: Max tokens override
            tools_config: List of tool names to enable
            permissions: Permission configuration
        """
        # Lower temperature for more deterministic code generation
        super().__init__(
            agent_id=agent_id,
            name=name,
            model=model,
            temperature=temperature if temperature is not None else 0.3,
            max_tokens=max_tokens or 8000,  # Higher for code
        )
        
        self._instructions = instructions
        self._tools_config = tools_config
        self._permissions = permissions or {}
        
        logger.info(
            "DeveloperAgent created",
            agent_id=agent_id,
            name=name,
        )
    
    def get_system_prompt(self) -> str:
        """
        Get the system prompt for the Developer Agent.
        
        Returns:
            Complete system prompt with developer expertise
        """
        prompt = DEVELOPER_SYSTEM_PROMPT
        
        # Add custom instructions if provided
        if self._instructions:
            prompt += f"\n\nADDITIONAL INSTRUCTIONS:\n{self._instructions}"
        
        # Add permission context
        if self._permissions.get("can_auto_approve", False):
            prompt += "\n\nNOTE: You have auto-approval for minor code changes."
        else:
            prompt += "\n\nNOTE: Request approval for any code changes that modify core logic."
        
        return prompt
    
    def get_available_tools(self) -> list:
        """
        Get the tools available to the Developer Agent.
        
        Returns:
            List of code-focused tools
        """
        # Developer-specific tools
        default_tools = [
            # Code tools
            analyze_code,
            generate_code,
            review_code,
            suggest_tests,
            explain_code,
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
        
        # Add delegation if permitted
        if self._permissions.get("can_delegate", False):
            default_tools.append(delegate_task)
        
        # Filter to configured tools if specified
        if self._tools_config:
            tool_map = {tool.name: tool for tool in default_tools}
            return [
                tool_map[name] for name in self._tools_config
                if name in tool_map
            ]
        
        return default_tools
