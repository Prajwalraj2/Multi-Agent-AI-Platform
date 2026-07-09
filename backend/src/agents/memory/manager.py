"""
Memory Manager - Agent memory operations.

WHAT:
    Centralized memory management for agents including:
    - Short-term: Current task context (in state)
    - Long-term: Episodic memory (Qdrant)
    - Knowledge: Organization knowledge base (Qdrant)

WHY:
    - Learning: Agents improve from past experiences
    - Context: Agents have relevant information
    - Continuity: State persists across sessions

WHAT IT DOES:
    - Store/retrieve episodic memories
    - Search knowledge base for context
    - Manage memory lifecycle
"""

from typing import Optional, Any
from datetime import datetime
import structlog
from uuid import uuid4

from langchain_openai import OpenAIEmbeddings
from qdrant_client.models import (
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)

from src.config.settings import get_settings
from src.config.qdrant import get_qdrant_client, COLLECTIONS

logger = structlog.get_logger()
settings = get_settings()


class MemoryManager:
    """
    Manages all agent memory operations.
    
    Memory Types:
    1. Episodic Memory: Past task experiences (agent_episodes collection)
    2. Task Memory: Specific task context (agent_task_memory collection)
    3. Knowledge Base: Organization docs (knowledge_base collection)
    """
    
    def __init__(self):
        """Initialize the memory manager."""
        self._embeddings: Optional[OpenAIEmbeddings] = None
    
    @property
    def embeddings(self) -> OpenAIEmbeddings:
        """Get or create embedding model."""
        if self._embeddings is None:
            self._embeddings = OpenAIEmbeddings(
                api_key=settings.openai_api_key,
                model=settings.default_embedding_model,
            )
        return self._embeddings
    
    # =========================================================================
    # Episodic Memory (Past Experiences)
    # =========================================================================
    
    async def store_episode(
        self,
        agent_id: str,
        task_id: str,
        org_id: str,
        description: str,
        approach: str,
        outcome: str,
        lessons: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> str:
        """
        Store a task experience in episodic memory.
        
        Call this after a task completes to save the
        experience for future reference.
        
        Args:
            agent_id: Agent that performed the task
            task_id: Task identifier
            org_id: Organization context
            description: What the task was about
            approach: How it was solved
            outcome: What happened (success/failure)
            lessons: Key learnings (optional)
            metadata: Additional data (optional)
            
        Returns:
            Episode ID
        """
        logger.info(
            "Storing episode",
            agent_id=agent_id,
            task_id=task_id,
        )
        
        # Create embedding from the experience
        combined_text = f"{description} {approach} {outcome} {lessons or ''}"
        vector = await self.embeddings.aembed_query(combined_text)
        
        episode_id = str(uuid4())
        
        point = PointStruct(
            id=episode_id,
            vector=vector,
            payload={
                "agent_id": agent_id,
                "task_id": task_id,
                "org_id": org_id,
                "description": description,
                "approach": approach,
                "outcome": outcome,
                "lessons": lessons,
                "metadata": metadata or {},
                "created_at": datetime.utcnow().isoformat(),
            },
        )
        
        client = await get_qdrant_client()
        await client.upsert(
            collection_name="agent_episodes",
            points=[point],
        )
        
        logger.debug("Episode stored", episode_id=episode_id)
        return episode_id
    
    async def recall_similar_episodes(
        self,
        query: str,
        agent_id: Optional[str] = None,
        org_id: Optional[str] = None,
        limit: int = 5,
    ) -> list[dict]:
        """
        Recall similar past experiences.
        
        Args:
            query: What to search for
            agent_id: Filter by agent (optional)
            org_id: Filter by organization (optional)
            limit: Max results
            
        Returns:
            List of similar episodes with scores
        """
        logger.debug("Recalling episodes", query=query[:50])
        
        vector = await self.embeddings.aembed_query(query)
        
        # Build filter
        conditions = []
        if agent_id:
            conditions.append(
                FieldCondition(key="agent_id", match=MatchValue(value=agent_id))
            )
        if org_id:
            conditions.append(
                FieldCondition(key="org_id", match=MatchValue(value=org_id))
            )
        
        search_filter = Filter(must=conditions) if conditions else None
        
        client = await get_qdrant_client()
        results = await client.query_points(
            collection_name="agent_episodes",
            query=vector,
            limit=limit,
            query_filter=search_filter,
        )
        
        return [
            {
                "id": hit.id,
                "score": hit.score,
                **hit.payload,
            }
            for hit in results.points
        ]
    
    # =========================================================================
    # Knowledge Base
    # =========================================================================
    
    async def search_knowledge(
        self,
        query: str,
        org_id: str,
        limit: int = 5,
        min_score: float = 0.5,
    ) -> list[dict]:
        """
        Search organization knowledge base.
        
        Args:
            query: Search query
            org_id: Organization to search within
            limit: Max results
            min_score: Minimum relevance score
            
        Returns:
            List of relevant documents
        """
        logger.debug("Searching knowledge", query=query[:50], org_id=org_id)
        
        vector = await self.embeddings.aembed_query(query)
        
        search_filter = Filter(
            must=[
                FieldCondition(key="org_id", match=MatchValue(value=org_id))
            ]
        )
        
        client = await get_qdrant_client()
        results = await client.query_points(
            collection_name="knowledge_base",
            query=vector,
            limit=limit,
            query_filter=search_filter,
            score_threshold=min_score,
        )
        
        return [
            {
                "id": hit.id,
                "score": hit.score,
                **hit.payload,
            }
            for hit in results.points
        ]
    
    async def add_to_knowledge_base(
        self,
        org_id: str,
        title: str,
        content: str,
        doc_type: str = "document",
        metadata: Optional[dict] = None,
    ) -> str:
        """
        Add a document to the knowledge base.
        
        Args:
            org_id: Organization owner
            title: Document title
            content: Document content
            doc_type: Type (document, faq, policy, etc.)
            metadata: Additional metadata
            
        Returns:
            Document ID
        """
        logger.info("Adding to knowledge base", org_id=org_id, title=title)
        
        # Create embedding from content
        vector = await self.embeddings.aembed_query(f"{title} {content}")
        
        doc_id = str(uuid4())
        
        point = PointStruct(
            id=doc_id,
            vector=vector,
            payload={
                "org_id": org_id,
                "title": title,
                "content": content,
                "doc_type": doc_type,
                "metadata": metadata or {},
                "created_at": datetime.utcnow().isoformat(),
            },
        )
        
        client = await get_qdrant_client()
        await client.upsert(
            collection_name="knowledge_base",
            points=[point],
        )
        
        logger.debug("Document added", doc_id=doc_id)
        return doc_id
    
    # =========================================================================
    # Task Memory (Context during execution)
    # =========================================================================
    
    async def store_task_context(
        self,
        task_id: str,
        context_type: str,
        content: str,
        metadata: Optional[dict] = None,
    ) -> str:
        """
        Store task-specific context during execution.
        
        This is for intermediate results, scratchpad data,
        or context that should be available during the task.
        
        Args:
            task_id: Task identifier
            context_type: Type of context (scratchpad, intermediate, etc.)
            content: The context content
            metadata: Additional data
            
        Returns:
            Context ID
        """
        vector = await self.embeddings.aembed_query(content)
        
        context_id = str(uuid4())
        
        point = PointStruct(
            id=context_id,
            vector=vector,
            payload={
                "task_id": task_id,
                "context_type": context_type,
                "content": content,
                "metadata": metadata or {},
                "created_at": datetime.utcnow().isoformat(),
            },
        )
        
        client = await get_qdrant_client()
        await client.upsert(
            collection_name="agent_task_memory",
            points=[point],
        )
        
        return context_id
    
    async def get_task_context(
        self,
        task_id: str,
        query: Optional[str] = None,
        limit: int = 10,
    ) -> list[dict]:
        """
        Retrieve task context.
        
        Args:
            task_id: Task to get context for
            query: Optional semantic query
            limit: Max results
            
        Returns:
            List of context items
        """
        client = await get_qdrant_client()
        
        task_filter = Filter(
            must=[
                FieldCondition(key="task_id", match=MatchValue(value=task_id))
            ]
        )
        
        if query:
            # Semantic search within task context
            vector = await self.embeddings.aembed_query(query)
            results = await client.query_points(
                collection_name="agent_task_memory",
                query=vector,
                limit=limit,
                query_filter=task_filter,
            )
            points = results.points
        else:
            # Get all context for task (scroll)
            scroll_result = await client.scroll(
                collection_name="agent_task_memory",
                scroll_filter=task_filter,
                limit=limit,
            )
            points = scroll_result[0] if scroll_result else []
        
        return [
            {
                "id": hit.id if hasattr(hit, "id") else str(hit),
                "score": getattr(hit, "score", 1.0),
                **getattr(hit, "payload", {}),
            }
            for hit in points
        ]
    
    # =========================================================================
    # Cleanup
    # =========================================================================
    
    async def cleanup_task_context(self, task_id: str) -> int:
        """
        Remove all context for a completed task.
        
        Args:
            task_id: Task to cleanup
            
        Returns:
            Number of items deleted
        """
        from qdrant_client.models import FilterSelector
        
        client = await get_qdrant_client()
        
        result = await client.delete(
            collection_name="agent_task_memory",
            points_selector=FilterSelector(
                filter=Filter(
                    must=[
                        FieldCondition(
                            key="task_id",
                            match=MatchValue(value=task_id),
                        )
                    ]
                )
            ),
        )
        
        logger.debug("Task context cleaned up", task_id=task_id)
        return 0  # Qdrant doesn't return count


# Singleton instance
_memory_manager: Optional[MemoryManager] = None


def get_memory_manager() -> MemoryManager:
    """Get the singleton memory manager instance."""
    global _memory_manager
    if _memory_manager is None:
        _memory_manager = MemoryManager()
    return _memory_manager
