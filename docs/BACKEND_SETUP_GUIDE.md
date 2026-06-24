# Multi-Agentic Company Platform
## Backend Setup Guide - Step by Step

> **Purpose**: Complete guide to set up the backend project from scratch with all commands.

---

# Prerequisites

Before starting, ensure you have the following installed:

| Tool | Version | Installation |
|------|---------|--------------|
| **Python** | 3.12+ | https://www.python.org/downloads/ |
| **uv** | Latest | `pip install uv` or `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| **Docker** | Latest | https://docs.docker.com/get-docker/ |
| **Docker Compose** | v2+ | Comes with Docker Desktop |
| **Git** | Latest | https://git-scm.com/downloads |
| **PostgreSQL** (optional) | 16+ | Only if not using Docker |
| **Redis** (optional) | 7+ | Only if not using Docker |

---

# Quick Start (TL;DR)

```bash
# 1. Navigate to project root
cd "c:\Users\PrajwalRaj\Desktop\My Learning 5\Multi-Agentic Company Platform"

# 2. Create backend directory
mkdir backend
cd backend

# 3. Initialize project with uv
uv init --name macp-backend

# 4. Install dependencies
uv add fastapi uvicorn[standard] pydantic pydantic-settings sqlalchemy asyncpg alembic redis arq langchain langgraph openai httpx structlog

# 5. Start services with Docker
docker compose up -d postgres redis

# 6. Run migrations
uv run alembic upgrade head

# 7. Start the server
uv run uvicorn src.main:app --reload
```

---

# Step 1: Create Backend Directory Structure

Run these commands in your terminal (PowerShell on Windows):

```powershell
# Navigate to project root
cd "c:\Users\PrajwalRaj\Desktop\My Learning 5\Multi-Agentic Company Platform"

# Create backend folder
mkdir backend
cd backend

# Create main directories
mkdir src
mkdir tests
mkdir alembic
mkdir alembic\versions
mkdir scripts

# Create src subdirectories
mkdir src\config
mkdir src\core
mkdir src\models
mkdir src\schemas
mkdir src\repositories
mkdir src\services
mkdir src\api
mkdir src\api\v1
mkdir src\agents
mkdir src\agents\graphs
mkdir src\agents\tools
mkdir src\agents\prompts
mkdir src\agents\memory
mkdir src\integrations
mkdir src\integrations\github
mkdir src\integrations\slack
mkdir src\integrations\email
mkdir src\workers
mkdir src\websocket
mkdir src\db

# Create __init__.py files for all packages
New-Item -ItemType File -Path src\__init__.py -Force
New-Item -ItemType File -Path src\config\__init__.py -Force
New-Item -ItemType File -Path src\core\__init__.py -Force
New-Item -ItemType File -Path src\models\__init__.py -Force
New-Item -ItemType File -Path src\schemas\__init__.py -Force
New-Item -ItemType File -Path src\repositories\__init__.py -Force
New-Item -ItemType File -Path src\services\__init__.py -Force
New-Item -ItemType File -Path src\api\__init__.py -Force
New-Item -ItemType File -Path src\api\v1\__init__.py -Force
New-Item -ItemType File -Path src\agents\__init__.py -Force
New-Item -ItemType File -Path src\agents\graphs\__init__.py -Force
New-Item -ItemType File -Path src\agents\tools\__init__.py -Force
New-Item -ItemType File -Path src\agents\prompts\__init__.py -Force
New-Item -ItemType File -Path src\agents\memory\__init__.py -Force
New-Item -ItemType File -Path src\integrations\__init__.py -Force
New-Item -ItemType File -Path src\integrations\github\__init__.py -Force
New-Item -ItemType File -Path src\integrations\slack\__init__.py -Force
New-Item -ItemType File -Path src\integrations\email\__init__.py -Force
New-Item -ItemType File -Path src\workers\__init__.py -Force
New-Item -ItemType File -Path src\websocket\__init__.py -Force
New-Item -ItemType File -Path src\db\__init__.py -Force
New-Item -ItemType File -Path tests\__init__.py -Force
```

**Alternative (Bash/Git Bash/WSL):**

```bash
# Navigate to project root
cd "/c/Users/PrajwalRaj/Desktop/My Learning 5/Multi-Agentic Company Platform"

# Create backend folder
mkdir -p backend
cd backend

# Create all directories at once
mkdir -p src/{config,core,models,schemas,repositories,services,api/v1,agents/{graphs,tools,prompts,memory},integrations/{github,slack,email},workers,websocket,db}
mkdir -p tests
mkdir -p alembic/versions
mkdir -p scripts

# Create all __init__.py files
find src -type d -exec touch {}/__init__.py \;
touch tests/__init__.py
```

---

# Step 2: Initialize Project with uv

```powershell
# Make sure you're in the backend directory
cd "c:\Users\PrajwalRaj\Desktop\My Learning 5\Multi-Agentic Company Platform\backend"

# Initialize uv project
uv init --name macp-backend

# This creates pyproject.toml and other files
```

---

# Step 3: Update pyproject.toml

Replace the generated `pyproject.toml` with the following content:

**File: `backend/pyproject.toml`**

```toml
[project]
name = "macp-backend"
version = "0.1.0"
description = "Multi-Agentic Company Platform Backend"
readme = "README.md"
requires-python = ">=3.12"
dependencies = [
    # ========================================
    # Core Framework
    # ========================================
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.32.0",
    "pydantic>=2.9.0",
    "pydantic-settings>=2.5.0",
    "python-multipart>=0.0.12",
    "python-jose[cryptography]>=3.3.0",
    "passlib[bcrypt]>=1.7.4",
    
    # ========================================
    # Database & ORM
    # ========================================
    "sqlalchemy>=2.0.35",
    "asyncpg>=0.30.0",
    "alembic>=1.14.0",
    "sqlalchemy-utils>=0.41.2",
    "greenlet>=3.1.0",
    
    # ========================================
    # Cache & Queue
    # ========================================
    "redis>=5.2.0",
    "arq>=0.26.1",
    
    # ========================================
    # AI & Agents
    # ========================================
    "langchain>=0.3.7",
    "langchain-openai>=0.2.6",
    "langchain-anthropic>=0.3.0",
    "langchain-community>=0.3.5",
    "langgraph>=0.2.48",
    "langgraph-checkpoint-postgres>=2.0.6",
    "openai>=1.54.0",
    "anthropic>=0.39.0",
    "tiktoken>=0.8.0",
    
    # ========================================
    # Vector Database
    # ========================================
    "qdrant-client>=1.12.0",
    
    # ========================================
    # HTTP & External APIs
    # ========================================
    "httpx>=0.27.2",
    "authlib>=1.3.2",
    
    # ========================================
    # File Storage
    # ========================================
    "boto3>=1.35.0",
    "aioboto3>=13.2.0",
    
    # ========================================
    # Utilities
    # ========================================
    "python-dateutil>=2.9.0",
    "pytz>=2024.2",
    "croniter>=3.0.0",
    "structlog>=24.4.0",
    "sentry-sdk[fastapi]>=2.17.0",
    "prometheus-client>=0.21.0",
    "tenacity>=9.0.0",
    "orjson>=3.10.0",
    "python-slugify>=8.0.4",
    "nanoid>=2.0.0",
    "email-validator>=2.2.0",
    "cryptography>=43.0.0",
    "python-dotenv>=1.0.1",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.3.0",
    "pytest-asyncio>=0.24.0",
    "pytest-cov>=6.0.0",
    "factory-boy>=3.3.1",
    "faker>=30.8.0",
    "ruff>=0.7.0",
    "mypy>=1.13.0",
    "pre-commit>=4.0.0",
    "ipython>=8.29.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

# ========================================
# Tool Configurations
# ========================================

[tool.ruff]
line-length = 100
target-version = "py312"
src = ["src"]

[tool.ruff.lint]
select = [
    "E",      # pycodestyle errors
    "F",      # pyflakes
    "I",      # isort
    "N",      # pep8-naming
    "W",      # pycodestyle warnings
    "B",      # flake8-bugbear
    "C4",     # flake8-comprehensions
    "UP",     # pyupgrade
    "ARG",    # flake8-unused-arguments
    "SIM",    # flake8-simplify
]
ignore = ["E501", "B008", "B904"]

[tool.ruff.lint.isort]
known-first-party = ["src"]

[tool.mypy]
python_version = "3.12"
strict = true
ignore_missing_imports = true
plugins = ["pydantic.mypy"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
addopts = "-v --tb=short"
filterwarnings = [
    "ignore::DeprecationWarning",
]

[tool.coverage.run]
source = ["src"]
omit = ["src/*/migrations/*", "tests/*"]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "def __repr__",
    "raise NotImplementedError",
    "if TYPE_CHECKING:",
]
```

---

# Step 4: Install Dependencies

```powershell
# Install all dependencies
uv sync

# Install dev dependencies too
uv sync --all-extras

# Verify installation
uv run python -c "import fastapi; print(f'FastAPI version: {fastapi.__version__}')"
```

---

# Step 5: Create Environment Files

**File: `backend/.env.example`**

```env
# =============================================================================
# Application
# =============================================================================
APP_NAME=macp-backend
APP_ENV=development
DEBUG=true
SECRET_KEY=your-super-secret-key-change-in-production
LOG_LEVEL=DEBUG

# =============================================================================
# Server
# =============================================================================
HOST=0.0.0.0
PORT=8000
WORKERS=1
RELOAD=true

# =============================================================================
# Database
# =============================================================================
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/macp
DATABASE_POOL_SIZE=10
DATABASE_MAX_OVERFLOW=20

# =============================================================================
# Redis
# =============================================================================
REDIS_URL=redis://localhost:6379/0
REDIS_CACHE_TTL=3600

# =============================================================================
# JWT Authentication
# =============================================================================
JWT_SECRET_KEY=your-jwt-secret-key-change-in-production
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# =============================================================================
# CORS
# =============================================================================
CORS_ORIGINS=http://localhost:3000,http://localhost:8000
CORS_ALLOW_CREDENTIALS=true

# =============================================================================
# AI Providers
# =============================================================================
OPENAI_API_KEY=sk-your-openai-api-key
ANTHROPIC_API_KEY=sk-ant-your-anthropic-api-key
DEFAULT_LLM_MODEL=gpt-4o
DEFAULT_EMBEDDING_MODEL=text-embedding-3-small

# =============================================================================
# Vector Database (Qdrant)
# =============================================================================
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=

# =============================================================================
# Storage (S3/MinIO)
# =============================================================================
S3_ENDPOINT_URL=http://localhost:9000
S3_ACCESS_KEY_ID=minioadmin
S3_SECRET_ACCESS_KEY=minioadmin
S3_BUCKET_NAME=macp-storage
S3_REGION=us-east-1

# =============================================================================
# External Integrations
# =============================================================================
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=
GITHUB_WEBHOOK_SECRET=

SLACK_CLIENT_ID=
SLACK_CLIENT_SECRET=
SLACK_SIGNING_SECRET=

SENDGRID_API_KEY=

# =============================================================================
# Encryption
# =============================================================================
ENCRYPTION_KEY=your-32-byte-encryption-key-here

# =============================================================================
# Monitoring
# =============================================================================
SENTRY_DSN=
PROMETHEUS_ENABLED=true
```

Now copy to create your local `.env`:

```powershell
# Copy example to local .env
Copy-Item .env.example .env

# Edit .env with your actual values (especially API keys)
# You can use notepad, VS Code, or any editor
notepad .env
```

---

# Step 6: Create Docker Compose for Local Development

**File: `backend/docker-compose.yml`**

```yaml
version: '3.8'

services:
  # ==========================================================================
  # PostgreSQL Database
  # ==========================================================================
  postgres:
    image: postgres:16-alpine
    container_name: macp-postgres
    ports:
      - "5432:5432"
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: macp
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./scripts/init-db.sql:/docker-entrypoint-initdb.d/init-db.sql:ro
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - macp-network

  # ==========================================================================
  # Redis Cache & Queue
  # ==========================================================================
  redis:
    image: redis:7-alpine
    container_name: macp-redis
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - macp-network

  # ==========================================================================
  # Qdrant Vector Database
  # ==========================================================================
  qdrant:
    image: qdrant/qdrant:latest
    container_name: macp-qdrant
    ports:
      - "6333:6333"
      - "6334:6334"
    volumes:
      - qdrant_data:/qdrant/storage
    environment:
      QDRANT__SERVICE__GRPC_PORT: 6334
    networks:
      - macp-network

  # ==========================================================================
  # MinIO (S3-compatible storage)
  # ==========================================================================
  minio:
    image: minio/minio:latest
    container_name: macp-minio
    ports:
      - "9000:9000"
      - "9001:9001"
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin
    volumes:
      - minio_data:/data
    command: server /data --console-address ":9001"
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 30s
      timeout: 20s
      retries: 3
    networks:
      - macp-network

  # ==========================================================================
  # MinIO Client (Create buckets on startup)
  # ==========================================================================
  minio-setup:
    image: minio/mc:latest
    container_name: macp-minio-setup
    depends_on:
      minio:
        condition: service_healthy
    entrypoint: >
      /bin/sh -c "
      mc alias set myminio http://minio:9000 minioadmin minioadmin;
      mc mb myminio/macp-storage --ignore-existing;
      mc anonymous set public myminio/macp-storage;
      exit 0;
      "
    networks:
      - macp-network

volumes:
  postgres_data:
  redis_data:
  qdrant_data:
  minio_data:

networks:
  macp-network:
    driver: bridge
```

---

# Step 7: Create Database Initialization Script

**File: `backend/scripts/init-db.sql`**

```sql
-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create additional schemas if needed
-- CREATE SCHEMA IF NOT EXISTS agents;

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE macp TO postgres;
```

---

# Step 8: Start Docker Services

```powershell
# Navigate to backend directory
cd "c:\Users\PrajwalRaj\Desktop\My Learning 5\Multi-Agentic Company Platform\backend"

# Start all services
docker compose up -d

# Check services are running
docker compose ps

# View logs (optional)
docker compose logs -f postgres

# Check PostgreSQL is ready
docker compose exec postgres pg_isready -U postgres

# Check Redis is ready
docker compose exec redis redis-cli ping
```

**Expected output:**

```
NAME                IMAGE                   STATUS
macp-postgres       postgres:16-alpine      Up (healthy)
macp-redis          redis:7-alpine          Up (healthy)
macp-qdrant         qdrant/qdrant:latest    Up
macp-minio          minio/minio:latest      Up (healthy)
```

---

# Step 9: Initialize Alembic (Database Migrations)

```powershell
# Initialize Alembic
uv run alembic init alembic

# This creates alembic/ folder and alembic.ini
```

Now update the Alembic configuration:

**File: `backend/alembic.ini`** (update these lines)

```ini
[alembic]
script_location = alembic
prepend_sys_path = .
version_path_separator = os

# Use environment variable for database URL (handled in env.py)
sqlalchemy.url = 

[post_write_hooks]
hooks = ruff_format
ruff_format.type = exec
ruff_format.executable = uv
ruff_format.options = run ruff format REVISION_SCRIPT_FILENAME

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

---

# Step 10: Create Makefile for Common Commands

**File: `backend/Makefile`**

```makefile
.PHONY: help install dev test lint format migrate run docker-up docker-down clean

# Default target
help:
	@echo "Available commands:"
	@echo "  make install     - Install dependencies"
	@echo "  make dev         - Start development server"
	@echo "  make test        - Run tests"
	@echo "  make lint        - Run linter"
	@echo "  make format      - Format code"
	@echo "  make migrate     - Run database migrations"
	@echo "  make migration   - Create new migration (usage: make migration msg='message')"
	@echo "  make docker-up   - Start Docker services"
	@echo "  make docker-down - Stop Docker services"
	@echo "  make clean       - Clean cache files"

# Install dependencies
install:
	uv sync --all-extras

# Start development server
dev:
	uv run uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# Run with multiple workers (production-like)
run:
	uv run uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 4

# Run tests
test:
	uv run pytest tests/ -v --cov=src --cov-report=term-missing

# Run tests with HTML report
test-html:
	uv run pytest tests/ -v --cov=src --cov-report=html
	@echo "Coverage report generated in htmlcov/index.html"

# Lint code
lint:
	uv run ruff check src/ tests/
	uv run mypy src/

# Format code
format:
	uv run ruff format src/ tests/
	uv run ruff check src/ tests/ --fix

# Run database migrations
migrate:
	uv run alembic upgrade head

# Create new migration
migration:
	uv run alembic revision --autogenerate -m "$(msg)"

# Rollback last migration
migrate-down:
	uv run alembic downgrade -1

# Show migration history
migrate-history:
	uv run alembic history

# Start Docker services
docker-up:
	docker compose up -d

# Stop Docker services
docker-down:
	docker compose down

# Stop and remove volumes
docker-clean:
	docker compose down -v

# View Docker logs
docker-logs:
	docker compose logs -f

# Start ARQ worker
worker:
	uv run arq src.workers.main.WorkerSettings

# Clean cache files
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true

# Generate OpenAPI schema
openapi:
	uv run python -c "import json; from src.app import create_app; app = create_app(); print(json.dumps(app.openapi(), indent=2))" > openapi.json

# Shell with app context
shell:
	uv run ipython -i -c "from src.config.settings import get_settings; settings = get_settings(); print('Settings loaded')"
```

**For Windows (PowerShell alternative commands):**

```powershell
# Create a scripts file for Windows users
# File: backend/scripts/commands.ps1

# Install dependencies
function Install-Deps { uv sync --all-extras }

# Start dev server
function Start-Dev { uv run uvicorn src.main:app --reload --host 0.0.0.0 --port 8000 }

# Run tests
function Run-Tests { uv run pytest tests/ -v --cov=src }

# Lint
function Run-Lint { uv run ruff check src/ tests/ }

# Format
function Run-Format { uv run ruff format src/ tests/ }

# Migrate
function Run-Migrate { uv run alembic upgrade head }

# Create migration
function New-Migration($msg) { uv run alembic revision --autogenerate -m $msg }

# Docker up
function Docker-Up { docker compose up -d }

# Docker down
function Docker-Down { docker compose down }

Write-Host "Commands loaded. Use: Install-Deps, Start-Dev, Run-Tests, Run-Lint, Run-Format, Run-Migrate, New-Migration, Docker-Up, Docker-Down"
```

---

# Step 11: Create .gitignore

**File: `backend/.gitignore`**

```gitignore
# =============================================================================
# Python
# =============================================================================
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# =============================================================================
# Virtual Environments
# =============================================================================
.venv/
venv/
ENV/
env/

# =============================================================================
# uv
# =============================================================================
.uv/

# =============================================================================
# IDE
# =============================================================================
.idea/
.vscode/
*.swp
*.swo
*~
.project
.pydevproject
.settings/

# =============================================================================
# Testing
# =============================================================================
.coverage
htmlcov/
.pytest_cache/
.tox/
.nox/
coverage.xml
*.cover
.hypothesis/

# =============================================================================
# Type Checking
# =============================================================================
.mypy_cache/
.dmypy.json
dmypy.json

# =============================================================================
# Linting
# =============================================================================
.ruff_cache/

# =============================================================================
# Environment
# =============================================================================
.env
.env.local
.env.*.local
*.env

# =============================================================================
# Logs
# =============================================================================
*.log
logs/

# =============================================================================
# Database
# =============================================================================
*.db
*.sqlite3

# =============================================================================
# Docker
# =============================================================================
docker-compose.override.yml

# =============================================================================
# OS
# =============================================================================
.DS_Store
Thumbs.db
desktop.ini

# =============================================================================
# Secrets
# =============================================================================
secrets/
*.pem
*.key
```

---

# Step 12: Create README

**File: `backend/README.md`**

```markdown
# MACP Backend

Multi-Agentic Company Platform - Backend API

## Quick Start

### Prerequisites

- Python 3.12+
- uv (Python package manager)
- Docker & Docker Compose

### Setup

1. **Install dependencies:**
   ```bash
   uv sync --all-extras
   ```

2. **Start Docker services:**
   ```bash
   docker compose up -d
   ```

3. **Copy environment file:**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

4. **Run migrations:**
   ```bash
   uv run alembic upgrade head
   ```

5. **Start development server:**
   ```bash
   uv run uvicorn src.main:app --reload
   ```

6. **Open API docs:**
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

## Project Structure

```
backend/
├── src/
│   ├── api/          # API routes
│   ├── agents/       # AI agent system
│   ├── config/       # Configuration
│   ├── core/         # Core utilities
│   ├── db/           # Database utilities
│   ├── integrations/ # External integrations
│   ├── models/       # SQLAlchemy models
│   ├── repositories/ # Data access layer
│   ├── schemas/      # Pydantic schemas
│   ├── services/     # Business logic
│   ├── websocket/    # WebSocket handlers
│   └── workers/      # Background workers
├── tests/            # Test files
├── alembic/          # Database migrations
└── scripts/          # Utility scripts
```

## Commands

| Command | Description |
|---------|-------------|
| `make dev` | Start development server |
| `make test` | Run tests |
| `make lint` | Run linter |
| `make format` | Format code |
| `make migrate` | Run migrations |
| `make docker-up` | Start Docker services |
| `make docker-down` | Stop Docker services |

## Environment Variables

See `.env.example` for all available configuration options.

## API Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## License

Proprietary - All rights reserved
```

---

# Step 13: Verify Setup

Run these commands to verify everything is set up correctly:

```powershell
# 1. Check Python version
python --version
# Expected: Python 3.12.x

# 2. Check uv is installed
uv --version
# Expected: uv 0.x.x

# 3. Check dependencies installed
uv run python -c "import fastapi, sqlalchemy, redis, langchain; print('All core packages installed!')"

# 4. Check Docker services
docker compose ps
# Expected: All services "Up" and "healthy"

# 5. Test database connection
docker compose exec postgres psql -U postgres -d macp -c "SELECT 1;"
# Expected: Shows "1"

# 6. Test Redis connection
docker compose exec redis redis-cli ping
# Expected: PONG

# 7. Check project structure
Get-ChildItem -Recurse -Directory src | Select-Object FullName
```

---

# Summary: Complete Command Sequence

Here's the complete sequence of commands to run:

```powershell
# =============================================================================
# STEP 1: Navigate and Create Structure
# =============================================================================
cd "c:\Users\PrajwalRaj\Desktop\My Learning 5\Multi-Agentic Company Platform"
mkdir backend
cd backend

# Create directories
mkdir src, tests, alembic, alembic\versions, scripts
mkdir src\config, src\core, src\models, src\schemas, src\repositories
mkdir src\services, src\api, src\api\v1, src\agents
mkdir src\agents\graphs, src\agents\tools, src\agents\prompts, src\agents\memory
mkdir src\integrations, src\integrations\github, src\integrations\slack, src\integrations\email
mkdir src\workers, src\websocket, src\db

# =============================================================================
# STEP 2: Create __init__.py files
# =============================================================================
$dirs = @(
    "src", "src\config", "src\core", "src\models", "src\schemas",
    "src\repositories", "src\services", "src\api", "src\api\v1",
    "src\agents", "src\agents\graphs", "src\agents\tools",
    "src\agents\prompts", "src\agents\memory", "src\integrations",
    "src\integrations\github", "src\integrations\slack",
    "src\integrations\email", "src\workers", "src\websocket",
    "src\db", "tests"
)
foreach ($dir in $dirs) {
    New-Item -ItemType File -Path "$dir\__init__.py" -Force
}

# =============================================================================
# STEP 3: Initialize uv project
# =============================================================================
uv init --name macp-backend

# =============================================================================
# STEP 4: Copy/Create config files (from this guide)
# =============================================================================
# - pyproject.toml
# - .env.example
# - docker-compose.yml
# - scripts/init-db.sql
# - Makefile
# - .gitignore
# - README.md
# - alembic.ini

# =============================================================================
# STEP 5: Install dependencies
# =============================================================================
uv sync --all-extras

# =============================================================================
# STEP 6: Start Docker services
# =============================================================================
docker compose up -d

# Wait for services to be healthy
Start-Sleep -Seconds 10

# Verify services
docker compose ps

# =============================================================================
# STEP 7: Verify setup
# =============================================================================
uv run python -c "import fastapi; print(f'FastAPI {fastapi.__version__} installed!')"

Write-Host "Backend setup complete! Ready to start coding." -ForegroundColor Green
```

---

# Next Steps

After running all these commands, you'll have:

1. ✅ Backend project structure created
2. ✅ Dependencies installed via uv
3. ✅ Docker services running (PostgreSQL, Redis, Qdrant, MinIO)
4. ✅ Environment configuration ready
5. ✅ Development tools configured (Ruff, MyPy, Pytest)

**Next we will create the actual source code files:**

1. `src/config/settings.py` - Configuration
2. `src/main.py` & `src/app.py` - Application entry
3. `src/models/base.py` - Database models
4. `src/core/security.py` - Authentication
5. `src/api/v1/health.py` - Health endpoints
6. And more...

Would you like me to proceed with creating the actual source code files?
