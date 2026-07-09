"""
Web Tools - Tools for web search and information retrieval.

WHAT:
    Tools that help agents search the web and retrieve
    information from external sources.

WHY:
    - Information: Access to current information
    - Research: Gather data for analysis
    - Verification: Fact-check claims

WHAT IT DOES:
    - web_search: Search the web for information
    - fetch_url: Retrieve content from a URL
"""

from typing import Optional, List
import structlog
from langchain_core.tools import tool
import httpx

from src.agents.tools.registry import register_tool, ToolCategory
from src.config.settings import get_settings

logger = structlog.get_logger()
settings = get_settings()


@tool
@register_tool(category=ToolCategory.KNOWLEDGE)
async def web_search(
    query: str,
    num_results: int = 5,
    search_type: str = "general",
) -> str:
    """
    Search the web for information on a given query.
    
    Use this tool when you need current information that may not
    be in the knowledge base, such as recent news, current prices,
    or real-time data.
    
    Args:
        query: The search query
        num_results: Number of results to return (max 10)
        search_type: Type of search - "general", "news", "academic"
        
    Returns:
        Search results with titles, snippets, and URLs
    """
    logger.info("Web search", query=query, search_type=search_type)
    
    # Note: In production, integrate with a search API like:
    # - Tavily (recommended for AI agents)
    # - SerpAPI
    # - Bing Search API
    # - Google Custom Search
    
    # For now, return a structured prompt for the agent
    # The agent will use its knowledge to respond
    
    return f"""
WEB SEARCH REQUEST
==================
Query: {query}
Type: {search_type}
Requested Results: {num_results}

NOTE: Web search integration is pending. 
To enable real web search, configure one of:
- TAVILY_API_KEY for Tavily Search
- SERPAPI_API_KEY for SerpAPI
- BING_API_KEY for Bing Search

For now, I will respond based on my training knowledge.
Please note this information may not be current.

The agent should respond based on its training data,
clearly noting that real-time search is not available.
"""


@tool
@register_tool(category=ToolCategory.KNOWLEDGE)
async def fetch_url(
    url: str,
    extract_type: str = "text",
) -> str:
    """
    Fetch and extract content from a URL.
    
    Use this tool to retrieve content from a specific webpage
    when you have the URL.
    
    Args:
        url: The URL to fetch
        extract_type: What to extract - "text", "links", "summary"
        
    Returns:
        Extracted content from the URL
    """
    logger.info("Fetching URL", url=url)
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                url,
                headers={"User-Agent": "MACP-Agent/1.0"},
                follow_redirects=True,
            )
            response.raise_for_status()
            
            content = response.text
            
            # Basic text extraction (remove HTML tags)
            if extract_type == "text":
                import re
                # Remove script and style elements
                content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL)
                content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.DOTALL)
                # Remove HTML tags
                content = re.sub(r'<[^>]+>', ' ', content)
                # Clean up whitespace
                content = re.sub(r'\s+', ' ', content).strip()
                # Limit length
                content = content[:5000]
                
                return f"""
URL CONTENT
===========
URL: {url}
Status: {response.status_code}

EXTRACTED TEXT:
{content}
"""
            
            elif extract_type == "links":
                import re
                links = re.findall(r'href=["\']([^"\']+)["\']', content)
                unique_links = list(set(links))[:20]
                
                return f"""
URL LINKS
=========
URL: {url}
Found {len(unique_links)} unique links:

{chr(10).join(f'- {link}' for link in unique_links)}
"""
            
            else:  # summary
                return f"""
URL SUMMARY REQUEST
===================
URL: {url}
Status: {response.status_code}
Content Length: {len(content)} characters

Please summarize this content.

First 2000 characters:
{content[:2000]}
"""
    
    except httpx.TimeoutException:
        return f"Error: Timeout while fetching {url}"
    except httpx.HTTPStatusError as e:
        return f"Error: HTTP {e.response.status_code} while fetching {url}"
    except Exception as e:
        logger.error("URL fetch failed", url=url, error=str(e))
        return f"Error fetching URL: {str(e)}"


@tool
@register_tool(category=ToolCategory.KNOWLEDGE)
def research_topic(
    topic: str,
    depth: str = "moderate",
    focus_areas: Optional[List[str]] = None,
) -> str:
    """
    Research a topic comprehensively.
    
    Use this tool when you need to gather comprehensive information
    about a topic from multiple angles.
    
    Args:
        topic: The topic to research
        depth: Research depth - "quick", "moderate", "thorough"
        focus_areas: Specific aspects to focus on (optional)
        
    Returns:
        Research framework and findings structure
    """
    logger.debug("Researching topic", topic=topic, depth=depth)
    
    focus_str = "\n".join(f"- {f}" for f in focus_areas) if focus_areas else "General overview"
    
    depth_guidelines = {
        "quick": "2-3 key points, surface-level",
        "moderate": "5-7 key points with some detail",
        "thorough": "Comprehensive coverage, multiple perspectives",
    }
    
    prompt = f"""
RESEARCH REQUEST
================
Topic: {topic}
Depth: {depth} ({depth_guidelines.get(depth, 'moderate')})

FOCUS AREAS:
{focus_str}

Please research and provide:

1. OVERVIEW
   - What is {topic}?
   - Why is it important?
   - Current state/status

2. KEY FACTS
   - Essential information
   - Statistics if relevant
   - Recent developments

3. DIFFERENT PERSPECTIVES
   - Various viewpoints
   - Pros and cons
   - Controversies if any

4. PRACTICAL IMPLICATIONS
   - How does this affect users/businesses?
   - Best practices
   - Common mistakes

5. RESOURCES
   - Recommended further reading
   - Key experts/authorities
   - Tools or platforms

NOTE: Research will be based on training knowledge.
For current information, use web_search tool.

The agent will provide research findings through reasoning.
"""
    
    return prompt
