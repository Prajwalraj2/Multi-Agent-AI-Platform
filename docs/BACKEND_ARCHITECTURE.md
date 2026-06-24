# Multi-Agentic Company Platform
## Backend Architecture - Complete Deep Dive

> **Purpose**: Complete backend specification including all libraries, files, APIs, database schema, and production practices.

---

# Table of Contents

1. [Overview](#1-overview)
2. [Technology Stack & Libraries](#2-technology-stack--libraries)
3. [Project Structure](#3-project-structure)
4. [Configuration & Environment](#4-configuration--environment)
5. [Database Schema](#5-database-schema)
6. [API Routes - Complete List](#6-api-routes---complete-list)
7. [Service Layer Architecture](#7-service-layer-architecture)
8. [File-by-File Breakdown](#8-file-by-file-breakdown)
9. [Request Flow - End to End](#9-request-flow---end-to-end)
10. [Error Handling](#10-error-handling)
11. [Authentication & Authorization](#11-authentication--authorization)
12. [Background Jobs & Queues](#12-background-jobs--queues)
13. [Caching Strategy](#13-caching-strategy)
14. [Logging & Monitoring](#14-logging--monitoring)
15. [Testing Strategy](#15-testing-strategy)
16. [Production Best Practices](#16-production-best-practices)

---

# 1. Overview

## Backend Architecture Pattern

We follow a **Clean Architecture** / **Hexagonal Architecture** pattern:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              PRESENTATION LAYER                              │
│                         (API Routes, Request Handlers)                       │
├─────────────────────────────────────────────────────────────────────────────┤
│                              APPLICATION LAYER                               │
│                    (Use Cases, Business Logic, Services)                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                               DOMAIN LAYER                                   │
│                      (Entities, Value Objects, Interfaces)                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                            INFRASTRUCTURE LAYER                              │
│              (Database, External APIs, Message Queues, Cache)                │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Key Principles

1. **Separation of Concerns** - Each layer has distinct responsibilities
2. **Dependency Inversion** - High-level modules don't depend on low-level modules
3. **Single Responsibility** - Each class/function has one job
4. **Repository Pattern** - Abstract database operations
5. **Service Pattern** - Business logic in service classes
6. **DTO Pattern** - Data Transfer Objects for API boundaries

---

# 2. Technology Stack & Libraries

## Complete Library List

### Core Framework

| Library | Version | Purpose | Usage |
|---------|---------|---------|-------|
| `fastapi` | 0.111+ | Web framework | Main API framework, async support, auto OpenAPI docs |
| `uvicorn` | 0.30+ | ASGI server | Production server with uvloop |
| `pydantic` | 2.7+ | Data validation | Request/response models, settings management |
| `pydantic-settings` | 2.2+ | Settings management | Environment variables, config files |
| `python-multipart` | 0.0.9+ | Form data | File uploads |
| `python-jose[cryptography]` | 3.3+ | JWT handling | Token generation and validation |
| `passlib[bcrypt]` | 1.7+ | Password hashing | Secure password storage |

### Database & ORM

| Library | Version | Purpose | Usage |
|---------|---------|---------|-------|
| `sqlalchemy` | 2.0+ | ORM | Database models, queries, migrations base |
| `asyncpg` | 0.29+ | PostgreSQL driver | Async PostgreSQL connections |
| `alembic` | 1.13+ | Migrations | Database schema migrations |
| `sqlalchemy-utils` | 0.41+ | SQLAlchemy utilities | Extra column types, helpers |

### Caching & Queues

| Library | Version | Purpose | Usage |
|---------|---------|---------|-------|
| `redis` | 5.0+ | Redis client | Caching, pub/sub, sessions |
| `redis-om` | 0.2+ | Redis ORM | Redis object mapping (optional) |
| `arq` | 0.25+ | Task queue | Background jobs (alternative to Celery, lighter) |
| `celery` | 5.3+ | Task queue | Heavy background jobs (optional, if needed) |

### AI & Agents

| Library | Version | Purpose | Usage |
|---------|---------|---------|-------|
| `langchain` | 0.2+ | LLM framework | Tools, chains, prompts |
| `langchain-openai` | 0.1+ | OpenAI integration | GPT models |
| `langchain-anthropic` | 0.1+ | Anthropic integration | Claude models |
| `langchain-community` | 0.2+ | Community integrations | Various tools |
| `langgraph` | 0.1+ | Agent graphs | Stateful agent workflows |
| `langgraph-checkpoint-postgres` | 0.1+ | Graph checkpointing | Persist agent state |
| `openai` | 1.30+ | OpenAI SDK | Direct API calls when needed |
| `tiktoken` | 0.7+ | Token counting | Count tokens for cost tracking |

### Vector Database & Embeddings

| Library | Version | Purpose | Usage |
|---------|---------|---------|-------|
| `qdrant-client` | 1.9+ | Qdrant client | Vector database operations |
| `sentence-transformers` | 2.7+ | Embeddings | Local embedding generation |

### HTTP & External APIs

| Library | Version | Purpose | Usage |
|---------|---------|---------|-------|
| `httpx` | 0.27+ | HTTP client | Async HTTP requests to external APIs |
| `aiohttp` | 3.9+ | HTTP client | Alternative async client |
| `requests` | 2.31+ | HTTP client | Sync HTTP (for simple cases) |
| `authlib` | 1.3+ | OAuth | OAuth client implementation |

### File Storage

| Library | Version | Purpose | Usage |
|---------|---------|---------|-------|
| `boto3` | 1.34+ | AWS SDK | S3 operations |
| `aioboto3` | 12.4+ | Async AWS SDK | Async S3 operations |
| `minio` | 7.2+ | MinIO client | Self-hosted S3-compatible storage |

### Utilities

| Library | Version | Purpose | Usage |
|---------|---------|---------|-------|
| `python-dateutil` | 2.9+ | Date utilities | Date parsing, timezones |
| `pytz` | 2024.1+ | Timezones | Timezone handling |
| `croniter` | 2.0+ | Cron parsing | Parse cron expressions for scheduler |
| `structlog` | 24.1+ | Logging | Structured logging |
| `sentry-sdk` | 2.1+ | Error tracking | Error reporting to Sentry |
| `prometheus-client` | 0.20+ | Metrics | Prometheus metrics |
| `tenacity` | 8.3+ | Retries | Retry logic with backoff |
| `orjson` | 3.10+ | JSON | Fast JSON serialization |
| `python-slugify` | 8.0+ | Slugs | URL-safe slug generation |
| `nanoid` | 2.0+ | IDs | Short unique ID generation |
| `email-validator` | 2.1+ | Email validation | Validate email addresses |

### Security

| Library | Version | Purpose | Usage |
|---------|---------|---------|-------|
| `cryptography` | 42.0+ | Encryption | Encrypt sensitive data |
| `python-dotenv` | 1.0+ | Environment | Load .env files |
| `secrets` | (stdlib) | Secrets | Secure random generation |

### Development & Testing

| Library | Version | Purpose | Usage |
|---------|---------|---------|-------|
| `pytest` | 8.2+ | Testing | Test framework |
| `pytest-asyncio` | 0.23+ | Async testing | Async test support |
| `pytest-cov` | 5.0+ | Coverage | Test coverage |
| `httpx` | 0.27+ | Test client | API testing |
| `factory-boy` | 3.3+ | Fixtures | Test data factories |
| `faker` | 25.0+ | Fake data | Generate fake test data |
| `ruff` | 0.4+ | Linting | Fast linter |
| `mypy` | 1.10+ | Type checking | Static type analysis |
| `black` | 24.4+ | Formatting | Code formatting |
| `pre-commit` | 3.7+ | Git hooks | Pre-commit checks |

---

## pyproject.toml (using uv)

```toml
[project]
name = "macp-backend"
version = "0.1.0"
description = "Multi-Agentic Company Platform Backend"
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    # Core
    "fastapi>=0.111.0",
    "uvicorn[standard]>=0.30.0",
    "pydantic>=2.7.0",
    "pydantic-settings>=2.2.0",
    "python-multipart>=0.0.9",
    "python-jose[cryptography]>=3.3.0",
    "passlib[bcrypt]>=1.7.4",
    
    # Database
    "sqlalchemy>=2.0.30",
    "asyncpg>=0.29.0",
    "alembic>=1.13.0",
    "sqlalchemy-utils>=0.41.0",
    
    # Cache & Queue
    "redis>=5.0.0",
    "arq>=0.25.0",
    
    # AI & Agents
    "langchain>=0.2.0",
    "langchain-openai>=0.1.0",
    "langchain-anthropic>=0.1.0",
    "langchain-community>=0.2.0",
    "langgraph>=0.1.0",
    "openai>=1.30.0",
    "tiktoken>=0.7.0",
    
    # Vector DB
    "qdrant-client>=1.9.0",
    
    # HTTP
    "httpx>=0.27.0",
    "authlib>=1.3.0",
    
    # Storage
    "boto3>=1.34.0",
    "aioboto3>=12.4.0",
    
    # Utilities
    "python-dateutil>=2.9.0",
    "pytz>=2024.1",
    "croniter>=2.0.0",
    "structlog>=24.1.0",
    "sentry-sdk[fastapi]>=2.1.0",
    "prometheus-client>=0.20.0",
    "tenacity>=8.3.0",
    "orjson>=3.10.0",
    "python-slugify>=8.0.0",
    "nanoid>=2.0.0",
    "email-validator>=2.1.0",
    "cryptography>=42.0.0",
    "python-dotenv>=1.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.2.0",
    "pytest-asyncio>=0.23.0",
    "pytest-cov>=5.0.0",
    "factory-boy>=3.3.0",
    "faker>=25.0.0",
    "ruff>=0.4.0",
    "mypy>=1.10.0",
    "black>=24.4.0",
    "pre-commit>=3.7.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "N", "W", "B", "C4", "UP"]
ignore = ["E501"]

[tool.mypy]
python_version = "3.11"
strict = true
ignore_missing_imports = true

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

---

# 3. Project Structure

## Complete Folder Structure

```
backend/
├── pyproject.toml                    # Project dependencies (uv)
├── uv.lock                           # Lock file
├── .env.example                      # Environment template
├── .env                              # Local environment (git ignored)
├── alembic.ini                       # Alembic configuration
├── Dockerfile                        # Production Dockerfile
├── Dockerfile.dev                    # Development Dockerfile
├── docker-compose.yml                # Local development compose
├── Makefile                          # Common commands
├── README.md                         # Backend documentation
│
├── alembic/                          # Database migrations
│   ├── env.py                        # Alembic environment
│   ├── script.py.mako                # Migration template
│   └── versions/                     # Migration files
│       ├── 001_initial.py
│       ├── 002_add_agents.py
│       └── ...
│
├── src/                              # Source code
│   ├── __init__.py
│   │
│   ├── main.py                       # Application entry point
│   ├── app.py                        # FastAPI app factory
│   │
│   ├── config/                       # Configuration
│   │   ├── __init__.py
│   │   ├── settings.py               # Pydantic settings
│   │   ├── database.py               # Database configuration
│   │   ├── redis.py                  # Redis configuration
│   │   ├── storage.py                # S3/MinIO configuration
│   │   └── constants.py              # Application constants
│   │
│   ├── core/                         # Core utilities
│   │   ├── __init__.py
│   │   ├── security.py               # JWT, password hashing
│   │   ├── exceptions.py             # Custom exceptions
│   │   ├── dependencies.py           # FastAPI dependencies
│   │   ├── middleware.py             # Custom middleware
│   │   ├── pagination.py             # Pagination utilities
│   │   ├── responses.py              # Standard response formats
│   │   └── utils.py                  # General utilities
│   │
│   ├── models/                       # SQLAlchemy models (Domain Layer)
│   │   ├── __init__.py
│   │   ├── base.py                   # Base model class
│   │   ├── mixins.py                 # Model mixins (timestamps, soft delete)
│   │   ├── user.py                   # User model
│   │   ├── organization.py           # Organization model
│   │   ├── membership.py             # User-Org membership
│   │   ├── product.py                # Product model
│   │   ├── agent.py                  # Agent model
│   │   ├── agent_version.py          # Agent version history
│   │   ├── task.py                   # Task model
│   │   ├── task_log.py               # Task execution logs
│   │   ├── approval.py               # Approval requests
│   │   ├── schedule.py               # Scheduled jobs
│   │   ├── integration.py            # Connected integrations
│   │   ├── credential.py             # OAuth credentials
│   │   ├── webhook.py                # Webhook configurations
│   │   ├── webhook_log.py            # Webhook logs
│   │   ├── document.py               # Knowledge base documents
│   │   ├── notification.py           # User notifications
│   │   └── audit_log.py              # Audit trail
│   │
│   ├── schemas/                      # Pydantic schemas (DTOs)
│   │   ├── __init__.py
│   │   ├── base.py                   # Base schemas
│   │   ├── auth.py                   # Auth request/response
│   │   ├── user.py                   # User schemas
│   │   ├── organization.py           # Organization schemas
│   │   ├── product.py                # Product schemas
│   │   ├── agent.py                  # Agent schemas
│   │   ├── task.py                   # Task schemas
│   │   ├── approval.py               # Approval schemas
│   │   ├── schedule.py               # Schedule schemas
│   │   ├── integration.py            # Integration schemas
│   │   ├── webhook.py                # Webhook schemas
│   │   ├── document.py               # Document schemas
│   │   ├── notification.py           # Notification schemas
│   │   └── common.py                 # Shared schemas (pagination, etc.)
│   │
│   ├── repositories/                 # Data access layer
│   │   ├── __init__.py
│   │   ├── base.py                   # Base repository
│   │   ├── user.py                   # User repository
│   │   ├── organization.py           # Organization repository
│   │   ├── product.py                # Product repository
│   │   ├── agent.py                  # Agent repository
│   │   ├── task.py                   # Task repository
│   │   ├── approval.py               # Approval repository
│   │   ├── schedule.py               # Schedule repository
│   │   ├── integration.py            # Integration repository
│   │   ├── document.py               # Document repository
│   │   └── notification.py           # Notification repository
│   │
│   ├── services/                     # Business logic layer
│   │   ├── __init__.py
│   │   ├── auth.py                   # Authentication service
│   │   ├── user.py                   # User service
│   │   ├── organization.py           # Organization service
│   │   ├── product.py                # Product service
│   │   ├── agent.py                  # Agent management service
│   │   ├── task.py                   # Task service
│   │   ├── approval.py               # Approval service
│   │   ├── schedule.py               # Schedule service
│   │   ├── integration.py            # Integration service
│   │   ├── knowledge.py              # Knowledge base service
│   │   ├── notification.py           # Notification service
│   │   ├── analytics.py              # Analytics service
│   │   └── storage.py                # File storage service
│   │
│   ├── api/                          # API routes (Presentation Layer)
│   │   ├── __init__.py
│   │   ├── router.py                 # Main router aggregator
│   │   ├── deps.py                   # Route dependencies
│   │   │
│   │   └── v1/                       # API version 1
│   │       ├── __init__.py
│   │       ├── router.py             # V1 router aggregator
│   │       ├── auth.py               # Auth endpoints
│   │       ├── users.py              # User endpoints
│   │       ├── organizations.py      # Organization endpoints
│   │       ├── products.py           # Product endpoints
│   │       ├── agents.py             # Agent endpoints
│   │       ├── tasks.py              # Task endpoints
│   │       ├── approvals.py          # Approval endpoints
│   │       ├── schedules.py          # Schedule endpoints
│   │       ├── integrations.py       # Integration endpoints
│   │       ├── webhooks.py           # Webhook endpoints
│   │       ├── documents.py          # Document/knowledge endpoints
│   │       ├── notifications.py      # Notification endpoints
│   │       ├── analytics.py          # Analytics endpoints
│   │       └── health.py             # Health check endpoints
│   │
│   ├── agents/                       # AI Agent system
│   │   ├── __init__.py
│   │   ├── orchestrator.py           # Agent orchestrator
│   │   ├── registry.py               # Agent registry
│   │   ├── executor.py               # Agent executor
│   │   ├── state.py                  # Agent state definitions
│   │   │
│   │   ├── graphs/                   # LangGraph definitions
│   │   │   ├── __init__.py
│   │   │   ├── base.py               # Base graph builder
│   │   │   ├── developer.py          # Developer agent graph
│   │   │   ├── qa.py                 # QA agent graph
│   │   │   ├── devops.py             # DevOps agent graph
│   │   │   ├── marketing.py          # Marketing agent graph
│   │   │   ├── content.py            # Content agent graph
│   │   │   ├── competitor.py         # Competitor watch graph
│   │   │   └── ceo.py                # CEO agent graph
│   │   │
│   │   ├── tools/                    # Agent tools
│   │   │   ├── __init__.py
│   │   │   ├── base.py               # Base tool class
│   │   │   ├── github.py             # GitHub tools
│   │   │   ├── slack.py              # Slack tools
│   │   │   ├── email.py              # Email tools
│   │   │   ├── web_search.py         # Web search tools
│   │   │   ├── knowledge.py          # Knowledge base tools
│   │   │   ├── approval.py           # Approval request tools
│   │   │   ├── delegation.py         # Agent delegation tools
│   │   │   └── file.py               # File operation tools
│   │   │
│   │   ├── prompts/                  # Agent prompts
│   │   │   ├── __init__.py
│   │   │   ├── system.py             # System prompts
│   │   │   ├── developer.py          # Developer prompts
│   │   │   ├── marketing.py          # Marketing prompts
│   │   │   └── templates.py          # Prompt templates
│   │   │
│   │   └── memory/                   # Agent memory
│   │       ├── __init__.py
│   │       ├── short_term.py         # Short-term memory (Redis)
│   │       └── long_term.py          # Long-term memory (Qdrant)
│   │
│   ├── integrations/                 # External integrations
│   │   ├── __init__.py
│   │   ├── base.py                   # Base integration class
│   │   ├── oauth.py                  # OAuth handler
│   │   │
│   │   ├── github/                   # GitHub integration
│   │   │   ├── __init__.py
│   │   │   ├── client.py             # GitHub API client
│   │   │   ├── webhooks.py           # GitHub webhook handlers
│   │   │   └── tools.py              # GitHub tools for agents
│   │   │
│   │   ├── slack/                    # Slack integration
│   │   │   ├── __init__.py
│   │   │   ├── client.py
│   │   │   ├── webhooks.py
│   │   │   └── tools.py
│   │   │
│   │   ├── linear/                   # Linear integration
│   │   │   ├── __init__.py
│   │   │   ├── client.py
│   │   │   └── tools.py
│   │   │
│   │   └── ...                       # Other integrations
│   │
│   ├── workers/                      # Background workers
│   │   ├── __init__.py
│   │   ├── main.py                   # Worker entry point
│   │   ├── tasks.py                  # Task definitions
│   │   ├── scheduler.py              # Scheduler worker
│   │   ├── notification.py           # Notification worker
│   │   └── indexing.py               # Document indexing worker
│   │
│   ├── websocket/                    # WebSocket handlers
│   │   ├── __init__.py
│   │   ├── manager.py                # Connection manager
│   │   ├── handlers.py               # Message handlers
│   │   └── events.py                 # Event types
│   │
│   └── db/                           # Database utilities
│       ├── __init__.py
│       ├── session.py                # Session management
│       ├── base.py                   # Base for models
│       └── init_db.py                # Database initialization
│
├── tests/                            # Test suite
│   ├── __init__.py
│   ├── conftest.py                   # Test fixtures
│   │
│   ├── unit/                         # Unit tests
│   │   ├── __init__.py
│   │   ├── test_services/
│   │   ├── test_repositories/
│   │   └── test_utils/
│   │
│   ├── integration/                  # Integration tests
│   │   ├── __init__.py
│   │   ├── test_api/
│   │   └── test_agents/
│   │
│   └── e2e/                          # End-to-end tests
│       ├── __init__.py
│       └── test_workflows/
│
├── scripts/                          # Utility scripts
│   ├── seed_db.py                    # Seed database
│   ├── create_admin.py               # Create admin user
│   └── migrate.py                    # Run migrations
│
└── docs/                             # API documentation
    ├── api.md
    └── architecture.md
```

---

# 4. Configuration & Environment

## Environment Variables (.env.example)

```bash
# =============================================================================
# APPLICATION
# =============================================================================
APP_NAME="MACP Backend"
APP_ENV=development  # development, staging, production
DEBUG=true
SECRET_KEY=your-super-secret-key-change-in-production
API_V1_PREFIX=/api/v1

# Server
HOST=0.0.0.0
PORT=8000
WORKERS=4  # For production
RELOAD=true  # For development

# =============================================================================
# DATABASE
# =============================================================================
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/macp
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10
DATABASE_POOL_TIMEOUT=30

# =============================================================================
# REDIS
# =============================================================================
REDIS_URL=redis://localhost:6379/0
REDIS_CACHE_DB=1
REDIS_QUEUE_DB=2

# =============================================================================
# AUTHENTICATION
# =============================================================================
JWT_SECRET_KEY=your-jwt-secret-key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# =============================================================================
# AI / LLM
# =============================================================================
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
DEFAULT_LLM_MODEL=gpt-4o
DEFAULT_EMBEDDING_MODEL=text-embedding-3-small

# =============================================================================
# VECTOR DATABASE (QDRANT)
# =============================================================================
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_API_KEY=  # Optional for cloud

# =============================================================================
# STORAGE (S3/MINIO)
# =============================================================================
S3_ENDPOINT_URL=http://localhost:9000
S3_ACCESS_KEY=minioadmin
S3_SECRET_KEY=minioadmin
S3_BUCKET_NAME=macp-storage
S3_REGION=us-east-1

# =============================================================================
# INTEGRATIONS
# =============================================================================
# GitHub
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=
GITHUB_WEBHOOK_SECRET=

# Slack
SLACK_CLIENT_ID=
SLACK_CLIENT_SECRET=
SLACK_SIGNING_SECRET=

# =============================================================================
# EMAIL
# =============================================================================
SMTP_HOST=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USER=apikey
SMTP_PASSWORD=your-sendgrid-api-key
EMAIL_FROM=noreply@yourdomain.com

# =============================================================================
# MONITORING
# =============================================================================
SENTRY_DSN=
LOG_LEVEL=INFO
ENABLE_METRICS=true

# =============================================================================
# CORS
# =============================================================================
CORS_ORIGINS=["http://localhost:3000","https://yourdomain.com"]
```

## Settings Class (src/config/settings.py)

```python
from functools import lru_cache
from typing import List
from pydantic import PostgresDsn, RedisDsn, AnyHttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
    # Application
    app_name: str = "MACP Backend"
    app_env: str = "development"
    debug: bool = False
    secret_key: str
    api_v1_prefix: str = "/api/v1"
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4
    reload: bool = False
    
    # Database
    database_url: PostgresDsn
    database_pool_size: int = 20
    database_max_overflow: int = 10
    database_pool_timeout: int = 30
    
    # Redis
    redis_url: RedisDsn
    redis_cache_db: int = 1
    redis_queue_db: int = 2
    
    # Authentication
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    
    # AI/LLM
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    default_llm_model: str = "gpt-4o"
    default_embedding_model: str = "text-embedding-3-small"
    
    # Qdrant
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    qdrant_api_key: str | None = None
    
    # S3/MinIO
    s3_endpoint_url: str | None = None
    s3_access_key: str
    s3_secret_key: str
    s3_bucket_name: str = "macp-storage"
    s3_region: str = "us-east-1"
    
    # Email
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    email_from: str = "noreply@example.com"
    
    # Monitoring
    sentry_dsn: str | None = None
    log_level: str = "INFO"
    enable_metrics: bool = True
    
    # CORS
    cors_origins: List[AnyHttpUrl] = []
    
    @property
    def is_production(self) -> bool:
        return self.app_env == "production"
    
    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
```

---

# 5. Database Schema

## Complete Database Schema

### Entity Relationship Diagram (ERD)

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                                    DATABASE SCHEMA                                       │
└─────────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│     users       │       │  organizations  │       │   memberships   │
├─────────────────┤       ├─────────────────┤       ├─────────────────┤
│ id (PK)         │       │ id (PK)         │       │ id (PK)         │
│ email           │       │ name            │       │ user_id (FK)    │──┐
│ hashed_password │       │ slug            │       │ org_id (FK)     │──┼──┐
│ full_name       │       │ plan            │       │ role            │  │  │
│ avatar_url      │       │ settings (JSON) │       │ permissions     │  │  │
│ is_active       │       │ created_at      │       │ created_at      │  │  │
│ is_superuser    │       │ updated_at      │       └─────────────────┘  │  │
│ email_verified  │       └─────────────────┘                            │  │
│ created_at      │              │                                       │  │
│ updated_at      │──────────────┼───────────────────────────────────────┘  │
└─────────────────┘              │                                          │
                                 │◄─────────────────────────────────────────┘
                                 │
        ┌────────────────────────┼────────────────────────────────┐
        │                        │                                │
        ▼                        ▼                                ▼
┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│    products     │       │     agents      │       │  integrations   │
├─────────────────┤       ├─────────────────┤       ├─────────────────┤
│ id (PK)         │       │ id (PK)         │       │ id (PK)         │
│ org_id (FK)     │       │ org_id (FK)     │       │ org_id (FK)     │
│ name            │       │ name            │       │ provider        │
│ slug            │       │ slug            │       │ status          │
│ description     │       │ type            │       │ scopes          │
│ website         │       │ category        │       │ metadata (JSON) │
│ features (JSON) │       │ description     │       │ created_at      │
│ competitors     │       │ instructions    │       │ updated_at      │
│ settings (JSON) │       │ model           │       └─────────────────┘
│ created_at      │       │ temperature     │              │
│ updated_at      │       │ tools (JSON)    │              │
└─────────────────┘       │ permissions     │              ▼
        │                 │ status          │       ┌─────────────────┐
        │                 │ is_system       │       │   credentials   │
        │                 │ parent_id (FK)  │       ├─────────────────┤
        │                 │ created_by (FK) │       │ id (PK)         │
        │                 │ created_at      │       │ integration_id  │
        │                 │ updated_at      │       │ access_token    │
        │                 └─────────────────┘       │ refresh_token   │
        │                        │                  │ token_type      │
        │                        │                  │ expires_at      │
        │                        │                  │ scopes          │
        │                        │                  │ encrypted       │
        ▼                        ▼                  │ created_at      │
┌─────────────────┐       ┌─────────────────┐       │ updated_at      │
│    documents    │       │     tasks       │       └─────────────────┘
├─────────────────┤       ├─────────────────┤
│ id (PK)         │       │ id (PK)         │       ┌─────────────────┐
│ org_id (FK)     │       │ org_id (FK)     │       │   agent_versions│
│ product_id (FK) │       │ agent_id (FK)   │       ├─────────────────┤
│ title           │       │ product_id (FK) │       │ id (PK)         │
│ content         │       │ parent_task_id  │       │ agent_id (FK)   │
│ file_path       │       │ type            │       │ version         │
│ file_type       │       │ title           │       │ instructions    │
│ mime_type       │       │ description     │       │ model           │
│ size_bytes      │       │ input (JSON)    │       │ tools (JSON)    │
│ is_indexed      │       │ output (JSON)   │       │ config (JSON)   │
│ metadata (JSON) │       │ status          │       │ created_by (FK) │
│ created_at      │       │ priority        │       │ created_at      │
│ updated_at      │       │ scheduled_at    │       └─────────────────┘
└─────────────────┘       │ started_at      │
                          │ completed_at    │       ┌─────────────────┐
                          │ error           │       │   task_logs     │
                          │ retries         │       ├─────────────────┤
                          │ created_by (FK) │       │ id (PK)         │
                          │ created_at      │       │ task_id (FK)    │
                          │ updated_at      │       │ level           │
                          └─────────────────┘       │ message         │
                                 │                  │ data (JSON)     │
                                 │                  │ timestamp       │
                                 ▼                  └─────────────────┘
                          ┌─────────────────┐
                          │    approvals    │       ┌─────────────────┐
                          ├─────────────────┤       │    schedules    │
                          │ id (PK)         │       ├─────────────────┤
                          │ org_id (FK)     │       │ id (PK)         │
                          │ task_id (FK)    │       │ org_id (FK)     │
                          │ agent_id (FK)   │       │ agent_id (FK)   │
                          │ type            │       │ name            │
                          │ title           │       │ description     │
                          │ description     │       │ cron_expression │
                          │ data (JSON)     │       │ task_config     │
                          │ status          │       │ is_active       │
                          │ decision        │       │ last_run_at     │
                          │ decided_by (FK) │       │ next_run_at     │
                          │ decided_at      │       │ created_by (FK) │
                          │ feedback        │       │ created_at      │
                          │ created_at      │       │ updated_at      │
                          │ updated_at      │       └─────────────────┘
                          └─────────────────┘

┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│    webhooks     │       │  webhook_logs   │       │  notifications  │
├─────────────────┤       ├─────────────────┤       ├─────────────────┤
│ id (PK)         │       │ id (PK)         │       │ id (PK)         │
│ org_id (FK)     │       │ webhook_id (FK) │       │ user_id (FK)    │
│ integration_id  │       │ event_type      │       │ org_id (FK)     │
│ name            │       │ payload (JSON)  │       │ type            │
│ url             │       │ headers (JSON)  │       │ title           │
│ secret          │       │ status          │       │ message         │
│ events (JSON)   │       │ response_code   │       │ data (JSON)     │
│ is_active       │       │ error           │       │ is_read         │
│ created_at      │       │ processed_at    │       │ created_at      │
│ updated_at      │       │ created_at      │       └─────────────────┘
└─────────────────┘       └─────────────────┘

┌─────────────────┐
│   audit_logs    │
├─────────────────┤
│ id (PK)         │
│ org_id (FK)     │
│ user_id (FK)    │
│ agent_id (FK)   │
│ action          │
│ resource_type   │
│ resource_id     │
│ old_data (JSON) │
│ new_data (JSON) │
│ ip_address      │
│ user_agent      │
│ created_at      │
└─────────────────┘
```

---

## SQLAlchemy Models

### Base Model (src/models/base.py)

```python
import uuid
from datetime import datetime
from sqlalchemy import Column, DateTime, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, declared_attr


class Base(DeclarativeBase):
    """Base class for all models."""
    
    @declared_attr
    def __tablename__(cls) -> str:
        """Generate table name from class name."""
        return cls.__name__.lower() + "s"


class TimestampMixin:
    """Mixin for created_at and updated_at timestamps."""
    
    created_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )


class SoftDeleteMixin:
    """Mixin for soft delete functionality."""
    
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    
    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None


class UUIDMixin:
    """Mixin for UUID primary key."""
    
    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )


class BaseModel(Base, UUIDMixin, TimestampMixin):
    """Base model with UUID and timestamps."""
    
    __abstract__ = True
```

### User Model (src/models/user.py)

```python
from sqlalchemy import Boolean, Column, String, Text
from sqlalchemy.orm import relationship
from src.models.base import BaseModel, SoftDeleteMixin


class User(BaseModel, SoftDeleteMixin):
    """User account model."""
    
    __tablename__ = "users"
    
    # Core fields
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    avatar_url = Column(Text, nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    is_superuser = Column(Boolean, default=False, nullable=False)
    email_verified = Column(Boolean, default=False, nullable=False)
    
    # Relationships
    memberships = relationship("Membership", back_populates="user", lazy="selectin")
    created_agents = relationship("Agent", back_populates="created_by_user", lazy="selectin")
    notifications = relationship("Notification", back_populates="user", lazy="selectin")
    
    def __repr__(self) -> str:
        return f"<User {self.email}>"
```

### Organization Model (src/models/organization.py)

```python
from sqlalchemy import Column, String, Text, Enum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
import enum
from src.models.base import BaseModel, SoftDeleteMixin


class PlanType(str, enum.Enum):
    FREE = "free"
    STARTER = "starter"
    GROWTH = "growth"
    BUSINESS = "business"
    ENTERPRISE = "enterprise"


class Organization(BaseModel, SoftDeleteMixin):
    """Organization/tenant model."""
    
    __tablename__ = "organizations"
    
    name = Column(String(255), nullable=False)
    slug = Column(String(255), unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    logo_url = Column(Text, nullable=True)
    
    plan = Column(Enum(PlanType), default=PlanType.FREE, nullable=False)
    settings = Column(JSONB, default=dict, nullable=False)
    
    # Relationships
    memberships = relationship("Membership", back_populates="organization", lazy="selectin")
    products = relationship("Product", back_populates="organization", lazy="selectin")
    agents = relationship("Agent", back_populates="organization", lazy="selectin")
    integrations = relationship("Integration", back_populates="organization", lazy="selectin")
    documents = relationship("Document", back_populates="organization", lazy="selectin")
    
    def __repr__(self) -> str:
        return f"<Organization {self.slug}>"
```

### Agent Model (src/models/agent.py)

```python
from sqlalchemy import Boolean, Column, String, Text, Float, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
import enum
from src.models.base import BaseModel, SoftDeleteMixin


class AgentCategory(str, enum.Enum):
    SDLC = "sdlc"
    MARKETING = "marketing"
    BUSINESS = "business"
    SUPPORT = "support"
    LEGAL = "legal"
    EXECUTIVE = "executive"
    CUSTOM = "custom"


class AgentType(str, enum.Enum):
    DEVELOPER = "developer"
    QA = "qa"
    DEVOPS = "devops"
    SECURITY = "security"
    RELEASE = "release"
    CONTENT = "content"
    SOCIAL = "social"
    ADS = "ads"
    ENGAGEMENT = "engagement"
    COMPETITOR = "competitor"
    RESEARCH = "research"
    CEO = "ceo"
    CUSTOM = "custom"


class AgentStatus(str, enum.Enum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"
    DISABLED = "disabled"


class Agent(BaseModel, SoftDeleteMixin):
    """AI Agent configuration model."""
    
    __tablename__ = "agents"
    
    # Identity
    name = Column(String(255), nullable=False)
    slug = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # Classification
    category = Column(Enum(AgentCategory), default=AgentCategory.CUSTOM, nullable=False)
    type = Column(Enum(AgentType), default=AgentType.CUSTOM, nullable=False)
    
    # Configuration
    instructions = Column(Text, nullable=False)  # System prompt
    model = Column(String(100), default="gpt-4o", nullable=False)
    temperature = Column(Float, default=0.7, nullable=False)
    max_tokens = Column(Integer, default=4000, nullable=False)
    
    # Tools and permissions
    tools = Column(JSONB, default=list, nullable=False)  # List of tool IDs
    permissions = Column(JSONB, default=dict, nullable=False)  # Permission config
    
    # Status
    status = Column(Enum(AgentStatus), default=AgentStatus.IDLE, nullable=False)
    is_system = Column(Boolean, default=False, nullable=False)  # Pre-built agent
    
    # Relationships
    org_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False)
    parent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=True)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    organization = relationship("Organization", back_populates="agents")
    parent = relationship("Agent", remote_side="Agent.id", backref="children")
    created_by_user = relationship("User", back_populates="created_agents")
    tasks = relationship("Task", back_populates="agent", lazy="selectin")
    versions = relationship("AgentVersion", back_populates="agent", lazy="selectin")
    schedules = relationship("Schedule", back_populates="agent", lazy="selectin")
    
    # Indexes
    __table_args__ = (
        Index("ix_agents_org_slug", "org_id", "slug", unique=True),
    )
    
    def __repr__(self) -> str:
        return f"<Agent {self.name}>"
```

### Task Model (src/models/task.py)

```python
from sqlalchemy import Column, String, Text, Integer, Enum, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
import enum
from src.models.base import BaseModel


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TaskType(str, enum.Enum):
    MANUAL = "manual"
    SCHEDULED = "scheduled"
    WEBHOOK = "webhook"
    DELEGATED = "delegated"


class Task(BaseModel):
    """Task execution model."""
    
    __tablename__ = "tasks"
    
    # Identity
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    
    # Type and priority
    type = Column(Enum(TaskType), default=TaskType.MANUAL, nullable=False)
    priority = Column(Enum(TaskPriority), default=TaskPriority.MEDIUM, nullable=False)
    status = Column(Enum(TaskStatus), default=TaskStatus.PENDING, nullable=False)
    
    # Input/Output
    input = Column(JSONB, default=dict, nullable=False)  # Task input data
    output = Column(JSONB, nullable=True)  # Task result
    error = Column(Text, nullable=True)  # Error message if failed
    
    # Execution tracking
    retries = Column(Integer, default=0, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    
    # Timestamps
    scheduled_at = Column(DateTime(timezone=True), nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    org_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=True)
    parent_task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id"), nullable=True)
    created_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    organization = relationship("Organization")
    agent = relationship("Agent", back_populates="tasks")
    product = relationship("Product")
    parent_task = relationship("Task", remote_side="Task.id", backref="subtasks")
    created_by = relationship("User")
    logs = relationship("TaskLog", back_populates="task", lazy="selectin")
    approval = relationship("Approval", back_populates="task", uselist=False)
    
    def __repr__(self) -> str:
        return f"<Task {self.title[:50]}>"
```

### Full Schema SQL (for reference)

```sql
-- =============================================================================
-- USERS
-- =============================================================================
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    avatar_url TEXT,
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    is_superuser BOOLEAN DEFAULT FALSE NOT NULL,
    email_verified BOOLEAN DEFAULT FALSE NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    deleted_at TIMESTAMPTZ
);
CREATE INDEX ix_users_email ON users(email);

-- =============================================================================
-- ORGANIZATIONS
-- =============================================================================
CREATE TABLE organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(255) NOT NULL UNIQUE,
    description TEXT,
    logo_url TEXT,
    plan VARCHAR(50) DEFAULT 'free' NOT NULL,
    settings JSONB DEFAULT '{}' NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    deleted_at TIMESTAMPTZ
);
CREATE INDEX ix_organizations_slug ON organizations(slug);

-- =============================================================================
-- MEMBERSHIPS
-- =============================================================================
CREATE TABLE memberships (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    role VARCHAR(50) NOT NULL DEFAULT 'member',
    permissions JSONB DEFAULT '{}' NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    UNIQUE(user_id, org_id)
);
CREATE INDEX ix_memberships_user ON memberships(user_id);
CREATE INDEX ix_memberships_org ON memberships(org_id);

-- =============================================================================
-- PRODUCTS
-- =============================================================================
CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(255) NOT NULL,
    description TEXT,
    website VARCHAR(500),
    features JSONB DEFAULT '[]' NOT NULL,
    competitors JSONB DEFAULT '[]' NOT NULL,
    settings JSONB DEFAULT '{}' NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    deleted_at TIMESTAMPTZ,
    UNIQUE(org_id, slug)
);
CREATE INDEX ix_products_org ON products(org_id);

-- =============================================================================
-- AGENTS
-- =============================================================================
CREATE TABLE agents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    parent_id UUID REFERENCES agents(id) ON DELETE SET NULL,
    created_by_id UUID NOT NULL REFERENCES users(id),
    
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(255) NOT NULL,
    description TEXT,
    
    category VARCHAR(50) NOT NULL DEFAULT 'custom',
    type VARCHAR(50) NOT NULL DEFAULT 'custom',
    
    instructions TEXT NOT NULL,
    model VARCHAR(100) NOT NULL DEFAULT 'gpt-4o',
    temperature FLOAT NOT NULL DEFAULT 0.7,
    max_tokens INTEGER NOT NULL DEFAULT 4000,
    
    tools JSONB DEFAULT '[]' NOT NULL,
    permissions JSONB DEFAULT '{}' NOT NULL,
    
    status VARCHAR(50) NOT NULL DEFAULT 'idle',
    is_system BOOLEAN DEFAULT FALSE NOT NULL,
    
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    deleted_at TIMESTAMPTZ,
    UNIQUE(org_id, slug)
);
CREATE INDEX ix_agents_org ON agents(org_id);
CREATE INDEX ix_agents_status ON agents(status);
CREATE INDEX ix_agents_category ON agents(category);

-- =============================================================================
-- AGENT VERSIONS
-- =============================================================================
CREATE TABLE agent_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    created_by_id UUID NOT NULL REFERENCES users(id),
    
    version INTEGER NOT NULL,
    instructions TEXT NOT NULL,
    model VARCHAR(100) NOT NULL,
    tools JSONB NOT NULL,
    config JSONB NOT NULL,
    
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    UNIQUE(agent_id, version)
);
CREATE INDEX ix_agent_versions_agent ON agent_versions(agent_id);

-- =============================================================================
-- TASKS
-- =============================================================================
CREATE TABLE tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    product_id UUID REFERENCES products(id) ON DELETE SET NULL,
    parent_task_id UUID REFERENCES tasks(id) ON DELETE SET NULL,
    created_by_id UUID REFERENCES users(id),
    
    title VARCHAR(500) NOT NULL,
    description TEXT,
    
    type VARCHAR(50) NOT NULL DEFAULT 'manual',
    priority VARCHAR(50) NOT NULL DEFAULT 'medium',
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    
    input JSONB DEFAULT '{}' NOT NULL,
    output JSONB,
    error TEXT,
    
    retries INTEGER DEFAULT 0 NOT NULL,
    max_retries INTEGER DEFAULT 3 NOT NULL,
    
    scheduled_at TIMESTAMPTZ,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);
CREATE INDEX ix_tasks_org ON tasks(org_id);
CREATE INDEX ix_tasks_agent ON tasks(agent_id);
CREATE INDEX ix_tasks_status ON tasks(status);
CREATE INDEX ix_tasks_created_at ON tasks(created_at DESC);

-- =============================================================================
-- TASK LOGS
-- =============================================================================
CREATE TABLE task_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    
    level VARCHAR(20) NOT NULL DEFAULT 'info',
    message TEXT NOT NULL,
    data JSONB,
    
    timestamp TIMESTAMPTZ DEFAULT NOW() NOT NULL
);
CREATE INDEX ix_task_logs_task ON task_logs(task_id);
CREATE INDEX ix_task_logs_timestamp ON task_logs(timestamp DESC);

-- =============================================================================
-- APPROVALS
-- =============================================================================
CREATE TABLE approvals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    task_id UUID REFERENCES tasks(id) ON DELETE CASCADE,
    agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    decided_by_id UUID REFERENCES users(id),
    
    type VARCHAR(50) NOT NULL,
    title VARCHAR(500) NOT NULL,
    description TEXT,
    data JSONB DEFAULT '{}' NOT NULL,
    
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    decision VARCHAR(50),
    feedback TEXT,
    
    decided_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ,
    
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);
CREATE INDEX ix_approvals_org ON approvals(org_id);
CREATE INDEX ix_approvals_status ON approvals(status);

-- =============================================================================
-- SCHEDULES
-- =============================================================================
CREATE TABLE schedules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    created_by_id UUID NOT NULL REFERENCES users(id),
    
    name VARCHAR(255) NOT NULL,
    description TEXT,
    
    cron_expression VARCHAR(100) NOT NULL,
    timezone VARCHAR(100) DEFAULT 'UTC' NOT NULL,
    
    task_config JSONB NOT NULL,
    
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    
    last_run_at TIMESTAMPTZ,
    next_run_at TIMESTAMPTZ,
    
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);
CREATE INDEX ix_schedules_org ON schedules(org_id);
CREATE INDEX ix_schedules_next_run ON schedules(next_run_at) WHERE is_active = TRUE;

-- =============================================================================
-- INTEGRATIONS
-- =============================================================================
CREATE TABLE integrations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    
    provider VARCHAR(100) NOT NULL,
    name VARCHAR(255),
    
    status VARCHAR(50) NOT NULL DEFAULT 'connected',
    scopes JSONB DEFAULT '[]' NOT NULL,
    metadata JSONB DEFAULT '{}' NOT NULL,
    
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    UNIQUE(org_id, provider)
);
CREATE INDEX ix_integrations_org ON integrations(org_id);

-- =============================================================================
-- CREDENTIALS
-- =============================================================================
CREATE TABLE credentials (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    integration_id UUID NOT NULL REFERENCES integrations(id) ON DELETE CASCADE,
    
    access_token TEXT NOT NULL,
    refresh_token TEXT,
    token_type VARCHAR(50) DEFAULT 'Bearer',
    
    expires_at TIMESTAMPTZ,
    scopes JSONB DEFAULT '[]' NOT NULL,
    
    -- All tokens are encrypted at rest
    encrypted BOOLEAN DEFAULT TRUE NOT NULL,
    
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);
CREATE INDEX ix_credentials_integration ON credentials(integration_id);

-- =============================================================================
-- WEBHOOKS
-- =============================================================================
CREATE TABLE webhooks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    integration_id UUID REFERENCES integrations(id) ON DELETE SET NULL,
    
    name VARCHAR(255) NOT NULL,
    url VARCHAR(500) NOT NULL,
    secret VARCHAR(255) NOT NULL,
    
    events JSONB DEFAULT '[]' NOT NULL,
    headers JSONB DEFAULT '{}' NOT NULL,
    
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);
CREATE INDEX ix_webhooks_org ON webhooks(org_id);

-- =============================================================================
-- WEBHOOK LOGS
-- =============================================================================
CREATE TABLE webhook_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    webhook_id UUID NOT NULL REFERENCES webhooks(id) ON DELETE CASCADE,
    
    event_type VARCHAR(100) NOT NULL,
    payload JSONB NOT NULL,
    headers JSONB,
    
    status VARCHAR(50) NOT NULL,
    response_code INTEGER,
    error TEXT,
    
    processed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);
CREATE INDEX ix_webhook_logs_webhook ON webhook_logs(webhook_id);
CREATE INDEX ix_webhook_logs_created ON webhook_logs(created_at DESC);

-- =============================================================================
-- DOCUMENTS
-- =============================================================================
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    product_id UUID REFERENCES products(id) ON DELETE SET NULL,
    
    title VARCHAR(500) NOT NULL,
    content TEXT,
    
    file_path VARCHAR(1000),
    file_type VARCHAR(50),
    mime_type VARCHAR(100),
    size_bytes BIGINT,
    
    is_indexed BOOLEAN DEFAULT FALSE NOT NULL,
    metadata JSONB DEFAULT '{}' NOT NULL,
    
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    deleted_at TIMESTAMPTZ
);
CREATE INDEX ix_documents_org ON documents(org_id);
CREATE INDEX ix_documents_indexed ON documents(is_indexed) WHERE deleted_at IS NULL;

-- =============================================================================
-- NOTIFICATIONS
-- =============================================================================
CREATE TABLE notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    
    type VARCHAR(100) NOT NULL,
    title VARCHAR(500) NOT NULL,
    message TEXT,
    data JSONB DEFAULT '{}' NOT NULL,
    
    is_read BOOLEAN DEFAULT FALSE NOT NULL,
    
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);
CREATE INDEX ix_notifications_user ON notifications(user_id);
CREATE INDEX ix_notifications_unread ON notifications(user_id, is_read) WHERE is_read = FALSE;

-- =============================================================================
-- AUDIT LOGS
-- =============================================================================
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    agent_id UUID REFERENCES agents(id) ON DELETE SET NULL,
    
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100) NOT NULL,
    resource_id UUID,
    
    old_data JSONB,
    new_data JSONB,
    
    ip_address INET,
    user_agent TEXT,
    
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);
CREATE INDEX ix_audit_logs_org ON audit_logs(org_id);
CREATE INDEX ix_audit_logs_resource ON audit_logs(resource_type, resource_id);
CREATE INDEX ix_audit_logs_created ON audit_logs(created_at DESC);
```

---

# 6. API Routes - Complete List

## All API Endpoints

### Authentication (`/api/v1/auth`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `POST` | `/auth/register` | Register new user | No |
| `POST` | `/auth/login` | Login, get tokens | No |
| `POST` | `/auth/logout` | Logout, invalidate refresh token | Yes |
| `POST` | `/auth/refresh` | Refresh access token | No (refresh token) |
| `POST` | `/auth/forgot-password` | Request password reset | No |
| `POST` | `/auth/reset-password` | Reset password with token | No |
| `POST` | `/auth/verify-email` | Verify email address | No |
| `GET` | `/auth/me` | Get current user | Yes |
| `PUT` | `/auth/me` | Update current user | Yes |
| `PUT` | `/auth/me/password` | Change password | Yes |

### Users (`/api/v1/users`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/users` | List users (admin) | Yes (admin) |
| `GET` | `/users/{id}` | Get user by ID | Yes (admin) |
| `PUT` | `/users/{id}` | Update user | Yes (admin) |
| `DELETE` | `/users/{id}` | Delete user | Yes (admin) |

### Organizations (`/api/v1/organizations`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/organizations` | List user's organizations | Yes |
| `POST` | `/organizations` | Create organization | Yes |
| `GET` | `/organizations/{id}` | Get organization | Yes |
| `PUT` | `/organizations/{id}` | Update organization | Yes (owner/admin) |
| `DELETE` | `/organizations/{id}` | Delete organization | Yes (owner) |
| `GET` | `/organizations/{id}/members` | List members | Yes |
| `POST` | `/organizations/{id}/members` | Invite member | Yes (admin) |
| `PUT` | `/organizations/{id}/members/{user_id}` | Update member role | Yes (admin) |
| `DELETE` | `/organizations/{id}/members/{user_id}` | Remove member | Yes (admin) |

### Products (`/api/v1/products`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/products` | List products | Yes |
| `POST` | `/products` | Create product | Yes |
| `GET` | `/products/{id}` | Get product | Yes |
| `PUT` | `/products/{id}` | Update product | Yes |
| `DELETE` | `/products/{id}` | Delete product | Yes |
| `GET` | `/products/{id}/competitors` | Get competitors | Yes |
| `PUT` | `/products/{id}/competitors` | Update competitors | Yes |

### Agents (`/api/v1/agents`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/agents` | List agents | Yes |
| `POST` | `/agents` | Create agent | Yes |
| `GET` | `/agents/{id}` | Get agent | Yes |
| `PUT` | `/agents/{id}` | Update agent | Yes |
| `DELETE` | `/agents/{id}` | Delete agent | Yes |
| `POST` | `/agents/{id}/start` | Start agent | Yes |
| `POST` | `/agents/{id}/stop` | Stop agent | Yes |
| `POST` | `/agents/{id}/pause` | Pause agent | Yes |
| `POST` | `/agents/{id}/resume` | Resume agent | Yes |
| `GET` | `/agents/{id}/status` | Get agent status | Yes |
| `GET` | `/agents/{id}/logs` | Get agent logs | Yes |
| `GET` | `/agents/{id}/tasks` | Get agent's tasks | Yes |
| `GET` | `/agents/{id}/versions` | Get version history | Yes |
| `POST` | `/agents/{id}/clone` | Clone agent | Yes |
| `GET` | `/agents/templates` | List agent templates | Yes |
| `GET` | `/agents/categories` | List agent categories | Yes |

### Tasks (`/api/v1/tasks`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/tasks` | List tasks | Yes |
| `POST` | `/tasks` | Create task | Yes |
| `GET` | `/tasks/{id}` | Get task | Yes |
| `PUT` | `/tasks/{id}` | Update task | Yes |
| `DELETE` | `/tasks/{id}` | Cancel task | Yes |
| `POST` | `/tasks/{id}/retry` | Retry failed task | Yes |
| `GET` | `/tasks/{id}/logs` | Get task logs | Yes |
| `GET` | `/tasks/{id}/subtasks` | Get subtasks | Yes |

### Approvals (`/api/v1/approvals`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/approvals` | List pending approvals | Yes |
| `GET` | `/approvals/{id}` | Get approval | Yes |
| `POST` | `/approvals/{id}/approve` | Approve | Yes |
| `POST` | `/approvals/{id}/reject` | Reject | Yes |
| `POST` | `/approvals/{id}/feedback` | Provide feedback | Yes |

### Schedules (`/api/v1/schedules`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/schedules` | List schedules | Yes |
| `POST` | `/schedules` | Create schedule | Yes |
| `GET` | `/schedules/{id}` | Get schedule | Yes |
| `PUT` | `/schedules/{id}` | Update schedule | Yes |
| `DELETE` | `/schedules/{id}` | Delete schedule | Yes |
| `POST` | `/schedules/{id}/enable` | Enable schedule | Yes |
| `POST` | `/schedules/{id}/disable` | Disable schedule | Yes |
| `POST` | `/schedules/{id}/trigger` | Manually trigger | Yes |
| `GET` | `/schedules/{id}/history` | Get run history | Yes |

### Integrations (`/api/v1/integrations`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/integrations` | List integrations | Yes |
| `GET` | `/integrations/available` | List available integrations | Yes |
| `GET` | `/integrations/{provider}/connect` | Start OAuth flow | Yes |
| `GET` | `/integrations/{provider}/callback` | OAuth callback | Yes |
| `DELETE` | `/integrations/{id}` | Disconnect integration | Yes |
| `GET` | `/integrations/{id}/status` | Check connection status | Yes |
| `POST` | `/integrations/{id}/refresh` | Refresh credentials | Yes |

### Webhooks (`/api/v1/webhooks`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/webhooks` | List webhook endpoints | Yes |
| `POST` | `/webhooks` | Create webhook endpoint | Yes |
| `GET` | `/webhooks/{id}` | Get webhook | Yes |
| `PUT` | `/webhooks/{id}` | Update webhook | Yes |
| `DELETE` | `/webhooks/{id}` | Delete webhook | Yes |
| `GET` | `/webhooks/{id}/logs` | Get webhook logs | Yes |
| `POST` | `/webhooks/{id}/test` | Test webhook | Yes |
| `POST` | `/webhooks/receive/{provider}/{org_id}` | Receive webhook | No (verified by signature) |

### Documents/Knowledge (`/api/v1/documents`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/documents` | List documents | Yes |
| `POST` | `/documents` | Upload document | Yes |
| `GET` | `/documents/{id}` | Get document | Yes |
| `PUT` | `/documents/{id}` | Update document | Yes |
| `DELETE` | `/documents/{id}` | Delete document | Yes |
| `POST` | `/documents/{id}/reindex` | Reindex document | Yes |
| `POST` | `/documents/query` | RAG query | Yes |
| `GET` | `/documents/search` | Search documents | Yes |

### Notifications (`/api/v1/notifications`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/notifications` | List notifications | Yes |
| `GET` | `/notifications/unread-count` | Get unread count | Yes |
| `PUT` | `/notifications/{id}/read` | Mark as read | Yes |
| `PUT` | `/notifications/read-all` | Mark all as read | Yes |
| `DELETE` | `/notifications/{id}` | Delete notification | Yes |

### Analytics (`/api/v1/analytics`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/analytics/dashboard` | Dashboard metrics | Yes |
| `GET` | `/analytics/agents` | Agent performance | Yes |
| `GET` | `/analytics/tasks` | Task statistics | Yes |
| `GET` | `/analytics/usage` | Usage/cost metrics | Yes |
| `POST` | `/analytics/reports` | Generate report | Yes |
| `GET` | `/analytics/reports/{id}` | Get report | Yes |

### Health (`/api/v1/health`)

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `GET` | `/health` | Basic health check | No |
| `GET` | `/health/ready` | Readiness check | No |
| `GET` | `/health/live` | Liveness check | No |

### WebSocket (`/ws`)

| Endpoint | Description | Auth |
|----------|-------------|------|
| `/ws/{org_id}` | Real-time updates | Yes (token in query) |

---

# 7. Service Layer Architecture

## Service Classes

### Base Service Pattern

```python
# src/services/base.py
from typing import Generic, TypeVar, Type, Optional, List
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from src.repositories.base import BaseRepository

ModelType = TypeVar("ModelType")
CreateSchemaType = TypeVar("CreateSchemaType")
UpdateSchemaType = TypeVar("UpdateSchemaType")


class BaseService(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    """Base service with common CRUD operations."""
    
    def __init__(
        self,
        repository: BaseRepository[ModelType],
        db: AsyncSession,
    ):
        self.repository = repository
        self.db = db
    
    async def get(self, id: UUID) -> Optional[ModelType]:
        return await self.repository.get(id)
    
    async def get_multi(
        self,
        *,
        skip: int = 0,
        limit: int = 100,
        filters: dict = None,
    ) -> List[ModelType]:
        return await self.repository.get_multi(
            skip=skip,
            limit=limit,
            filters=filters,
        )
    
    async def create(self, obj_in: CreateSchemaType) -> ModelType:
        return await self.repository.create(obj_in)
    
    async def update(
        self,
        *,
        db_obj: ModelType,
        obj_in: UpdateSchemaType,
    ) -> ModelType:
        return await self.repository.update(db_obj=db_obj, obj_in=obj_in)
    
    async def delete(self, id: UUID) -> bool:
        return await self.repository.delete(id)
```

### Agent Service Example

```python
# src/services/agent.py
from typing import Optional, List
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.agent import Agent, AgentStatus
from src.schemas.agent import AgentCreate, AgentUpdate
from src.repositories.agent import AgentRepository
from src.services.base import BaseService
from src.agents.orchestrator import AgentOrchestrator
from src.core.exceptions import AgentNotFoundError, AgentAlreadyRunningError


class AgentService(BaseService[Agent, AgentCreate, AgentUpdate]):
    """Service for agent operations."""
    
    def __init__(
        self,
        db: AsyncSession,
        orchestrator: AgentOrchestrator,
    ):
        self.repository = AgentRepository(db)
        self.db = db
        self.orchestrator = orchestrator
    
    async def get_by_org(
        self,
        org_id: UUID,
        *,
        skip: int = 0,
        limit: int = 100,
        category: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Agent]:
        """Get agents for an organization."""
        filters = {"org_id": org_id}
        if category:
            filters["category"] = category
        if status:
            filters["status"] = status
        return await self.repository.get_multi(
            skip=skip,
            limit=limit,
            filters=filters,
        )
    
    async def create(
        self,
        *,
        org_id: UUID,
        created_by_id: UUID,
        obj_in: AgentCreate,
    ) -> Agent:
        """Create a new agent."""
        agent_data = obj_in.model_dump()
        agent_data["org_id"] = org_id
        agent_data["created_by_id"] = created_by_id
        agent_data["slug"] = self._generate_slug(obj_in.name)
        
        agent = await self.repository.create(agent_data)
        
        # Create initial version
        await self._create_version(agent)
        
        return agent
    
    async def start(self, agent_id: UUID) -> Agent:
        """Start an agent."""
        agent = await self.get(agent_id)
        if not agent:
            raise AgentNotFoundError(agent_id)
        
        if agent.status == AgentStatus.RUNNING:
            raise AgentAlreadyRunningError(agent_id)
        
        # Register with orchestrator
        await self.orchestrator.register_agent(agent)
        
        # Update status
        agent = await self.repository.update(
            db_obj=agent,
            obj_in={"status": AgentStatus.RUNNING},
        )
        
        return agent
    
    async def stop(self, agent_id: UUID) -> Agent:
        """Stop an agent."""
        agent = await self.get(agent_id)
        if not agent:
            raise AgentNotFoundError(agent_id)
        
        # Unregister from orchestrator
        await self.orchestrator.unregister_agent(agent_id)
        
        # Update status
        agent = await self.repository.update(
            db_obj=agent,
            obj_in={"status": AgentStatus.IDLE},
        )
        
        return agent
    
    async def clone(
        self,
        agent_id: UUID,
        *,
        new_name: str,
        created_by_id: UUID,
    ) -> Agent:
        """Clone an existing agent."""
        original = await self.get(agent_id)
        if not original:
            raise AgentNotFoundError(agent_id)
        
        clone_data = AgentCreate(
            name=new_name,
            description=f"Clone of {original.name}",
            category=original.category,
            type=original.type,
            instructions=original.instructions,
            model=original.model,
            temperature=original.temperature,
            tools=original.tools,
            permissions=original.permissions,
        )
        
        return await self.create(
            org_id=original.org_id,
            created_by_id=created_by_id,
            obj_in=clone_data,
        )
    
    async def _create_version(self, agent: Agent) -> None:
        """Create a new version snapshot."""
        # Implementation...
        pass
    
    def _generate_slug(self, name: str) -> str:
        """Generate URL-safe slug from name."""
        from slugify import slugify
        return slugify(name)
```

---

# 8. File-by-File Breakdown

## Entry Points

### main.py

```python
# src/main.py
"""Application entry point."""
import uvicorn
from src.config.settings import get_settings

settings = get_settings()


def main() -> None:
    """Run the application."""
    uvicorn.run(
        "src.app:create_app",
        factory=True,
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        workers=1 if settings.reload else settings.workers,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
```

### app.py

```python
# src/app.py
"""FastAPI application factory."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from src.config.settings import get_settings
from src.api.router import api_router
from src.core.middleware import (
    RequestIDMiddleware,
    LoggingMiddleware,
    RateLimitMiddleware,
)
from src.db.session import init_db, close_db
from src.core.exceptions import setup_exception_handlers


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    await init_db()
    yield
    # Shutdown
    await close_db()


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    settings = get_settings()
    
    app = FastAPI(
        title=settings.app_name,
        description="Multi-Agentic Company Platform API",
        version="1.0.0",
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        lifespan=lifespan,
    )
    
    # Middleware (order matters - first added = last executed)
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.cors_origins],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(RequestIDMiddleware)
    
    # Exception handlers
    setup_exception_handlers(app)
    
    # Routes
    app.include_router(api_router, prefix="/api")
    
    return app
```

---

# 9. Request Flow - End to End

## Example: Create Task Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    REQUEST: POST /api/v1/tasks                               │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 1. MIDDLEWARE CHAIN                                                         │
│                                                                             │
│    RequestIDMiddleware → Adds X-Request-ID header                          │
│    LoggingMiddleware   → Logs request start                                 │
│    RateLimitMiddleware → Checks rate limits                                 │
│    CORSMiddleware      → Handles CORS                                       │
│    GZipMiddleware      → Compression                                        │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 2. ROUTE HANDLER (src/api/v1/tasks.py)                                      │
│                                                                             │
│    @router.post("/")                                                        │
│    async def create_task(                                                   │
│        task_in: TaskCreate,                    # Pydantic validation       │
│        current_user: User = Depends(get_current_user),  # Auth            │
│        org_id: UUID = Depends(get_current_org),         # Org context     │
│        db: AsyncSession = Depends(get_db),              # DB session      │
│        task_service: TaskService = Depends(get_task_service),             │
│    ):                                                                       │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 3. DEPENDENCIES (src/api/deps.py)                                           │
│                                                                             │
│    get_current_user:                                                        │
│    - Extract JWT from Authorization header                                  │
│    - Decode and validate token                                              │
│    - Fetch user from database                                               │
│    - Return User object                                                     │
│                                                                             │
│    get_current_org:                                                         │
│    - Get org_id from header or query param                                  │
│    - Verify user is member of org                                           │
│    - Return org_id                                                          │
│                                                                             │
│    get_db:                                                                   │
│    - Get async database session                                             │
│    - Yield session                                                          │
│    - Close after request                                                    │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 4. SERVICE LAYER (src/services/task.py)                                     │
│                                                                             │
│    task_service.create(org_id, task_in, created_by):                       │
│    - Validate agent exists and is active                                    │
│    - Validate permissions                                                   │
│    - Create task record in database                                         │
│    - Enqueue task for agent orchestrator                                    │
│    - Publish task.created event                                             │
│    - Return created task                                                    │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 5. REPOSITORY LAYER (src/repositories/task.py)                              │
│                                                                             │
│    task_repository.create(task_data):                                       │
│    - Create SQLAlchemy model instance                                       │
│    - Add to session                                                         │
│    - Commit transaction                                                     │
│    - Refresh to get generated fields                                        │
│    - Return model                                                           │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 6. AGENT ORCHESTRATOR (src/agents/orchestrator.py)                          │
│                                                                             │
│    orchestrator.enqueue_task(task):                                         │
│    - Add task to Redis queue                                                │
│    - Set priority                                                           │
│    - Notify agent if idle                                                   │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 7. EVENT PUBLISHING (via Redis Pub/Sub)                                     │
│                                                                             │
│    event_bus.publish("task.created", {                                      │
│        "task_id": task.id,                                                  │
│        "org_id": org_id,                                                    │
│        "agent_id": task.agent_id,                                           │
│    })                                                                       │
│                                                                             │
│    Subscribers:                                                             │
│    - Realtime Service → WebSocket to frontend                               │
│    - Analytics Service → Track metrics                                      │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 8. RESPONSE                                                                 │
│                                                                             │
│    return TaskResponse(                                                     │
│        id=task.id,                                                          │
│        title=task.title,                                                    │
│        status=task.status,                                                  │
│        ...                                                                  │
│    )                                                                        │
│                                                                             │
│    HTTP 201 Created                                                         │
│    Content-Type: application/json                                           │
│    X-Request-ID: abc123                                                     │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 9. BACKGROUND: AGENT PICKS UP TASK                                          │
│                                                                             │
│    Agent Runtime Worker:                                                    │
│    - Dequeue task from Redis                                                │
│    - Load agent graph                                                       │
│    - Execute with LangGraph                                                 │
│    - Update task status                                                     │
│    - Store result                                                           │
│    - Publish task.completed                                                 │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

# 10. Error Handling

## Custom Exceptions (src/core/exceptions.py)

```python
from typing import Any, Optional
from fastapi import HTTPException, status


class AppException(Exception):
    """Base application exception."""
    
    def __init__(
        self,
        message: str,
        code: str = "APP_ERROR",
        details: Optional[dict] = None,
    ):
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(message)


class NotFoundError(AppException):
    """Resource not found."""
    
    def __init__(self, resource: str, id: Any):
        super().__init__(
            message=f"{resource} with id {id} not found",
            code="NOT_FOUND",
            details={"resource": resource, "id": str(id)},
        )


class AgentNotFoundError(NotFoundError):
    def __init__(self, id: Any):
        super().__init__("Agent", id)


class ValidationError(AppException):
    """Validation failed."""
    
    def __init__(self, message: str, errors: list[dict]):
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            details={"errors": errors},
        )


class AuthenticationError(AppException):
    """Authentication failed."""
    
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message=message, code="AUTHENTICATION_ERROR")


class AuthorizationError(AppException):
    """Authorization failed."""
    
    def __init__(self, message: str = "Permission denied"):
        super().__init__(message=message, code="AUTHORIZATION_ERROR")


class RateLimitError(AppException):
    """Rate limit exceeded."""
    
    def __init__(self, retry_after: int = 60):
        super().__init__(
            message="Rate limit exceeded",
            code="RATE_LIMIT_ERROR",
            details={"retry_after": retry_after},
        )


# Exception handlers
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


def setup_exception_handlers(app: FastAPI) -> None:
    """Configure exception handlers."""
    
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        status_code = {
            "NOT_FOUND": 404,
            "VALIDATION_ERROR": 422,
            "AUTHENTICATION_ERROR": 401,
            "AUTHORIZATION_ERROR": 403,
            "RATE_LIMIT_ERROR": 429,
        }.get(exc.code, 500)
        
        return JSONResponse(
            status_code=status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
        )
    
    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        # Log to Sentry
        import sentry_sdk
        sentry_sdk.capture_exception(exc)
        
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An unexpected error occurred",
                }
            },
        )
```

---

# 11. Authentication & Authorization

## JWT Authentication (src/core/security.py)

```python
from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID

from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel

from src.config.settings import get_settings

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class TokenPayload(BaseModel):
    sub: UUID  # User ID
    exp: datetime
    type: str  # "access" or "refresh"
    org_id: Optional[UUID] = None


def create_access_token(
    user_id: UUID,
    org_id: Optional[UUID] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create JWT access token."""
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.access_token_expire_minutes
        )
    
    payload = {
        "sub": str(user_id),
        "exp": expire,
        "type": "access",
    }
    if org_id:
        payload["org_id"] = str(org_id)
    
    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def create_refresh_token(user_id: UUID) -> str:
    """Create JWT refresh token."""
    expire = datetime.utcnow() + timedelta(days=settings.refresh_token_expire_days)
    
    payload = {
        "sub": str(user_id),
        "exp": expire,
        "type": "refresh",
    }
    
    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_token(token: str) -> Optional[TokenPayload]:
    """Decode and validate JWT token."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        return TokenPayload(
            sub=UUID(payload["sub"]),
            exp=datetime.fromtimestamp(payload["exp"]),
            type=payload["type"],
            org_id=UUID(payload["org_id"]) if payload.get("org_id") else None,
        )
    except JWTError:
        return None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash."""
    return pwd_context.verify(plain_password, hashed_password)


def hash_password(password: str) -> str:
    """Hash password."""
    return pwd_context.hash(password)
```

## Auth Dependencies (src/api/deps.py)

```python
from typing import Optional
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.security import decode_token
from src.core.exceptions import AuthenticationError, AuthorizationError
from src.db.session import get_db_session
from src.models.user import User
from src.repositories.user import UserRepository
from src.repositories.membership import MembershipRepository

security = HTTPBearer()


async def get_db() -> AsyncSession:
    """Get database session."""
    async with get_db_session() as session:
        yield session


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Get current authenticated user."""
    token = credentials.credentials
    payload = decode_token(token)
    
    if not payload or payload.type != "access":
        raise AuthenticationError("Invalid or expired token")
    
    user_repo = UserRepository(db)
    user = await user_repo.get(payload.sub)
    
    if not user or not user.is_active:
        raise AuthenticationError("User not found or inactive")
    
    return user


async def get_current_org(
    x_org_id: Optional[str] = Header(None, alias="X-Org-ID"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UUID:
    """Get and validate current organization context."""
    if not x_org_id:
        # Use default org if only one membership
        if len(current_user.memberships) == 1:
            return current_user.memberships[0].org_id
        raise HTTPException(
            status_code=400,
            detail="X-Org-ID header required when user has multiple organizations",
        )
    
    org_id = UUID(x_org_id)
    membership_repo = MembershipRepository(db)
    membership = await membership_repo.get_by_user_and_org(current_user.id, org_id)
    
    if not membership:
        raise AuthorizationError("Not a member of this organization")
    
    return org_id


def require_role(*roles: str):
    """Dependency factory for role-based access."""
    async def check_role(
        current_user: User = Depends(get_current_user),
        org_id: UUID = Depends(get_current_org),
        db: AsyncSession = Depends(get_db),
    ) -> User:
        membership_repo = MembershipRepository(db)
        membership = await membership_repo.get_by_user_and_org(current_user.id, org_id)
        
        if membership.role not in roles:
            raise AuthorizationError(
                f"Required role: {', '.join(roles)}. Your role: {membership.role}"
            )
        
        return current_user
    
    return check_role


# Usage in routes:
# @router.delete("/{id}")
# async def delete_org(
#     id: UUID,
#     current_user: User = Depends(require_role("owner", "admin")),
# ):
```

---

# 12. Background Jobs & Queues

## ARQ Worker Configuration (src/workers/main.py)

```python
from arq import cron, Retry
from arq.connections import RedisSettings

from src.config.settings import get_settings
from src.workers.tasks import (
    execute_agent_task,
    process_webhook,
    send_notification,
    index_document,
    generate_report,
    run_scheduled_task,
)

settings = get_settings()


async def startup(ctx: dict) -> None:
    """Worker startup."""
    # Initialize connections
    from src.db.session import init_db
    await init_db()


async def shutdown(ctx: dict) -> None:
    """Worker shutdown."""
    from src.db.session import close_db
    await close_db()


class WorkerSettings:
    """ARQ worker settings."""
    
    redis_settings = RedisSettings.from_dsn(str(settings.redis_url))
    
    functions = [
        execute_agent_task,
        process_webhook,
        send_notification,
        index_document,
        generate_report,
    ]
    
    cron_jobs = [
        # Run scheduler every minute
        cron(run_scheduled_task, minute={0, 15, 30, 45}),
    ]
    
    on_startup = startup
    on_shutdown = shutdown
    
    max_jobs = 10
    job_timeout = 3600  # 1 hour max
    retry_jobs = True
    max_tries = 3
```

## Task Definitions (src/workers/tasks.py)

```python
from uuid import UUID
from arq import Retry

from src.agents.orchestrator import AgentOrchestrator
from src.services.notification import NotificationService
from src.services.knowledge import KnowledgeService


async def execute_agent_task(ctx: dict, task_id: UUID) -> dict:
    """Execute an agent task."""
    orchestrator = AgentOrchestrator()
    
    try:
        result = await orchestrator.execute_task(task_id)
        return {"status": "completed", "result": result}
    except Exception as e:
        # Will be retried by ARQ
        raise Retry(defer=60)  # Retry in 60 seconds


async def process_webhook(
    ctx: dict,
    webhook_id: UUID,
    payload: dict,
) -> dict:
    """Process incoming webhook."""
    from src.services.webhook import WebhookService
    
    service = WebhookService()
    await service.process(webhook_id, payload)
    return {"status": "processed"}


async def send_notification(
    ctx: dict,
    user_id: UUID,
    notification_type: str,
    data: dict,
) -> dict:
    """Send notification to user."""
    service = NotificationService()
    await service.send(user_id, notification_type, data)
    return {"status": "sent"}


async def index_document(ctx: dict, document_id: UUID) -> dict:
    """Index document in vector database."""
    service = KnowledgeService()
    await service.index_document(document_id)
    return {"status": "indexed"}


async def generate_report(
    ctx: dict,
    org_id: UUID,
    report_type: str,
    params: dict,
) -> dict:
    """Generate analytics report."""
    from src.services.analytics import AnalyticsService
    
    service = AnalyticsService()
    report = await service.generate_report(org_id, report_type, params)
    return {"status": "generated", "report_id": str(report.id)}


async def run_scheduled_task(ctx: dict) -> None:
    """Check and run due scheduled tasks."""
    from src.services.schedule import ScheduleService
    
    service = ScheduleService()
    await service.run_due_schedules()
```

---

# 13. Caching Strategy

## Redis Cache Implementation (src/core/cache.py)

```python
import json
from typing import Any, Optional, TypeVar, Callable
from functools import wraps
import hashlib

from redis.asyncio import Redis

from src.config.settings import get_settings

settings = get_settings()
T = TypeVar("T")


class CacheService:
    """Redis caching service."""
    
    def __init__(self, redis: Redis):
        self.redis = redis
        self.default_ttl = 300  # 5 minutes
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        data = await self.redis.get(key)
        if data:
            return json.loads(data)
        return None
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> None:
        """Set value in cache."""
        await self.redis.set(
            key,
            json.dumps(value, default=str),
            ex=ttl or self.default_ttl,
        )
    
    async def delete(self, key: str) -> None:
        """Delete from cache."""
        await self.redis.delete(key)
    
    async def delete_pattern(self, pattern: str) -> None:
        """Delete all keys matching pattern."""
        keys = []
        async for key in self.redis.scan_iter(match=pattern):
            keys.append(key)
        if keys:
            await self.redis.delete(*keys)
    
    async def invalidate_org(self, org_id: str) -> None:
        """Invalidate all cache for an organization."""
        await self.delete_pattern(f"org:{org_id}:*")


def cache_key(*args, **kwargs) -> str:
    """Generate cache key from arguments."""
    key_data = json.dumps({"args": args, "kwargs": kwargs}, sort_keys=True, default=str)
    return hashlib.md5(key_data.encode()).hexdigest()


def cached(
    prefix: str,
    ttl: int = 300,
    key_builder: Optional[Callable[..., str]] = None,
):
    """Decorator for caching function results."""
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            # Build cache key
            if key_builder:
                key = f"{prefix}:{key_builder(*args, **kwargs)}"
            else:
                key = f"{prefix}:{cache_key(*args, **kwargs)}"
            
            # Try to get from cache
            cache = get_cache_service()
            cached_value = await cache.get(key)
            if cached_value is not None:
                return cached_value
            
            # Execute function
            result = await func(*args, **kwargs)
            
            # Store in cache
            await cache.set(key, result, ttl)
            
            return result
        return wrapper
    return decorator


# Usage example:
# @cached(prefix="agent", ttl=60)
# async def get_agent(agent_id: UUID) -> Agent:
#     ...
```

---

# 14. Logging & Monitoring

## Structured Logging (src/core/logging.py)

```python
import structlog
from structlog.typing import Processor
from typing import Any

from src.config.settings import get_settings

settings = get_settings()


def setup_logging() -> None:
    """Configure structured logging."""
    
    processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
    ]
    
    if settings.is_production:
        # JSON output for production
        processors.append(structlog.processors.JSONRenderer())
    else:
        # Pretty output for development
        processors.append(structlog.dev.ConsoleRenderer())
    
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(structlog, settings.log_level.upper())
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = __name__) -> structlog.BoundLogger:
    """Get a logger instance."""
    return structlog.get_logger(name)


# Usage:
# logger = get_logger(__name__)
# logger.info("Task created", task_id=task.id, agent_id=agent.id)
```

## Prometheus Metrics (src/core/metrics.py)

```python
from prometheus_client import Counter, Histogram, Gauge, Info

# Application info
app_info = Info("app", "Application information")
app_info.info({
    "version": "1.0.0",
    "environment": "production",
})

# Request metrics
http_requests_total = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

http_request_duration_seconds = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration",
    ["method", "endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

# Agent metrics
agent_tasks_total = Counter(
    "agent_tasks_total",
    "Total agent tasks",
    ["agent_type", "status"],
)

agent_task_duration_seconds = Histogram(
    "agent_task_duration_seconds",
    "Agent task duration",
    ["agent_type"],
)

active_agents = Gauge(
    "active_agents",
    "Number of active agents",
    ["org_id"],
)

# Queue metrics
task_queue_size = Gauge(
    "task_queue_size",
    "Number of tasks in queue",
    ["agent_id"],
)

# LLM metrics
llm_requests_total = Counter(
    "llm_requests_total",
    "Total LLM API requests",
    ["provider", "model"],
)

llm_tokens_total = Counter(
    "llm_tokens_total",
    "Total LLM tokens used",
    ["provider", "model", "type"],  # type: input/output
)
```

---

# 15. Testing Strategy

## Test Structure

```
tests/
├── conftest.py                  # Global fixtures
├── factories.py                 # Test data factories
│
├── unit/
│   ├── test_services/
│   │   ├── test_agent_service.py
│   │   ├── test_task_service.py
│   │   └── ...
│   ├── test_repositories/
│   └── test_utils/
│
├── integration/
│   ├── test_api/
│   │   ├── test_auth.py
│   │   ├── test_agents.py
│   │   └── ...
│   └── test_agents/
│       └── test_developer_agent.py
│
└── e2e/
    └── test_workflows/
        └── test_task_workflow.py
```

## Test Fixtures (tests/conftest.py)

```python
import pytest
from typing import AsyncGenerator
from uuid import uuid4

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from src.app import create_app
from src.db.base import Base
from src.models.user import User
from src.core.security import hash_password, create_access_token

# Test database
TEST_DATABASE_URL = "postgresql+asyncpg://postgres:password@localhost:5432/macp_test"


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    import asyncio
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_engine():
    """Create test database engine."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()


@pytest.fixture
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create database session for test."""
    async_session = sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    
    async with async_session() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def client(db_session) -> AsyncGenerator[AsyncClient, None]:
    """Create test client."""
    app = create_app()
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


@pytest.fixture
async def test_user(db_session: AsyncSession) -> User:
    """Create test user."""
    user = User(
        id=uuid4(),
        email="test@example.com",
        hashed_password=hash_password("testpassword"),
        full_name="Test User",
        is_active=True,
    )
    db_session.add(user)
    await db_session.commit()
    return user


@pytest.fixture
def auth_headers(test_user: User) -> dict:
    """Create auth headers for test user."""
    token = create_access_token(test_user.id)
    return {"Authorization": f"Bearer {token}"}
```

## Example Test (tests/integration/test_api/test_agents.py)

```python
import pytest
from httpx import AsyncClient
from uuid import uuid4


@pytest.mark.asyncio
async def test_create_agent(
    client: AsyncClient,
    auth_headers: dict,
    test_org,
):
    """Test creating a new agent."""
    response = await client.post(
        "/api/v1/agents",
        headers={**auth_headers, "X-Org-ID": str(test_org.id)},
        json={
            "name": "Test Developer Agent",
            "category": "sdlc",
            "type": "developer",
            "instructions": "You are a helpful developer assistant.",
            "model": "gpt-4o",
            "temperature": 0.7,
            "tools": ["github_create_pr", "github_comment"],
        },
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Developer Agent"
    assert data["status"] == "idle"


@pytest.mark.asyncio
async def test_start_agent(
    client: AsyncClient,
    auth_headers: dict,
    test_agent,
):
    """Test starting an agent."""
    response = await client.post(
        f"/api/v1/agents/{test_agent.id}/start",
        headers=auth_headers,
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "running"


@pytest.mark.asyncio
async def test_create_agent_unauthorized(client: AsyncClient):
    """Test creating agent without auth."""
    response = await client.post(
        "/api/v1/agents",
        json={"name": "Test"},
    )
    
    assert response.status_code == 401
```

---

# 16. Production Best Practices

## Checklist

### Security
- [x] All passwords hashed with bcrypt
- [x] JWT tokens with short expiry
- [x] Refresh token rotation
- [x] Rate limiting on all endpoints
- [x] Input validation with Pydantic
- [x] SQL injection prevention (SQLAlchemy ORM)
- [x] XSS prevention (proper encoding)
- [x] CORS configured properly
- [x] Secrets in environment variables
- [x] OAuth tokens encrypted at rest

### Performance
- [x] Database connection pooling
- [x] Redis caching layer
- [x] Async everywhere
- [x] Pagination on list endpoints
- [x] Database indexes on query fields
- [x] GZip compression
- [x] Query optimization (eager loading)

### Reliability
- [x] Health check endpoints
- [x] Graceful shutdown
- [x] Retry logic with backoff
- [x] Dead letter queue for failed jobs
- [x] Database migrations with Alembic
- [x] Transaction management

### Observability
- [x] Structured logging (JSON)
- [x] Request ID tracking
- [x] Prometheus metrics
- [x] Sentry error tracking
- [x] Audit logging

### Code Quality
- [x] Type hints everywhere
- [x] Pydantic for validation
- [x] Repository pattern
- [x] Service layer
- [x] Dependency injection
- [x] Comprehensive tests
- [x] Linting (ruff)
- [x] Formatting (black)

---

# Summary

This document covers the complete backend architecture for the Multi-Agentic Company Platform:

| Section | Content |
|---------|---------|
| **Libraries** | 40+ production-grade Python packages |
| **Structure** | Clean architecture with clear separation |
| **Database** | 15+ tables with full schema |
| **APIs** | 80+ REST endpoints |
| **Services** | Business logic layer |
| **Auth** | JWT + OAuth + RBAC |
| **Background Jobs** | ARQ workers |
| **Caching** | Redis with patterns |
| **Monitoring** | Logging + Metrics |
| **Testing** | Unit + Integration + E2E |

---

*Ready to start implementing? Let's build this!*
