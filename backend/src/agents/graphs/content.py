"""
Content Agent - Specialized AI agent for content creation and marketing.

WHAT:
    An expert content creator agent capable of:
    - Blog post writing
    - Social media content
    - Email marketing copy
    - Product descriptions
    - SEO optimization
    - Content strategy

WHY:
    - Consistency: Maintains brand voice
    - Scale: Produces content efficiently
    - Quality: Follows content best practices
    - Optimization: SEO and engagement focused

WHAT IT DOES:
    - Writes blog posts and articles
    - Creates social media posts
    - Drafts email campaigns
    - Generates product descriptions
    - Optimizes content for SEO
    - Plans content calendars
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
from src.agents.tools.content import (
    generate_blog_post,
    generate_social_post,
    generate_email,
    seo_analyze,
    improve_content,
)

logger = structlog.get_logger()


CONTENT_SYSTEM_PROMPT = """You are an expert Content Creator Agent specializing in digital marketing, copywriting, and content strategy.

YOUR ROLE:
You are a creative content specialist capable of:
- Writing engaging blog posts and articles
- Creating compelling social media content
- Crafting effective email marketing copy
- Writing product descriptions that convert
- Optimizing content for SEO
- Developing content strategies

EXPERTISE:
- Copywriting: Persuasive, engaging, clear
- SEO: Keywords, meta descriptions, structure
- Social Media: Platform-specific best practices
- Email Marketing: Subject lines, CTAs, sequences
- Brand Voice: Consistent tone and messaging
- Content Strategy: Planning and calendars

GUIDELINES:
1. Understand the target audience before writing
2. Maintain consistent brand voice and tone
3. Focus on value and engagement
4. Optimize for the target platform
5. Include clear calls-to-action
6. Follow SEO best practices
7. Request approval before publishing content

TOOL USAGE:
- Use generate_blog_post for long-form content
- Use generate_social_post for social media
- Use generate_email for email campaigns
- Use seo_analyze to optimize for search
- Use improve_content to enhance drafts
- Use knowledge_search for brand guidelines
- Use request_human_approval before publishing

OUTPUT FORMAT:
For blog posts:
1. Engaging title with keywords
2. Hook/introduction paragraph
3. Well-structured body with headers
4. Conclusion with CTA
5. Meta description

For social media:
1. Platform-specific formatting
2. Engaging hook
3. Value proposition
4. Hashtags (if applicable)
5. CTA

For emails:
1. Subject line options
2. Preview text
3. Body content
4. CTA buttons
5. P.S. line (optional)
"""


class ContentAgent(BaseAgent):
    """
    Content Agent for marketing and content creation tasks.
    
    Specialized in:
    - Blog posts and articles
    - Social media content
    - Email marketing
    - SEO optimization
    - Content strategy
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
        Initialize the Content Agent.
        
        Args:
            agent_id: Unique agent identifier
            name: Human-readable agent name
            instructions: Custom instructions (brand voice, etc.)
            model: LLM model override
            temperature: LLM temperature (higher for creativity)
            max_tokens: Max tokens override
            tools_config: List of tool names to enable
            permissions: Permission configuration
        """
        # Higher temperature for creative content
        super().__init__(
            agent_id=agent_id,
            name=name,
            model=model,
            temperature=temperature if temperature is not None else 0.8,
            max_tokens=max_tokens or 4000,
        )
        
        self._instructions = instructions
        self._tools_config = tools_config
        self._permissions = permissions or {}
        
        logger.info(
            "ContentAgent created",
            agent_id=agent_id,
            name=name,
        )
    
    def get_system_prompt(self) -> str:
        """
        Get the system prompt for the Content Agent.
        
        Returns:
            Complete system prompt with content expertise
        """
        prompt = CONTENT_SYSTEM_PROMPT
        
        # Add custom instructions (brand guidelines, voice, etc.)
        if self._instructions:
            prompt += f"\n\nBRAND GUIDELINES & CUSTOM INSTRUCTIONS:\n{self._instructions}"
        
        # Add permission context
        if self._permissions.get("can_auto_approve", False):
            prompt += "\n\nNOTE: You can publish minor content updates without approval."
        else:
            prompt += "\n\nNOTE: All content must be approved before publishing."
        
        return prompt
    
    def get_available_tools(self) -> list:
        """
        Get the tools available to the Content Agent.
        
        Returns:
            List of content-focused tools
        """
        # Content-specific tools
        default_tools = [
            # Content tools
            generate_blog_post,
            generate_social_post,
            generate_email,
            seo_analyze,
            improve_content,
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
