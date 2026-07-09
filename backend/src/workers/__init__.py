"""
Workers Package.

WHAT:
    Background task workers using ARQ (Redis-based queue).

WHY:
    - Async Processing: Heavy tasks don't block API
    - Reliability: Tasks persist in Redis
    - Scalability: Run multiple workers

WORKERS:
    - agent_worker: Runs AI agent tasks
"""

from src.workers.agent_worker import (
    run_agent_task,
    resume_agent_task,
    WorkerSettings,
)

__all__ = [
    "run_agent_task",
    "resume_agent_task",
    "WorkerSettings",
]
