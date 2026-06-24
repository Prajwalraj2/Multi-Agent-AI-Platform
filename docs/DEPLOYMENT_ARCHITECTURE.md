# Multi-Agentic Company Platform
## Deployment Architecture - Complete Guide

> **Purpose**: Complete specification of infrastructure, containerization, CI/CD, monitoring, and production deployment strategies.

---

# Table of Contents

1. [Infrastructure Overview](#1-infrastructure-overview)
2. [Docker Configuration](#2-docker-configuration)
3. [Kubernetes Setup](#3-kubernetes-setup)
4. [CI/CD Pipelines](#4-cicd-pipelines)
5. [Infrastructure as Code](#5-infrastructure-as-code)
6. [Database & Migrations](#6-database--migrations)
7. [Secrets Management](#7-secrets-management)
8. [Monitoring & Observability](#8-monitoring--observability)
9. [Logging & Tracing](#9-logging--tracing)
10. [Scaling Strategies](#10-scaling-strategies)
11. [Security Hardening](#11-security-hardening)
12. [Disaster Recovery](#12-disaster-recovery)
13. [Environment Management](#13-environment-management)

---

# 1. Infrastructure Overview

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        PRODUCTION INFRASTRUCTURE                             │
└─────────────────────────────────────────────────────────────────────────────┘

                                   INTERNET
                                      │
                                      ▼
                          ┌───────────────────────┐
                          │      CLOUDFLARE       │
                          │   (CDN, DDoS, WAF)    │
                          └───────────┬───────────┘
                                      │
                    ┌─────────────────┴─────────────────┐
                    │                                   │
                    ▼                                   ▼
          ┌─────────────────┐               ┌─────────────────┐
          │   FRONTEND      │               │    API GATEWAY  │
          │   (Vercel)      │               │   (AWS ALB)     │
          │                 │               │                 │
          │  Next.js SSR    │               │  SSL Term       │
          │  Static Assets  │               │  Rate Limiting  │
          └─────────────────┘               └────────┬────────┘
                                                     │
┌────────────────────────────────────────────────────┼────────────────────────┐
│                              AWS VPC                │                        │
│                                                     ▼                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        KUBERNETES CLUSTER (EKS)                      │   │
│  │                                                                      │   │
│  │   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                │   │
│  │   │   BACKEND   │  │   WORKERS   │  │  WEBSOCKET  │                │   │
│  │   │   (FastAPI) │  │  (ARQ/Celery)│  │   (Socket) │                │   │
│  │   │             │  │             │  │             │                │   │
│  │   │  Pods: 3-10 │  │  Pods: 2-20 │  │  Pods: 2-5  │                │   │
│  │   │  HPA: CPU   │  │  HPA: Queue │  │  HPA: Conn  │                │   │
│  │   └─────────────┘  └─────────────┘  └─────────────┘                │   │
│  │                                                                      │   │
│  │   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                │   │
│  │   │AGENT RUNTIME│  │  SCHEDULER  │  │  WEBHOOKS   │                │   │
│  │   │ (LangGraph) │  │  (APSchedule)│  │  (Handler)  │                │   │
│  │   │             │  │             │  │             │                │   │
│  │   │  Pods: 5-50 │  │  Pods: 1    │  │  Pods: 2-3  │                │   │
│  │   │  HPA: Tasks │  │  (Singleton)│  │             │                │   │
│  │   └─────────────┘  └─────────────┘  └─────────────┘                │   │
│  │                                                                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                      │                                      │
│         ┌────────────────────────────┼────────────────────────────┐        │
│         │                            │                            │        │
│         ▼                            ▼                            ▼        │
│  ┌─────────────┐            ┌─────────────┐            ┌─────────────┐    │
│  │  POSTGRES   │            │    REDIS    │            │   QDRANT    │    │
│  │  (RDS)      │            │ (ElastiCache)│            │  (EC2/K8s) │    │
│  │             │            │             │            │             │    │
│  │  Primary +  │            │  Cluster    │            │  Vector DB  │    │
│  │  Replica    │            │  Mode       │            │  for RAG    │    │
│  └─────────────┘            └─────────────┘            └─────────────┘    │
│                                                                            │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                         STORAGE & QUEUES                             │  │
│  │                                                                      │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                 │  │
│  │  │     S3      │  │     SQS     │  │     SNS     │                 │  │
│  │  │  (Storage)  │  │   (Queues)  │  │ (Pub/Sub)   │                 │  │
│  │  └─────────────┘  └─────────────┘  └─────────────┘                 │  │
│  │                                                                      │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘

                    ┌─────────────────────────────────┐
                    │        EXTERNAL SERVICES        │
                    │                                 │
                    │  OpenAI │ Anthropic │ GitHub    │
                    │  Slack  │ SendGrid  │ Stripe    │
                    └─────────────────────────────────┘
```

## Service Components

| Service | Technology | Scaling | Purpose |
|---------|------------|---------|---------|
| **Frontend** | Next.js on Vercel | Auto | UI, SSR |
| **API** | FastAPI on K8s | HPA (3-10) | REST API |
| **Workers** | ARQ on K8s | HPA (2-20) | Background jobs |
| **Agents** | LangGraph on K8s | HPA (5-50) | AI agent execution |
| **WebSocket** | Socket.io on K8s | HPA (2-5) | Real-time |
| **Scheduler** | APScheduler | Singleton | Cron jobs |
| **PostgreSQL** | AWS RDS | Read replicas | Primary DB |
| **Redis** | AWS ElastiCache | Cluster | Cache/Queue |
| **Qdrant** | Self-hosted/Cloud | Sharding | Vector DB |
| **S3** | AWS S3 | Unlimited | File storage |

---

# 2. Docker Configuration

## Project Structure

```
├── docker/
│   ├── backend/
│   │   ├── Dockerfile
│   │   └── Dockerfile.dev
│   ├── worker/
│   │   └── Dockerfile
│   ├── agent/
│   │   └── Dockerfile
│   ├── frontend/
│   │   ├── Dockerfile
│   │   └── Dockerfile.dev
│   └── nginx/
│       ├── Dockerfile
│       └── nginx.conf
├── docker-compose.yml
├── docker-compose.dev.yml
├── docker-compose.prod.yml
└── .dockerignore
```

## Backend Dockerfile

```dockerfile
# docker/backend/Dockerfile
# =============================================================================
# Multi-stage build for Python FastAPI backend
# =============================================================================

# -----------------------------------------------------------------------------
# Stage 1: Builder
# -----------------------------------------------------------------------------
FROM python:3.12-slim as builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv for fast dependency management
RUN pip install uv

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies
RUN uv sync --frozen --no-dev

# -----------------------------------------------------------------------------
# Stage 2: Runtime
# -----------------------------------------------------------------------------
FROM python:3.12-slim as runtime

WORKDIR /app

# Create non-root user
RUN groupadd --gid 1000 appgroup \
    && useradd --uid 1000 --gid appgroup --shell /bin/bash appuser

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy virtual environment from builder
COPY --from=builder /app/.venv /app/.venv

# Copy application code
COPY src/ ./src/
COPY alembic/ ./alembic/
COPY alembic.ini ./

# Set environment
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app"
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Change ownership
RUN chown -R appuser:appgroup /app

# Switch to non-root user
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Backend Dev Dockerfile

```dockerfile
# docker/backend/Dockerfile.dev
FROM python:3.12-slim

WORKDIR /app

# Install dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install uv
RUN pip install uv

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install all dependencies (including dev)
RUN uv sync --frozen

# Set environment
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app"
ENV PYTHONUNBUFFERED=1

# Expose port
EXPOSE 8000

# Run with reload
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

## Worker Dockerfile

```dockerfile
# docker/worker/Dockerfile
FROM python:3.12-slim as builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN pip install uv

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

# -----------------------------------------------------------------------------
FROM python:3.12-slim as runtime

WORKDIR /app

RUN groupadd --gid 1000 appgroup \
    && useradd --uid 1000 --gid appgroup --shell /bin/bash appuser

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /app/.venv /app/.venv
COPY src/ ./src/

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app"
ENV PYTHONUNBUFFERED=1

RUN chown -R appuser:appgroup /app
USER appuser

# Health check for worker
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD python -c "import redis; r = redis.from_url('${REDIS_URL}'); r.ping()" || exit 1

# Run ARQ worker
CMD ["arq", "src.workers.main.WorkerSettings"]
```

## Agent Runtime Dockerfile

```dockerfile
# docker/agent/Dockerfile
FROM python:3.12-slim as builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN pip install uv

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

# -----------------------------------------------------------------------------
FROM python:3.12-slim as runtime

WORKDIR /app

RUN groupadd --gid 1000 appgroup \
    && useradd --uid 1000 --gid appgroup --shell /bin/bash appuser

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /app/.venv /app/.venv
COPY src/ ./src/

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app"
ENV PYTHONUNBUFFERED=1

# Agent-specific settings
ENV AGENT_MAX_CONCURRENT=10
ENV AGENT_TIMEOUT=3600

RUN chown -R appuser:appgroup /app
USER appuser

# Run agent executor
CMD ["python", "-m", "src.agents.executor"]
```

## Frontend Dockerfile

```dockerfile
# docker/frontend/Dockerfile
# =============================================================================
# Multi-stage build for Next.js frontend
# =============================================================================

# -----------------------------------------------------------------------------
# Stage 1: Dependencies
# -----------------------------------------------------------------------------
FROM node:20-alpine AS deps

WORKDIR /app

# Install dependencies
COPY package.json pnpm-lock.yaml ./
RUN corepack enable pnpm && pnpm install --frozen-lockfile

# -----------------------------------------------------------------------------
# Stage 2: Builder
# -----------------------------------------------------------------------------
FROM node:20-alpine AS builder

WORKDIR /app

COPY --from=deps /app/node_modules ./node_modules
COPY . .

# Build arguments for environment
ARG NEXT_PUBLIC_API_URL
ARG NEXT_PUBLIC_WS_URL

ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
ENV NEXT_PUBLIC_WS_URL=$NEXT_PUBLIC_WS_URL
ENV NEXT_TELEMETRY_DISABLED=1

RUN corepack enable pnpm && pnpm build

# -----------------------------------------------------------------------------
# Stage 3: Runner
# -----------------------------------------------------------------------------
FROM node:20-alpine AS runner

WORKDIR /app

ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1

# Create non-root user
RUN addgroup --system --gid 1001 nodejs \
    && adduser --system --uid 1001 nextjs

# Copy built application
COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs

EXPOSE 3000

ENV PORT=3000
ENV HOSTNAME="0.0.0.0"

CMD ["node", "server.js"]
```

## Docker Compose (Development)

```yaml
# docker-compose.dev.yml
version: '3.8'

services:
  # ==========================================================================
  # Backend API
  # ==========================================================================
  backend:
    build:
      context: .
      dockerfile: docker/backend/Dockerfile.dev
    ports:
      - "8000:8000"
    volumes:
      - ./src:/app/src:cached
      - ./alembic:/app/alembic:cached
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/agentops
      - REDIS_URL=redis://redis:6379/0
      - QDRANT_URL=http://qdrant:6333
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - DEBUG=true
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    networks:
      - app-network

  # ==========================================================================
  # Background Worker
  # ==========================================================================
  worker:
    build:
      context: .
      dockerfile: docker/backend/Dockerfile.dev
    command: arq src.workers.main.WorkerSettings --watch ./src
    volumes:
      - ./src:/app/src:cached
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/agentops
      - REDIS_URL=redis://redis:6379/0
      - QDRANT_URL=http://qdrant:6333
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    depends_on:
      - backend
      - redis
    networks:
      - app-network

  # ==========================================================================
  # Frontend
  # ==========================================================================
  frontend:
    build:
      context: ./frontend
      dockerfile: ../docker/frontend/Dockerfile.dev
    ports:
      - "3000:3000"
    volumes:
      - ./frontend/src:/app/src:cached
      - ./frontend/public:/app/public:cached
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8000
      - NEXT_PUBLIC_WS_URL=ws://localhost:8000
    depends_on:
      - backend
    networks:
      - app-network

  # ==========================================================================
  # PostgreSQL
  # ==========================================================================
  postgres:
    image: postgres:16-alpine
    ports:
      - "5432:5432"
    environment:
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
      - POSTGRES_DB=agentops
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5
    networks:
      - app-network

  # ==========================================================================
  # Redis
  # ==========================================================================
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 5s
      retries: 5
    networks:
      - app-network

  # ==========================================================================
  # Qdrant Vector DB
  # ==========================================================================
  qdrant:
    image: qdrant/qdrant:latest
    ports:
      - "6333:6333"
      - "6334:6334"
    volumes:
      - qdrant_data:/qdrant/storage
    networks:
      - app-network

  # ==========================================================================
  # MinIO (S3-compatible storage)
  # ==========================================================================
  minio:
    image: minio/minio:latest
    ports:
      - "9000:9000"
      - "9001:9001"
    environment:
      - MINIO_ROOT_USER=minioadmin
      - MINIO_ROOT_PASSWORD=minioadmin
    volumes:
      - minio_data:/data
    command: server /data --console-address ":9001"
    networks:
      - app-network

volumes:
  postgres_data:
  redis_data:
  qdrant_data:
  minio_data:

networks:
  app-network:
    driver: bridge
```

## Docker Compose (Production)

```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  backend:
    image: ${REGISTRY}/agentops-backend:${VERSION}
    deploy:
      replicas: 3
      resources:
        limits:
          cpus: '1'
          memory: 2G
        reservations:
          cpus: '0.5'
          memory: 1G
      restart_policy:
        condition: on-failure
        delay: 5s
        max_attempts: 3
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
      - QDRANT_URL=${QDRANT_URL}
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    networks:
      - app-network
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

  worker:
    image: ${REGISTRY}/agentops-worker:${VERSION}
    deploy:
      replicas: 5
      resources:
        limits:
          cpus: '2'
          memory: 4G
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
    networks:
      - app-network

  agent:
    image: ${REGISTRY}/agentops-agent:${VERSION}
    deploy:
      replicas: 10
      resources:
        limits:
          cpus: '2'
          memory: 8G
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    networks:
      - app-network

networks:
  app-network:
    external: true
```

---

# 3. Kubernetes Setup

## Namespace & RBAC

```yaml
# k8s/base/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: agentops
  labels:
    name: agentops
    environment: production

---
# k8s/base/rbac.yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: agentops-sa
  namespace: agentops

---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: agentops-role
  namespace: agentops
rules:
  - apiGroups: [""]
    resources: ["pods", "configmaps", "secrets"]
    verbs: ["get", "list", "watch"]
  - apiGroups: [""]
    resources: ["pods/exec"]
    verbs: ["create"]

---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: agentops-rolebinding
  namespace: agentops
subjects:
  - kind: ServiceAccount
    name: agentops-sa
    namespace: agentops
roleRef:
  kind: Role
  name: agentops-role
  apiGroup: rbac.authorization.k8s.io
```

## Backend Deployment

```yaml
# k8s/backend/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend
  namespace: agentops
  labels:
    app: backend
    component: api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: backend
  template:
    metadata:
      labels:
        app: backend
        component: api
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "8000"
        prometheus.io/path: "/metrics"
    spec:
      serviceAccountName: agentops-sa
      
      # Pod anti-affinity for HA
      affinity:
        podAntiAffinity:
          preferredDuringSchedulingIgnoredDuringExecution:
            - weight: 100
              podAffinityTerm:
                labelSelector:
                  matchLabels:
                    app: backend
                topologyKey: kubernetes.io/hostname
      
      containers:
        - name: backend
          image: ${REGISTRY}/agentops-backend:${VERSION}
          imagePullPolicy: Always
          
          ports:
            - containerPort: 8000
              name: http
          
          resources:
            requests:
              cpu: "500m"
              memory: "1Gi"
            limits:
              cpu: "1000m"
              memory: "2Gi"
          
          env:
            - name: DATABASE_URL
              valueFrom:
                secretKeyRef:
                  name: agentops-secrets
                  key: database-url
            - name: REDIS_URL
              valueFrom:
                secretKeyRef:
                  name: agentops-secrets
                  key: redis-url
            - name: OPENAI_API_KEY
              valueFrom:
                secretKeyRef:
                  name: agentops-secrets
                  key: openai-api-key
            - name: POD_NAME
              valueFrom:
                fieldRef:
                  fieldPath: metadata.name
          
          envFrom:
            - configMapRef:
                name: agentops-config
          
          livenessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 15
            periodSeconds: 20
            timeoutSeconds: 5
            failureThreshold: 3
          
          readinessProbe:
            httpGet:
              path: /health/ready
              port: 8000
            initialDelaySeconds: 5
            periodSeconds: 10
            timeoutSeconds: 3
            failureThreshold: 3
          
          securityContext:
            runAsNonRoot: true
            runAsUser: 1000
            readOnlyRootFilesystem: true
            allowPrivilegeEscalation: false
          
          volumeMounts:
            - name: tmp
              mountPath: /tmp
      
      volumes:
        - name: tmp
          emptyDir: {}
      
      terminationGracePeriodSeconds: 30

---
# k8s/backend/service.yaml
apiVersion: v1
kind: Service
metadata:
  name: backend
  namespace: agentops
  labels:
    app: backend
spec:
  type: ClusterIP
  ports:
    - port: 80
      targetPort: 8000
      protocol: TCP
      name: http
  selector:
    app: backend

---
# k8s/backend/hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: backend-hpa
  namespace: agentops
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: backend
  minReplicas: 3
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
    - type: Resource
      resource:
        name: memory
        target:
          type: Utilization
          averageUtilization: 80
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
        - type: Percent
          value: 10
          periodSeconds: 60
    scaleUp:
      stabilizationWindowSeconds: 0
      policies:
        - type: Percent
          value: 100
          periodSeconds: 15
        - type: Pods
          value: 4
          periodSeconds: 15
      selectPolicy: Max
```

## Worker Deployment

```yaml
# k8s/worker/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: worker
  namespace: agentops
  labels:
    app: worker
    component: background
spec:
  replicas: 5
  selector:
    matchLabels:
      app: worker
  template:
    metadata:
      labels:
        app: worker
        component: background
    spec:
      serviceAccountName: agentops-sa
      
      containers:
        - name: worker
          image: ${REGISTRY}/agentops-worker:${VERSION}
          
          resources:
            requests:
              cpu: "500m"
              memory: "2Gi"
            limits:
              cpu: "2000m"
              memory: "4Gi"
          
          env:
            - name: DATABASE_URL
              valueFrom:
                secretKeyRef:
                  name: agentops-secrets
                  key: database-url
            - name: REDIS_URL
              valueFrom:
                secretKeyRef:
                  name: agentops-secrets
                  key: redis-url
            - name: WORKER_CONCURRENCY
              value: "10"
          
          livenessProbe:
            exec:
              command:
                - python
                - -c
                - "import redis; r = redis.from_url('${REDIS_URL}'); r.ping()"
            initialDelaySeconds: 30
            periodSeconds: 30
          
          securityContext:
            runAsNonRoot: true
            runAsUser: 1000
      
      terminationGracePeriodSeconds: 60

---
# k8s/worker/hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: worker-hpa
  namespace: agentops
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: worker
  minReplicas: 2
  maxReplicas: 20
  metrics:
    - type: External
      external:
        metric:
          name: redis_queue_length
          selector:
            matchLabels:
              queue: arq:queue
        target:
          type: AverageValue
          averageValue: "100"
```

## Agent Runtime Deployment

```yaml
# k8s/agent/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: agent-runtime
  namespace: agentops
  labels:
    app: agent-runtime
    component: ai
spec:
  replicas: 10
  selector:
    matchLabels:
      app: agent-runtime
  template:
    metadata:
      labels:
        app: agent-runtime
        component: ai
    spec:
      serviceAccountName: agentops-sa
      
      # Prefer nodes with more resources for AI workloads
      affinity:
        nodeAffinity:
          preferredDuringSchedulingIgnoredDuringExecution:
            - weight: 1
              preference:
                matchExpressions:
                  - key: workload-type
                    operator: In
                    values:
                      - ai-compute
      
      containers:
        - name: agent
          image: ${REGISTRY}/agentops-agent:${VERSION}
          
          resources:
            requests:
              cpu: "1000m"
              memory: "4Gi"
            limits:
              cpu: "2000m"
              memory: "8Gi"
          
          env:
            - name: DATABASE_URL
              valueFrom:
                secretKeyRef:
                  name: agentops-secrets
                  key: database-url
            - name: REDIS_URL
              valueFrom:
                secretKeyRef:
                  name: agentops-secrets
                  key: redis-url
            - name: QDRANT_URL
              valueFrom:
                secretKeyRef:
                  name: agentops-secrets
                  key: qdrant-url
            - name: OPENAI_API_KEY
              valueFrom:
                secretKeyRef:
                  name: agentops-secrets
                  key: openai-api-key
            - name: ANTHROPIC_API_KEY
              valueFrom:
                secretKeyRef:
                  name: agentops-secrets
                  key: anthropic-api-key
            - name: AGENT_MAX_CONCURRENT
              value: "5"
            - name: AGENT_TIMEOUT
              value: "3600"
          
          securityContext:
            runAsNonRoot: true
            runAsUser: 1000
      
      terminationGracePeriodSeconds: 120

---
# k8s/agent/hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: agent-runtime-hpa
  namespace: agentops
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: agent-runtime
  minReplicas: 5
  maxReplicas: 50
  metrics:
    - type: External
      external:
        metric:
          name: pending_agent_tasks
        target:
          type: AverageValue
          averageValue: "5"
```

## Ingress Configuration

```yaml
# k8s/ingress/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: agentops-ingress
  namespace: agentops
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/proxy-body-size: "50m"
    nginx.ingress.kubernetes.io/proxy-read-timeout: "300"
    nginx.ingress.kubernetes.io/proxy-send-timeout: "300"
    nginx.ingress.kubernetes.io/rate-limit: "100"
    nginx.ingress.kubernetes.io/rate-limit-window: "1m"
spec:
  tls:
    - hosts:
        - api.agentops.io
        - ws.agentops.io
      secretName: agentops-tls
  rules:
    - host: api.agentops.io
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: backend
                port:
                  number: 80
    - host: ws.agentops.io
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: websocket
                port:
                  number: 80
```

## ConfigMap & Secrets

```yaml
# k8s/config/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: agentops-config
  namespace: agentops
data:
  ENVIRONMENT: "production"
  LOG_LEVEL: "INFO"
  CORS_ORIGINS: "https://agentops.io,https://app.agentops.io"
  DEFAULT_LLM_MODEL: "gpt-4o"
  DEFAULT_EMBEDDING_MODEL: "text-embedding-3-small"
  RATE_LIMIT_REQUESTS: "100"
  RATE_LIMIT_WINDOW: "60"

---
# k8s/config/secrets.yaml (use sealed-secrets or external-secrets in production)
apiVersion: v1
kind: Secret
metadata:
  name: agentops-secrets
  namespace: agentops
type: Opaque
stringData:
  database-url: "postgresql+asyncpg://user:pass@host:5432/agentops"
  redis-url: "redis://host:6379/0"
  qdrant-url: "http://qdrant:6333"
  openai-api-key: "sk-..."
  anthropic-api-key: "sk-ant-..."
  encryption-key: "..."
  jwt-secret: "..."
```

---

# 4. CI/CD Pipelines

## GitHub Actions Workflow

```yaml
# .github/workflows/ci-cd.yml
name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]
  release:
    types: [published]

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  # ===========================================================================
  # Lint & Type Check
  # ===========================================================================
  lint:
    name: Lint & Type Check
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      
      - name: Install uv
        run: pip install uv
      
      - name: Install dependencies
        run: uv sync --frozen
      
      - name: Run Ruff (linting)
        run: uv run ruff check src/
      
      - name: Run Ruff (formatting)
        run: uv run ruff format --check src/
      
      - name: Run MyPy (type checking)
        run: uv run mypy src/

  # ===========================================================================
  # Backend Tests
  # ===========================================================================
  test-backend:
    name: Backend Tests
    runs-on: ubuntu-latest
    needs: lint
    
    services:
      postgres:
        image: postgres:16-alpine
        env:
          POSTGRES_USER: test
          POSTGRES_PASSWORD: test
          POSTGRES_DB: test
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
      
      redis:
        image: redis:7-alpine
        ports:
          - 6379:6379
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      
      - name: Install uv
        run: pip install uv
      
      - name: Install dependencies
        run: uv sync --frozen
      
      - name: Run tests
        env:
          DATABASE_URL: postgresql+asyncpg://test:test@localhost:5432/test
          REDIS_URL: redis://localhost:6379/0
          TESTING: "true"
        run: |
          uv run pytest tests/ \
            --cov=src \
            --cov-report=xml \
            --cov-report=html \
            -v
      
      - name: Upload coverage
        uses: codecov/codecov-action@v4
        with:
          files: ./coverage.xml
          fail_ci_if_error: true

  # ===========================================================================
  # Frontend Tests
  # ===========================================================================
  test-frontend:
    name: Frontend Tests
    runs-on: ubuntu-latest
    needs: lint
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'
      
      - name: Enable pnpm
        run: corepack enable pnpm
      
      - name: Install dependencies
        working-directory: ./frontend
        run: pnpm install --frozen-lockfile
      
      - name: Run ESLint
        working-directory: ./frontend
        run: pnpm lint
      
      - name: Run TypeScript check
        working-directory: ./frontend
        run: pnpm type-check
      
      - name: Run tests
        working-directory: ./frontend
        run: pnpm test -- --coverage
      
      - name: Build
        working-directory: ./frontend
        run: pnpm build

  # ===========================================================================
  # Build & Push Images
  # ===========================================================================
  build:
    name: Build & Push
    runs-on: ubuntu-latest
    needs: [test-backend, test-frontend]
    if: github.event_name != 'pull_request'
    
    permissions:
      contents: read
      packages: write
    
    strategy:
      matrix:
        include:
          - component: backend
            dockerfile: docker/backend/Dockerfile
            context: .
          - component: worker
            dockerfile: docker/worker/Dockerfile
            context: .
          - component: agent
            dockerfile: docker/agent/Dockerfile
            context: .
          - component: frontend
            dockerfile: docker/frontend/Dockerfile
            context: ./frontend
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3
      
      - name: Login to Container Registry
        uses: docker/login-action@v3
        with:
          registry: ${{ env.REGISTRY }}
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      
      - name: Extract metadata
        id: meta
        uses: docker/metadata-action@v5
        with:
          images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}-${{ matrix.component }}
          tags: |
            type=ref,event=branch
            type=ref,event=pr
            type=semver,pattern={{version}}
            type=semver,pattern={{major}}.{{minor}}
            type=sha,prefix=
      
      - name: Build and push
        uses: docker/build-push-action@v5
        with:
          context: ${{ matrix.context }}
          file: ${{ matrix.dockerfile }}
          push: true
          tags: ${{ steps.meta.outputs.tags }}
          labels: ${{ steps.meta.outputs.labels }}
          cache-from: type=gha
          cache-to: type=gha,mode=max
          build-args: |
            NEXT_PUBLIC_API_URL=${{ vars.API_URL }}
            NEXT_PUBLIC_WS_URL=${{ vars.WS_URL }}

  # ===========================================================================
  # Deploy to Staging
  # ===========================================================================
  deploy-staging:
    name: Deploy to Staging
    runs-on: ubuntu-latest
    needs: build
    if: github.ref == 'refs/heads/develop'
    environment: staging
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1
      
      - name: Update kubeconfig
        run: aws eks update-kubeconfig --name agentops-staging --region us-east-1
      
      - name: Deploy to Kubernetes
        run: |
          export VERSION=${{ github.sha }}
          export REGISTRY=${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}
          
          envsubst < k8s/backend/deployment.yaml | kubectl apply -f -
          envsubst < k8s/worker/deployment.yaml | kubectl apply -f -
          envsubst < k8s/agent/deployment.yaml | kubectl apply -f -
          
          kubectl rollout status deployment/backend -n agentops
          kubectl rollout status deployment/worker -n agentops
          kubectl rollout status deployment/agent-runtime -n agentops

  # ===========================================================================
  # Deploy to Production
  # ===========================================================================
  deploy-production:
    name: Deploy to Production
    runs-on: ubuntu-latest
    needs: build
    if: github.event_name == 'release'
    environment: production
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1
      
      - name: Update kubeconfig
        run: aws eks update-kubeconfig --name agentops-prod --region us-east-1
      
      - name: Deploy to Kubernetes
        run: |
          export VERSION=${{ github.ref_name }}
          export REGISTRY=${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}
          
          envsubst < k8s/backend/deployment.yaml | kubectl apply -f -
          envsubst < k8s/worker/deployment.yaml | kubectl apply -f -
          envsubst < k8s/agent/deployment.yaml | kubectl apply -f -
          
          kubectl rollout status deployment/backend -n agentops --timeout=300s
          kubectl rollout status deployment/worker -n agentops --timeout=300s
          kubectl rollout status deployment/agent-runtime -n agentops --timeout=300s
      
      - name: Run database migrations
        run: |
          kubectl exec -n agentops deployment/backend -- \
            alembic upgrade head
      
      - name: Notify Slack
        uses: slackapi/slack-github-action@v1
        with:
          payload: |
            {
              "text": "🚀 Production deployment complete: ${{ github.ref_name }}"
            }
        env:
          SLACK_WEBHOOK_URL: ${{ secrets.SLACK_WEBHOOK_URL }}
```

## Database Migration Workflow

```yaml
# .github/workflows/migrations.yml
name: Database Migrations

on:
  workflow_dispatch:
    inputs:
      environment:
        description: 'Environment to run migrations'
        required: true
        type: choice
        options:
          - staging
          - production
      action:
        description: 'Migration action'
        required: true
        type: choice
        options:
          - upgrade
          - downgrade
          - status
      revision:
        description: 'Revision (for downgrade)'
        required: false
        type: string

jobs:
  migrate:
    name: Run Migration
    runs-on: ubuntu-latest
    environment: ${{ inputs.environment }}
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1
      
      - name: Update kubeconfig
        run: |
          aws eks update-kubeconfig \
            --name agentops-${{ inputs.environment }} \
            --region us-east-1
      
      - name: Check migration status
        if: inputs.action == 'status'
        run: |
          kubectl exec -n agentops deployment/backend -- \
            alembic current
          kubectl exec -n agentops deployment/backend -- \
            alembic history
      
      - name: Run upgrade
        if: inputs.action == 'upgrade'
        run: |
          kubectl exec -n agentops deployment/backend -- \
            alembic upgrade head
      
      - name: Run downgrade
        if: inputs.action == 'downgrade'
        run: |
          kubectl exec -n agentops deployment/backend -- \
            alembic downgrade ${{ inputs.revision || '-1' }}
```

---

# 5. Infrastructure as Code

## Terraform - Main Configuration

```hcl
# terraform/main.tf
terraform {
  required_version = ">= 1.5.0"
  
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.23"
    }
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.11"
    }
  }
  
  backend "s3" {
    bucket         = "agentops-terraform-state"
    key            = "infrastructure/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    dynamodb_table = "terraform-locks"
  }
}

provider "aws" {
  region = var.aws_region
  
  default_tags {
    tags = {
      Project     = "agentops"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}

# -----------------------------------------------------------------------------
# Variables
# -----------------------------------------------------------------------------
variable "aws_region" {
  default = "us-east-1"
}

variable "environment" {
  type = string
}

variable "vpc_cidr" {
  default = "10.0.0.0/16"
}

# -----------------------------------------------------------------------------
# VPC
# -----------------------------------------------------------------------------
module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "5.1.2"
  
  name = "agentops-${var.environment}"
  cidr = var.vpc_cidr
  
  azs             = ["${var.aws_region}a", "${var.aws_region}b", "${var.aws_region}c"]
  private_subnets = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
  public_subnets  = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]
  
  enable_nat_gateway     = true
  single_nat_gateway     = var.environment != "production"
  enable_dns_hostnames   = true
  enable_dns_support     = true
  
  # Tags for EKS
  public_subnet_tags = {
    "kubernetes.io/role/elb" = 1
  }
  
  private_subnet_tags = {
    "kubernetes.io/role/internal-elb" = 1
  }
}

# -----------------------------------------------------------------------------
# EKS Cluster
# -----------------------------------------------------------------------------
module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "19.17.2"
  
  cluster_name    = "agentops-${var.environment}"
  cluster_version = "1.28"
  
  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnets
  
  cluster_endpoint_public_access = true
  
  eks_managed_node_groups = {
    # General purpose nodes
    general = {
      name           = "general"
      instance_types = ["t3.large"]
      
      min_size     = 2
      max_size     = 10
      desired_size = 3
      
      labels = {
        workload-type = "general"
      }
    }
    
    # AI compute nodes (for agent workloads)
    ai_compute = {
      name           = "ai-compute"
      instance_types = ["m5.xlarge", "m5.2xlarge"]
      
      min_size     = 2
      max_size     = 20
      desired_size = 5
      
      labels = {
        workload-type = "ai-compute"
      }
      
      taints = [{
        key    = "workload-type"
        value  = "ai-compute"
        effect = "NO_SCHEDULE"
      }]
    }
  }
  
  # Add-ons
  cluster_addons = {
    coredns = {
      most_recent = true
    }
    kube-proxy = {
      most_recent = true
    }
    vpc-cni = {
      most_recent = true
    }
  }
}

# -----------------------------------------------------------------------------
# RDS PostgreSQL
# -----------------------------------------------------------------------------
module "rds" {
  source  = "terraform-aws-modules/rds/aws"
  version = "6.1.1"
  
  identifier = "agentops-${var.environment}"
  
  engine               = "postgres"
  engine_version       = "16.1"
  family               = "postgres16"
  major_engine_version = "16"
  instance_class       = var.environment == "production" ? "db.r6g.xlarge" : "db.t3.medium"
  
  allocated_storage     = 100
  max_allocated_storage = 500
  
  db_name  = "agentops"
  username = "agentops"
  port     = 5432
  
  multi_az               = var.environment == "production"
  db_subnet_group_name   = module.vpc.database_subnet_group_name
  vpc_security_group_ids = [aws_security_group.rds.id]
  
  maintenance_window      = "Mon:00:00-Mon:03:00"
  backup_window           = "03:00-06:00"
  backup_retention_period = var.environment == "production" ? 30 : 7
  
  performance_insights_enabled = true
  create_cloudwatch_log_group  = true
  
  deletion_protection = var.environment == "production"
}

# -----------------------------------------------------------------------------
# ElastiCache Redis
# -----------------------------------------------------------------------------
module "elasticache" {
  source  = "terraform-aws-modules/elasticache/aws"
  version = "1.0.0"
  
  cluster_id = "agentops-${var.environment}"
  
  engine         = "redis"
  engine_version = "7.0"
  node_type      = var.environment == "production" ? "cache.r6g.large" : "cache.t3.medium"
  
  num_cache_nodes = var.environment == "production" ? 3 : 1
  
  subnet_ids         = module.vpc.private_subnets
  security_group_ids = [aws_security_group.redis.id]
  
  automatic_failover_enabled = var.environment == "production"
  multi_az_enabled          = var.environment == "production"
}

# -----------------------------------------------------------------------------
# S3 Bucket
# -----------------------------------------------------------------------------
module "s3" {
  source  = "terraform-aws-modules/s3-bucket/aws"
  version = "3.15.1"
  
  bucket = "agentops-${var.environment}-storage"
  
  versioning = {
    enabled = true
  }
  
  server_side_encryption_configuration = {
    rule = {
      apply_server_side_encryption_by_default = {
        sse_algorithm = "AES256"
      }
    }
  }
  
  lifecycle_rule = [
    {
      id      = "cleanup"
      enabled = true
      
      transition = [
        {
          days          = 30
          storage_class = "STANDARD_IA"
        },
        {
          days          = 90
          storage_class = "GLACIER"
        }
      ]
      
      expiration = {
        days = 365
      }
    }
  ]
  
  cors_rule = [
    {
      allowed_headers = ["*"]
      allowed_methods = ["GET", "PUT", "POST"]
      allowed_origins = ["https://agentops.io", "https://app.agentops.io"]
      max_age_seconds = 3600
    }
  ]
}

# -----------------------------------------------------------------------------
# Security Groups
# -----------------------------------------------------------------------------
resource "aws_security_group" "rds" {
  name_prefix = "agentops-rds-"
  vpc_id      = module.vpc.vpc_id
  
  ingress {
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [module.eks.node_security_group_id]
  }
  
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_security_group" "redis" {
  name_prefix = "agentops-redis-"
  vpc_id      = module.vpc.vpc_id
  
  ingress {
    from_port       = 6379
    to_port         = 6379
    protocol        = "tcp"
    security_groups = [module.eks.node_security_group_id]
  }
  
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# -----------------------------------------------------------------------------
# Outputs
# -----------------------------------------------------------------------------
output "cluster_endpoint" {
  value = module.eks.cluster_endpoint
}

output "database_endpoint" {
  value     = module.rds.db_instance_endpoint
  sensitive = true
}

output "redis_endpoint" {
  value     = module.elasticache.endpoint
  sensitive = true
}

output "s3_bucket" {
  value = module.s3.s3_bucket_id
}
```

## Terraform - Monitoring Stack

```hcl
# terraform/monitoring.tf
# -----------------------------------------------------------------------------
# Prometheus & Grafana (Helm)
# -----------------------------------------------------------------------------
resource "helm_release" "prometheus" {
  name       = "prometheus"
  namespace  = "monitoring"
  repository = "https://prometheus-community.github.io/helm-charts"
  chart      = "kube-prometheus-stack"
  version    = "52.1.0"
  
  create_namespace = true
  
  values = [
    <<-EOT
    prometheus:
      prometheusSpec:
        retention: 30d
        storageSpec:
          volumeClaimTemplate:
            spec:
              accessModes: ["ReadWriteOnce"]
              resources:
                requests:
                  storage: 100Gi
    
    grafana:
      adminPassword: ${var.grafana_password}
      ingress:
        enabled: true
        hosts:
          - grafana.agentops.io
        tls:
          - secretName: grafana-tls
            hosts:
              - grafana.agentops.io
    
    alertmanager:
      config:
        global:
          slack_api_url: ${var.slack_webhook_url}
        route:
          receiver: 'slack'
        receivers:
          - name: 'slack'
            slack_configs:
              - channel: '#alerts'
    EOT
  ]
}

# -----------------------------------------------------------------------------
# Loki (Log Aggregation)
# -----------------------------------------------------------------------------
resource "helm_release" "loki" {
  name       = "loki"
  namespace  = "monitoring"
  repository = "https://grafana.github.io/helm-charts"
  chart      = "loki-stack"
  version    = "2.9.11"
  
  values = [
    <<-EOT
    loki:
      persistence:
        enabled: true
        size: 100Gi
    
    promtail:
      enabled: true
    EOT
  ]
}
```

---

# 6. Database & Migrations

## Alembic Configuration

```ini
# alembic.ini
[alembic]
script_location = alembic
prepend_sys_path = .
version_path_separator = os

sqlalchemy.url = driver://user:pass@localhost/dbname

[post_write_hooks]
hooks = ruff
ruff.type = exec
ruff.executable = ruff
ruff.options = format REVISION_SCRIPT_FILENAME

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console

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

## Alembic Env

```python
# alembic/env.py
import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

from src.config.settings import get_settings
from src.models.base import Base

# Import all models for autogenerate
from src.models import *  # noqa

config = context.config
settings = get_settings()

# Set sqlalchemy.url from settings
config.set_main_option("sqlalchemy.url", str(settings.database_url))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations in 'online' mode."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

## Sample Migration

```python
# alembic/versions/001_initial.py
"""Initial migration

Revision ID: 001
Revises: 
Create Date: 2024-01-01 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Users table
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(255), unique=True, nullable=False),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(255)),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('is_superuser', sa.Boolean(), default=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.text('now()')),
    )
    op.create_index('ix_users_email', 'users', ['email'])
    
    # Organizations table
    op.create_table(
        'organizations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('slug', sa.String(100), unique=True, nullable=False),
        sa.Column('settings', postgresql.JSONB, default={}),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.text('now()')),
    )
    
    # Agents table
    op.create_table(
        'agents',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('org_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('organizations.id'), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('type', sa.String(50), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('config', postgresql.JSONB, default={}),
        sa.Column('tools', postgresql.ARRAY(sa.String)),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.text('now()')),
    )
    op.create_index('ix_agents_org_id', 'agents', ['org_id'])
    
    # Tasks table
    op.create_table(
        'tasks',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('org_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('organizations.id'), nullable=False),
        sa.Column('agent_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('agents.id'), nullable=False),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('type', sa.String(50)),
        sa.Column('status', sa.String(50), default='pending'),
        sa.Column('priority', sa.String(20), default='medium'),
        sa.Column('input', postgresql.JSONB),
        sa.Column('output', postgresql.JSONB),
        sa.Column('error', sa.Text()),
        sa.Column('started_at', sa.DateTime(timezone=True)),
        sa.Column('completed_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('ix_tasks_org_id', 'tasks', ['org_id'])
    op.create_index('ix_tasks_agent_id', 'tasks', ['agent_id'])
    op.create_index('ix_tasks_status', 'tasks', ['status'])


def downgrade() -> None:
    op.drop_table('tasks')
    op.drop_table('agents')
    op.drop_table('organizations')
    op.drop_table('users')
```

---

# 7. Secrets Management

## AWS Secrets Manager

```hcl
# terraform/secrets.tf
resource "aws_secretsmanager_secret" "app_secrets" {
  name = "agentops/${var.environment}/app"
  
  recovery_window_in_days = var.environment == "production" ? 30 : 0
}

resource "aws_secretsmanager_secret_version" "app_secrets" {
  secret_id = aws_secretsmanager_secret.app_secrets.id
  secret_string = jsonencode({
    database_url    = "postgresql+asyncpg://${module.rds.db_instance_username}:${random_password.db.result}@${module.rds.db_instance_endpoint}/${module.rds.db_instance_name}"
    redis_url       = "redis://${module.elasticache.endpoint}:6379/0"
    jwt_secret      = random_password.jwt.result
    encryption_key  = random_password.encryption.result
  })
}

# IAM policy for secrets access
resource "aws_iam_policy" "secrets_access" {
  name = "agentops-${var.environment}-secrets-access"
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "secretsmanager:GetSecretValue",
          "secretsmanager:DescribeSecret"
        ]
        Resource = [
          aws_secretsmanager_secret.app_secrets.arn
        ]
      }
    ]
  })
}
```

## External Secrets Operator

```yaml
# k8s/secrets/external-secret.yaml
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: agentops-secrets
  namespace: agentops
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: aws-secrets-manager
    kind: ClusterSecretStore
  target:
    name: agentops-secrets
    creationPolicy: Owner
  data:
    - secretKey: database-url
      remoteRef:
        key: agentops/production/app
        property: database_url
    - secretKey: redis-url
      remoteRef:
        key: agentops/production/app
        property: redis_url
    - secretKey: jwt-secret
      remoteRef:
        key: agentops/production/app
        property: jwt_secret
    - secretKey: openai-api-key
      remoteRef:
        key: agentops/production/api-keys
        property: openai
    - secretKey: anthropic-api-key
      remoteRef:
        key: agentops/production/api-keys
        property: anthropic

---
apiVersion: external-secrets.io/v1beta1
kind: ClusterSecretStore
metadata:
  name: aws-secrets-manager
spec:
  provider:
    aws:
      service: SecretsManager
      region: us-east-1
      auth:
        jwt:
          serviceAccountRef:
            name: external-secrets-sa
            namespace: external-secrets
```

---

# 8. Monitoring & Observability

## Monitoring Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        MONITORING STACK                                      │
└─────────────────────────────────────────────────────────────────────────────┘

                         ┌─────────────────┐
                         │    GRAFANA      │
                         │   Dashboards    │
                         └────────┬────────┘
                                  │
          ┌───────────────────────┼───────────────────────┐
          │                       │                       │
          ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   PROMETHEUS    │    │      LOKI       │    │     TEMPO       │
│    Metrics      │    │     Logs        │    │    Traces       │
└────────┬────────┘    └────────┬────────┘    └────────┬────────┘
         │                      │                      │
         │                      │                      │
┌────────┴────────────────────┴──────────────────────┴────────┐
│                                                              │
│                    APPLICATION PODS                          │
│                                                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │   Backend   │  │   Worker    │  │    Agent    │         │
│  │             │  │             │  │             │         │
│  │ /metrics    │  │ /metrics    │  │ /metrics    │         │
│  │ structlog   │  │ structlog   │  │ structlog   │         │
│  │ opentelemetry│ │ opentelemetry│ │ opentelemetry│        │
│  └─────────────┘  └─────────────┘  └─────────────┘         │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

## Prometheus Metrics

```python
# src/core/metrics.py
from prometheus_client import Counter, Histogram, Gauge, Info

# Application info
app_info = Info("agentops_app", "Application information")
app_info.info({
    "version": "1.0.0",
    "environment": "production",
})

# HTTP metrics
http_requests_total = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"]
)

http_request_duration = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration",
    ["method", "endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
)

# Agent metrics
agent_tasks_total = Counter(
    "agent_tasks_total",
    "Total agent tasks",
    ["agent_type", "status"]
)

agent_task_duration = Histogram(
    "agent_task_duration_seconds",
    "Agent task duration",
    ["agent_type"],
    buckets=[10, 30, 60, 120, 300, 600, 1800, 3600]
)

active_agents = Gauge(
    "active_agents",
    "Number of active agents",
    ["org_id"]
)

# LLM metrics
llm_requests_total = Counter(
    "llm_requests_total",
    "Total LLM API requests",
    ["provider", "model", "status"]
)

llm_tokens_total = Counter(
    "llm_tokens_total",
    "Total LLM tokens",
    ["provider", "model", "type"]
)

llm_request_duration = Histogram(
    "llm_request_duration_seconds",
    "LLM request duration",
    ["provider", "model"]
)

# Queue metrics
queue_size = Gauge(
    "queue_size",
    "Queue size",
    ["queue_name"]
)

# Database metrics
db_query_duration = Histogram(
    "db_query_duration_seconds",
    "Database query duration",
    ["operation"]
)
```

## Grafana Dashboard (JSON)

```json
{
  "dashboard": {
    "title": "AgentOps Overview",
    "panels": [
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "sum(rate(http_requests_total[5m])) by (endpoint)",
            "legendFormat": "{{endpoint}}"
          }
        ]
      },
      {
        "title": "Active Agents",
        "type": "stat",
        "targets": [
          {
            "expr": "sum(active_agents)"
          }
        ]
      },
      {
        "title": "Agent Tasks (24h)",
        "type": "stat",
        "targets": [
          {
            "expr": "sum(increase(agent_tasks_total[24h]))"
          }
        ]
      },
      {
        "title": "Task Success Rate",
        "type": "gauge",
        "targets": [
          {
            "expr": "sum(rate(agent_tasks_total{status='completed'}[1h])) / sum(rate(agent_tasks_total[1h])) * 100"
          }
        ]
      },
      {
        "title": "LLM Token Usage",
        "type": "graph",
        "targets": [
          {
            "expr": "sum(rate(llm_tokens_total[5m])) by (provider, type)",
            "legendFormat": "{{provider}} - {{type}}"
          }
        ]
      },
      {
        "title": "Queue Depth",
        "type": "graph",
        "targets": [
          {
            "expr": "queue_size",
            "legendFormat": "{{queue_name}}"
          }
        ]
      }
    ]
  }
}
```

## Alert Rules

```yaml
# k8s/monitoring/alerts.yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: agentops-alerts
  namespace: monitoring
spec:
  groups:
    - name: agentops
      rules:
        # High error rate
        - alert: HighErrorRate
          expr: |
            sum(rate(http_requests_total{status=~"5.."}[5m]))
            /
            sum(rate(http_requests_total[5m])) > 0.05
          for: 5m
          labels:
            severity: critical
          annotations:
            summary: High error rate detected
            description: Error rate is above 5% for 5 minutes
        
        # Agent task failures
        - alert: AgentTaskFailureRate
          expr: |
            sum(rate(agent_tasks_total{status="failed"}[15m]))
            /
            sum(rate(agent_tasks_total[15m])) > 0.10
          for: 10m
          labels:
            severity: warning
          annotations:
            summary: High agent task failure rate
            description: Agent task failure rate is above 10%
        
        # Queue backlog
        - alert: QueueBacklog
          expr: queue_size{queue_name="agent_tasks"} > 100
          for: 15m
          labels:
            severity: warning
          annotations:
            summary: Large queue backlog
            description: Agent task queue has more than 100 pending tasks
        
        # High latency
        - alert: HighLatency
          expr: |
            histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 2
          for: 10m
          labels:
            severity: warning
          annotations:
            summary: High API latency
            description: 95th percentile latency is above 2 seconds
        
        # Pod restarts
        - alert: PodRestarts
          expr: |
            increase(kube_pod_container_status_restarts_total{namespace="agentops"}[1h]) > 3
          for: 5m
          labels:
            severity: warning
          annotations:
            summary: Pod restarting frequently
            description: Pod {{ $labels.pod }} has restarted more than 3 times in the last hour
        
        # Database connection issues
        - alert: DatabaseConnectionPoolExhausted
          expr: |
            pg_stat_activity_count{datname="agentops"} / pg_settings_max_connections > 0.9
          for: 5m
          labels:
            severity: critical
          annotations:
            summary: Database connection pool nearly exhausted
            description: Database connections are at 90% capacity
```

---

# 9. Logging & Tracing

## Structured Logging Configuration

```python
# src/core/logging.py
import structlog
import logging
import sys
from typing import Any

from src.config.settings import get_settings

settings = get_settings()


def setup_logging() -> None:
    """Configure structured logging."""
    
    # Shared processors
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
    ]
    
    if settings.environment == "development":
        # Pretty console output for development
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(colors=True)
        ]
    else:
        # JSON output for production
        processors = shared_processors + [
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer()
        ]
    
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.log_level.upper()),
    )


# Middleware for request context
class LoggingMiddleware:
    """Add request context to logs."""
    
    async def __call__(self, request, call_next):
        import uuid
        
        # Generate request ID
        request_id = str(uuid.uuid4())
        
        # Bind context
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            user_agent=request.headers.get("user-agent"),
        )
        
        # Add to response headers
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        
        return response
```

## OpenTelemetry Tracing

```python
# src/core/tracing.py
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor

from src.config.settings import get_settings

settings = get_settings()


def setup_tracing(app):
    """Configure OpenTelemetry tracing."""
    
    # Create tracer provider
    provider = TracerProvider()
    
    # OTLP exporter (to Tempo/Jaeger)
    if settings.otlp_endpoint:
        exporter = OTLPSpanExporter(endpoint=settings.otlp_endpoint)
        provider.add_span_processor(BatchSpanProcessor(exporter))
    
    trace.set_tracer_provider(provider)
    
    # Instrument libraries
    FastAPIInstrumentor.instrument_app(app)
    HTTPXClientInstrumentor().instrument()
    SQLAlchemyInstrumentor().instrument()
    RedisInstrumentor().instrument()


# Custom tracer for agent operations
tracer = trace.get_tracer("agentops.agents")


async def trace_agent_execution(agent_id: str, task_id: str):
    """Context manager for tracing agent execution."""
    with tracer.start_as_current_span(
        "agent_execution",
        attributes={
            "agent.id": agent_id,
            "task.id": task_id,
        }
    ) as span:
        yield span


async def trace_tool_call(tool_name: str, arguments: dict):
    """Context manager for tracing tool calls."""
    with tracer.start_as_current_span(
        f"tool_call.{tool_name}",
        attributes={
            "tool.name": tool_name,
            "tool.arguments": str(arguments),
        }
    ) as span:
        yield span
```

---

# 10. Scaling Strategies

## Scaling Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        SCALING STRATEGIES                                    │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                        HORIZONTAL POD AUTOSCALING                            │
│                                                                             │
│   Component        │ Min │ Max │ Metric              │ Target              │
│   ─────────────────┼─────┼─────┼─────────────────────┼───────────────────  │
│   Backend API      │  3  │  10 │ CPU Utilization     │ 70%                 │
│   Workers          │  2  │  20 │ Queue Length        │ 100 tasks/pod       │
│   Agent Runtime    │  5  │  50 │ Pending Tasks       │ 5 tasks/pod         │
│   WebSocket        │  2  │  5  │ Connection Count    │ 1000 conn/pod       │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                        CLUSTER AUTOSCALING                                   │
│                                                                             │
│   Node Group        │ Min │ Max │ Instance Type       │ Purpose             │
│   ─────────────────┼─────┼─────┼─────────────────────┼───────────────────  │
│   General          │  2  │  10 │ t3.large            │ API, Workers        │
│   AI Compute       │  2  │  20 │ m5.xlarge           │ Agent Runtime       │
│   Spot             │  0  │  10 │ m5.large (spot)     │ Burst capacity      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                        DATABASE SCALING                                      │
│                                                                             │
│   PostgreSQL:                                                               │
│   - Primary: r6g.xlarge (4 vCPU, 32GB)                                     │
│   - Read Replicas: 2x r6g.large (auto-scaling)                             │
│   - Connection Pooling: PgBouncer (max 1000 connections)                   │
│                                                                             │
│   Redis:                                                                    │
│   - Cluster Mode: 3 shards                                                  │
│   - Each shard: 1 primary + 1 replica                                      │
│   - Memory: 13GB per node                                                   │
│                                                                             │
│   Qdrant:                                                                   │
│   - 3 nodes with replication factor 2                                       │
│   - Sharding by collection                                                  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## KEDA Scaling (Event-Driven)

```yaml
# k8s/scaling/keda.yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: worker-scaledobject
  namespace: agentops
spec:
  scaleTargetRef:
    name: worker
  pollingInterval: 15
  cooldownPeriod: 300
  minReplicaCount: 2
  maxReplicaCount: 20
  triggers:
    - type: redis
      metadata:
        address: redis:6379
        listName: arq:queue
        listLength: "100"
        
---
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: agent-runtime-scaledobject
  namespace: agentops
spec:
  scaleTargetRef:
    name: agent-runtime
  pollingInterval: 10
  cooldownPeriod: 120
  minReplicaCount: 5
  maxReplicaCount: 50
  triggers:
    - type: redis
      metadata:
        address: redis:6379
        listName: agent:pending_tasks
        listLength: "5"
```

---

# 11. Security Hardening

## Security Checklist

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        SECURITY MEASURES                                     │
└─────────────────────────────────────────────────────────────────────────────┘

✅ Network Security
   ├── VPC with private subnets
   ├── Security groups (least privilege)
   ├── Network policies in Kubernetes
   └── WAF on ALB/Cloudflare

✅ Container Security
   ├── Non-root containers
   ├── Read-only file systems
   ├── No privileged containers
   ├── Resource limits
   └── Image scanning (Trivy)

✅ Secrets Management
   ├── AWS Secrets Manager
   ├── External Secrets Operator
   ├── Encrypted at rest
   └── Rotation policies

✅ Authentication & Authorization
   ├── JWT with short expiry
   ├── Refresh token rotation
   ├── RBAC in Kubernetes
   └── API rate limiting

✅ Data Protection
   ├── TLS everywhere (TLS 1.3)
   ├── Encryption at rest (AES-256)
   ├── Database encryption
   └── S3 bucket policies

✅ Audit & Compliance
   ├── CloudTrail enabled
   ├── Kubernetes audit logs
   ├── Application audit logs
   └── GDPR compliance
```

## Network Policy

```yaml
# k8s/security/network-policy.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: backend-policy
  namespace: agentops
spec:
  podSelector:
    matchLabels:
      app: backend
  policyTypes:
    - Ingress
    - Egress
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              name: ingress-nginx
      ports:
        - protocol: TCP
          port: 8000
  egress:
    - to:
        - podSelector:
            matchLabels:
              app: postgres
      ports:
        - protocol: TCP
          port: 5432
    - to:
        - podSelector:
            matchLabels:
              app: redis
      ports:
        - protocol: TCP
          port: 6379
    - to:
        - namespaceSelector: {}
          podSelector:
            matchLabels:
              k8s-app: kube-dns
      ports:
        - protocol: UDP
          port: 53
    # Allow outbound to internet (for external APIs)
    - to:
        - ipBlock:
            cidr: 0.0.0.0/0
            except:
              - 10.0.0.0/8
              - 172.16.0.0/12
              - 192.168.0.0/16
      ports:
        - protocol: TCP
          port: 443
```

## Pod Security Policy

```yaml
# k8s/security/pod-security.yaml
apiVersion: policy/v1beta1
kind: PodSecurityPolicy
metadata:
  name: agentops-restricted
spec:
  privileged: false
  allowPrivilegeEscalation: false
  requiredDropCapabilities:
    - ALL
  volumes:
    - 'configMap'
    - 'emptyDir'
    - 'projected'
    - 'secret'
    - 'downwardAPI'
    - 'persistentVolumeClaim'
  hostNetwork: false
  hostIPC: false
  hostPID: false
  runAsUser:
    rule: 'MustRunAsNonRoot'
  seLinux:
    rule: 'RunAsAny'
  fsGroup:
    rule: 'RunAsAny'
  readOnlyRootFilesystem: true
```

---

# 12. Disaster Recovery

## Backup Strategy

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        BACKUP & RECOVERY                                     │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│  Component        │ Backup Method      │ Frequency │ Retention │ RTO/RPO   │
│  ─────────────────┼────────────────────┼───────────┼───────────┼─────────  │
│  PostgreSQL       │ RDS Snapshots      │ Daily     │ 30 days   │ 1h / 24h  │
│  PostgreSQL       │ Point-in-time      │ Continuous│ 7 days    │ 5m / 5m   │
│  Redis            │ ElastiCache Backup │ Daily     │ 7 days    │ 1h / 24h  │
│  Qdrant           │ S3 Snapshots       │ Daily     │ 14 days   │ 2h / 24h  │
│  S3 Documents     │ Cross-region       │ Continuous│ Forever   │ 0 / 0     │
│  Kubernetes       │ Velero             │ Daily     │ 30 days   │ 1h / 24h  │
│  Secrets          │ AWS Secrets Manager│ Versioned │ Forever   │ 0 / 0     │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Velero Backup Configuration

```yaml
# k8s/backup/velero-schedule.yaml
apiVersion: velero.io/v1
kind: Schedule
metadata:
  name: daily-backup
  namespace: velero
spec:
  schedule: "0 2 * * *"  # 2 AM daily
  template:
    includedNamespaces:
      - agentops
    excludedResources:
      - events
      - pods
    storageLocation: aws-s3
    volumeSnapshotLocations:
      - aws-ebs
    ttl: 720h  # 30 days
```

## Disaster Recovery Procedure

```markdown
# Disaster Recovery Runbook

## Scenario 1: Database Failure

1. Assess the situation
   - Check RDS console for status
   - Check CloudWatch for metrics

2. Failover to replica (automatic for Multi-AZ)
   - If not automatic: `aws rds failover-db-cluster --db-cluster-identifier agentops-prod`

3. Verify application connectivity
   - Check backend logs
   - Test API health endpoint

4. Post-incident
   - Document timeline
   - Review and improve

## Scenario 2: Complete Region Failure

1. Activate DR region
   - Update DNS to point to DR region
   - Promote RDS read replica in DR region

2. Restore from backups
   - Restore Kubernetes resources with Velero
   - Verify data integrity

3. Validate services
   - Run smoke tests
   - Monitor error rates

4. Communicate
   - Update status page
   - Notify customers
```

---

# 13. Environment Management

## Environment Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        ENVIRONMENTS                                          │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│  Environment │ Purpose              │ Infra         │ Data        │ Access  │
│  ────────────┼──────────────────────┼───────────────┼─────────────┼───────  │
│  Local       │ Development          │ Docker Compose│ Seed data   │ Dev     │
│  Dev         │ Feature testing      │ Shared K8s    │ Synthetic   │ Dev     │
│  Staging     │ Pre-prod validation  │ Dedicated K8s │ Prod copy   │ Team    │
│  Production  │ Live                 │ Dedicated K8s │ Real        │ Limited │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Environment Configuration

```yaml
# config/environments/production.yaml
environment: production
log_level: INFO
debug: false

api:
  host: api.agentops.io
  cors_origins:
    - https://agentops.io
    - https://app.agentops.io

database:
  pool_size: 20
  max_overflow: 10
  echo: false

redis:
  cluster_mode: true
  
agents:
  max_concurrent: 50
  timeout: 3600
  
rate_limits:
  requests_per_minute: 100
  burst_size: 200
  
features:
  avatar_interface: true
  advanced_analytics: true
```

```yaml
# config/environments/staging.yaml
environment: staging
log_level: DEBUG
debug: true

api:
  host: api.staging.agentops.io
  cors_origins:
    - https://staging.agentops.io
    - http://localhost:3000

database:
  pool_size: 10
  max_overflow: 5
  echo: false

redis:
  cluster_mode: false
  
agents:
  max_concurrent: 10
  timeout: 1800
  
rate_limits:
  requests_per_minute: 200
  burst_size: 400
  
features:
  avatar_interface: true
  advanced_analytics: true
```

---

# Summary

## Infrastructure Components

| Component | Service | Purpose |
|-----------|---------|---------|
| **Compute** | AWS EKS | Kubernetes cluster |
| **Database** | AWS RDS PostgreSQL | Primary data store |
| **Cache** | AWS ElastiCache Redis | Caching, queues |
| **Vector DB** | Qdrant (self-hosted) | RAG, embeddings |
| **Storage** | AWS S3 | File storage |
| **CDN** | Cloudflare | Edge caching, DDoS |
| **DNS** | Cloudflare/Route53 | DNS management |
| **Secrets** | AWS Secrets Manager | Secret storage |
| **Monitoring** | Prometheus + Grafana | Metrics |
| **Logging** | Loki | Log aggregation |
| **Tracing** | Tempo | Distributed tracing |

## Deployment Pipeline

```
┌────────┐    ┌────────┐    ┌────────┐    ┌─────────┐    ┌────────────┐
│  Push  │ -> │  Lint  │ -> │  Test  │ -> │  Build  │ -> │  Deploy    │
│  Code  │    │  Check │    │  Suite │    │  Images │    │  (K8s)     │
└────────┘    └────────┘    └────────┘    └─────────┘    └────────────┘
                                                              │
                                          ┌──────────────────┼──────────────────┐
                                          │                  │                  │
                                          ▼                  ▼                  ▼
                                    ┌──────────┐      ┌──────────┐      ┌──────────┐
                                    │   Dev    │      │ Staging  │      │   Prod   │
                                    │  (auto)  │      │  (auto)  │      │ (manual) │
                                    └──────────┘      └──────────┘      └──────────┘
```

## Key Files Created

```
├── docker/
│   ├── backend/Dockerfile
│   ├── worker/Dockerfile
│   ├── agent/Dockerfile
│   └── frontend/Dockerfile
├── docker-compose.yml
├── docker-compose.dev.yml
├── k8s/
│   ├── base/namespace.yaml
│   ├── backend/deployment.yaml
│   ├── worker/deployment.yaml
│   ├── agent/deployment.yaml
│   └── ingress/ingress.yaml
├── terraform/
│   ├── main.tf
│   ├── monitoring.tf
│   └── secrets.tf
├── .github/workflows/
│   ├── ci-cd.yml
│   └── migrations.yml
└── alembic/
    └── env.py
```

---

*Complete deployment infrastructure ready for production!*
