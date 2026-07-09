"""
Knowledge Tools - RAG and memory search capabilities.

WHAT:
    Tools for searching the organization's knowledge base
    and the agent's long-term memory.

WHY:
    - Context Retrieval: Agents need access to relevant info
    - Memory: Agents can learn from past experiences
    - Accuracy: Ground responses in actual data

WHAT IT DOES:
    - knowledge_search: Search organization knowledge base
    - memory_search: Search agent's past task memories
    - save_to_memory: Save important info for future
"""

from typing import Optional
import structlog
from langchain_core.tools import tool
from langchain_openai import OpenAIEmbeddings

from src.config.settings import get_settings
from src.config.qdrant import get_qdrant_client, COLLECTIONS
from src.agents.tools.registry import register_tool, ToolCategory

logger = structlog.get_logger()
settings = get_settings()


# Embedding model (lazy initialization)
_embeddings: Optional[OpenAIEmbeddings] = None


def get_embeddings() -> OpenAIEmbeddings:
    """Get or create the embedding model."""
    global _embeddings
    if _embeddings is None:
        _embeddings = OpenAIEmbeddings(
            api_key=settings.openai_api_key,
            model=settings.default_embedding_model,
        )
    return _embeddings


@tool
@register_tool(category=ToolCategory.KNOWLEDGE)
async def knowledge_search(
    query: str,
    org_id: Optional[str] = None,
    limit: int = 5,
) -> str:
    """
    Search the organization's knowledge base for relevant information.
    
    Use this tool to find documentation, FAQs, product information,
    policies, or any other stored knowledge that might help with
    the current task.
    
    Args:
        query: The search query (describe what you're looking for)
        org_id: Organization ID (optional, uses context if not provided)
        limit: Maximum number of results to return
        
    Returns:
        Relevant documents and information from the knowledge base
    """
    logger.debug("Knowledge search", query=query, org_id=org_id)
    
    try:
        # Get embeddings for the query
        embeddings = get_embeddings()
        query_vector = await embeddings.aembed_query(query)
        
        # Search Qdrant
        client = await get_qdrant_client()
        
        search_filter = None
        if org_id:
            from qdrant_client.models import Filter, FieldCondition, MatchValue
            search_filter = Filter(
                must=[
                    FieldCondition(
                        key="org_id",
                        match=MatchValue(value=org_id),
                    )
                ]
            )
        
        results = await client.query_points(
            collection_name="knowledge_base",
            query=query_vector,
            limit=limit,
            query_filter=search_filter,
        )
        
        if not results.points:
            return "No relevant knowledge found in the knowledge base."
        
        # Format results
        output_parts = ["Knowledge Base Search Results:\n"]
        for i, hit in enumerate(results.points, 1):
            payload = hit.payload or {}
            output_parts.append(
                f"{i}. {payload.get('title', 'Untitled')} "
                f"(relevance: {hit.score:.2f})\n"
                f"   {payload.get('content', 'No content')[:500]}...\n"
            )
        
        return "\n".join(output_parts)
        
    except Exception as e:
        logger.error("Knowledge search failed", error=str(e))
        return f"Knowledge search failed: {str(e)}"


@tool
@register_tool(category=ToolCategory.KNOWLEDGE)
async def memory_search(
    query: str,
    agent_id: Optional[str] = None,
    task_type: Optional[str] = None,
    limit: int = 5,
) -> str:
    """
    Search agent's episodic memory for similar past tasks and experiences.
    
    Use this tool to recall how similar tasks were handled before,
    what approaches worked, and what lessons were learned.
    
    Args:
        query: What you're trying to remember (describe the situation)
        agent_id: Filter by specific agent (optional)
        task_type: Filter by task type (optional)
        limit: Maximum number of memories to return
        
    Returns:
        Similar past experiences and their outcomes
    """
    logger.debug("Memory search", query=query, agent_id=agent_id)
    
    try:
        embeddings = get_embeddings()
        query_vector = await embeddings.aembed_query(query)
        
        client = await get_qdrant_client()
        
        # Build filter
        filter_conditions = []
        if agent_id:
            from qdrant_client.models import FieldCondition, MatchValue
            filter_conditions.append(
                FieldCondition(key="agent_id", match=MatchValue(value=agent_id))
            )
        if task_type:
            from qdrant_client.models import FieldCondition, MatchValue
            filter_conditions.append(
                FieldCondition(key="task_type", match=MatchValue(value=task_type))
            )
        
        search_filter = None
        if filter_conditions:
            from qdrant_client.models import Filter
            search_filter = Filter(must=filter_conditions)
        
        results = await client.query_points(
            collection_name="agent_episodes",
            query=query_vector,
            limit=limit,
            query_filter=search_filter,
        )
        
        if not results.points:
            return "No similar past experiences found in memory."
        
        # Format results
        output_parts = ["Past Experience Memories:\n"]
        for i, hit in enumerate(results.points, 1):
            payload = hit.payload or {}
            output_parts.append(
                f"{i}. Task: {payload.get('task_description', 'Unknown')}\n"
                f"   Outcome: {payload.get('outcome', 'Unknown')}\n"
                f"   Approach: {payload.get('approach', 'Not recorded')}\n"
                f"   Lessons: {payload.get('lessons', 'None recorded')}\n"
            )
        
        return "\n".join(output_parts)
        
    except Exception as e:
        logger.error("Memory search failed", error=str(e))
        return f"Memory search failed: {str(e)}"


@tool
@register_tool(category=ToolCategory.KNOWLEDGE)
async def save_to_memory(
    description: str,
    outcome: str,
    approach: str,
    lessons: str,
    agent_id: str,
    task_id: str,
    task_type: str = "general",
) -> str:
    """
    Save an important experience to long-term memory.
    
    Use this tool to record lessons learned, successful approaches,
    or important decisions that might be helpful for future tasks.
    
    Args:
        description: Brief description of the task/situation
        outcome: What happened (success/failure and details)
        approach: The approach taken to solve the problem
        lessons: Key lessons learned
        agent_id: The agent that had this experience
        task_id: The task ID for reference
        task_type: Type of task (for filtering later)
        
    Returns:
        Confirmation that memory was saved
    """
    logger.info(
        "Saving to memory",
        agent_id=agent_id,
        task_id=task_id,
        description=description[:100],
    )
    
    try:
        # Create embedding for the experience
        embeddings = get_embeddings()
        combined_text = f"{description} {approach} {lessons}"
        vector = await embeddings.aembed_query(combined_text)
        
        client = await get_qdrant_client()
        
        from qdrant_client.models import PointStruct
        import uuid
        
        point = PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload={
                "agent_id": agent_id,
                "task_id": task_id,
                "task_type": task_type,
                "task_description": description,
                "outcome": outcome,
                "approach": approach,
                "lessons": lessons,
            },
        )
        
        await client.upsert(
            collection_name="agent_episodes",
            points=[point],
        )
        
        return f"Successfully saved experience to memory for future reference."
        
    except Exception as e:
        logger.error("Save to memory failed", error=str(e))
        return f"Failed to save to memory: {str(e)}"
