"""Main API router - aggregates all API versions."""

from fastapi import APIRouter

from src.api.v1.router import router as v1_router

router = APIRouter(prefix="/api")

# Include versioned routers
router.include_router(v1_router)
