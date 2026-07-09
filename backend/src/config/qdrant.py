"""
Qdrant Vector Database Configuration.

WHAT:
    Configuration and client factory for Qdrant vector database.
    Used for long-term agent memory and knowledge base (RAG).

WHY:
    - Semantic Search: Find similar documents/memories by meaning
    - Long-term Memory: Store agent learnings and experiences
    - Knowledge Base: Product documentation, FAQs for RAG

WHAT IT DOES:
    - Creates async Qdrant client
    - Initializes required collections on startup
    - Provides embedding utilities
"""

from typing import Optional
import structlog
from functools import lru_cache

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, VectorParams

from src.config.settings import get_settings

logger = structlog.get_logger()
settings = get_settings()


# Collection names used by the agent system
COLLECTIONS = {
    "agent_task_memory": {
        "size": 1536,  # text-embedding-3-small dimension
        "distance": Distance.COSINE,
        "description": "Agent task execution memory",
    },
    "agent_episodes": {
        "size": 1536,
        "distance": Distance.COSINE,
        "description": "Agent episodic memory (past experiences)",
    },
    "knowledge_base": {
        "size": 1536,
        "distance": Distance.COSINE,
        "description": "Organization knowledge base for RAG",
    },
}


_qdrant_client: Optional[AsyncQdrantClient] = None


async def get_qdrant_client() -> AsyncQdrantClient:
    """
    Get or create the Qdrant async client.
    
    Returns:
        AsyncQdrantClient instance
    """
    global _qdrant_client
    
    if _qdrant_client is None:
        _qdrant_client = AsyncQdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key if settings.qdrant_api_key else None,
        )
        logger.info("Qdrant client initialized", url=settings.qdrant_url)
    
    return _qdrant_client


async def init_qdrant_collections() -> None:
    """
    Initialize Qdrant collections on application startup.
    
    Creates collections if they don't exist.
    """
    client = await get_qdrant_client()
    
    for name, config in COLLECTIONS.items():
        try:
            # Check if collection exists
            exists = await client.collection_exists(name)
            
            if not exists:
                await client.create_collection(
                    collection_name=name,
                    vectors_config=VectorParams(
                        size=config["size"],
                        distance=config["distance"],
                    ),
                )
                logger.info(
                    "Created Qdrant collection",
                    collection=name,
                    description=config["description"],
                )
            else:
                logger.debug("Qdrant collection exists", collection=name)
                
        except Exception as e:
            logger.error(
                "Failed to initialize Qdrant collection",
                collection=name,
                error=str(e),
            )
            raise


async def close_qdrant_client() -> None:
    """Close the Qdrant client connection."""
    global _qdrant_client
    
    if _qdrant_client is not None:
        await _qdrant_client.close()
        _qdrant_client = None
        logger.info("Qdrant client closed")
