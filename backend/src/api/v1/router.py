"""
API v1 Router - Aggregates all v1 routes.

WHAT:
    Central router that combines all API v1 endpoints into a single
    router that can be mounted at /api/v1.

WHY:
    - Organization: All v1 routes in one place
    - Versioning: Easy to create v2 by copying this pattern
    - Modularity: Each feature in its own router file
"""

from fastapi import APIRouter

from src.api.v1 import (
    health,
    auth,
    users,
    organizations,
    agents,
    tasks,
    approvals,
    schedules,
    notifications,
    analytics,
)

router = APIRouter(prefix="/v1")

# =============================================================================
# INCLUDE ALL V1 ROUTERS
# =============================================================================

# Health check endpoints (no auth required)
router.include_router(health.router)

# Authentication endpoints (register, login, password reset, etc.)
router.include_router(auth.router)

# User management endpoints (admin only)
router.include_router(users.router)

# Organization management endpoints
router.include_router(organizations.router)

# Agent management endpoints
router.include_router(agents.router)

# Task management endpoints
router.include_router(tasks.router)

# Approval management endpoints (human-in-the-loop)
router.include_router(approvals.router)

# Schedule management endpoints (recurring tasks)
router.include_router(schedules.router)

# Notification management endpoints
router.include_router(notifications.router)

# Analytics endpoints (dashboard metrics)
router.include_router(analytics.router)

# =============================================================================
# TODO: Add more routers as they are created
# =============================================================================
# router.include_router(integrations.router)
# router.include_router(webhooks.router)
# router.include_router(documents.router)
