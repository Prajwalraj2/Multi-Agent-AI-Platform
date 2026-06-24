"""Health check endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.database import get_db
from src.config.redis import get_redis
from src.config.settings import get_settings
from src.schemas.base import HealthResponse

router = APIRouter(prefix="/health", tags=["Health"])
settings = get_settings()


@router.get("", response_model=HealthResponse)
async def health_check():
    """
    Basic health check endpoint.
    Returns application status without checking external services.
    """
    return HealthResponse(
        status="healthy",
        version="0.1.0",
        environment=settings.app_env,
        timestamp=datetime.now(timezone.utc),
        services={},
    )


@router.get("/ready", response_model=HealthResponse)
async def readiness_check(
    db: AsyncSession = Depends(get_db),
):
    """
    Readiness check - verifies all services are accessible.
    Used by Kubernetes readiness probes.
    """
    services = {}
    overall_status = "healthy"

    # Check PostgreSQL
    try:
        await db.execute(text("SELECT 1"))
        services["postgres"] = "healthy"
    except Exception as e:
        services["postgres"] = f"unhealthy: {str(e)}"
        overall_status = "unhealthy"

    # Check Redis
    try:
        redis = await get_redis()
        await redis.ping()
        services["redis"] = "healthy"
    except Exception as e:
        services["redis"] = f"unhealthy: {str(e)}"
        overall_status = "unhealthy"

    return HealthResponse(
        status=overall_status,
        version="0.1.0",
        environment=settings.app_env,
        timestamp=datetime.now(timezone.utc),
        services=services,
    )


@router.get("/live")
async def liveness_check():
    """
    Liveness check - simple check that the service is running.
    Used by Kubernetes liveness probes.
    """
    return {"status": "alive"}
