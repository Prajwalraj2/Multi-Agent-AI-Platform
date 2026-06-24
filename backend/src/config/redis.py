"""Redis configuration and client management."""

from typing import Optional

import redis.asyncio as redis
from redis.asyncio import Redis

from src.config.settings import get_settings

settings = get_settings()

# Global Redis client
_redis_client: Optional[Redis] = None


async def get_redis() -> Redis:
    """Get Redis client instance."""
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis_client


async def close_redis() -> None:
    """Close Redis connection."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.close()
        _redis_client = None


class RedisCache:
    """Redis cache helper class."""

    def __init__(self, client: Redis, prefix: str = "cache"):
        self.client = client
        self.prefix = prefix
        self.default_ttl = settings.redis_cache_ttl

    def _make_key(self, key: str) -> str:
        """Create prefixed cache key."""
        return f"{self.prefix}:{key}"

    async def get(self, key: str) -> Optional[str]:
        """Get value from cache."""
        return await self.client.get(self._make_key(key))

    async def set(
        self,
        key: str,
        value: str,
        ttl: Optional[int] = None,
    ) -> None:
        """Set value in cache."""
        await self.client.setex(
            self._make_key(key),
            ttl or self.default_ttl,
            value,
        )

    async def delete(self, key: str) -> None:
        """Delete value from cache."""
        await self.client.delete(self._make_key(key))

    async def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        return await self.client.exists(self._make_key(key)) > 0

    async def clear_pattern(self, pattern: str) -> None:
        """Clear all keys matching pattern."""
        full_pattern = self._make_key(pattern)
        async for key in self.client.scan_iter(match=full_pattern):
            await self.client.delete(key)
