# Multi-Agentic Company Platform
## Technical Architecture Document

> **Purpose**: This document explains the complete technical architecture - all components, how they communicate, and what each one does.

---

# Table of Contents

1. [System Overview](#1-system-overview)
2. [Architecture Diagram](#2-architecture-diagram)
3. [Component Breakdown](#3-component-breakdown)
4. [Communication Patterns](#4-communication-patterns)
5. [Data Flow](#5-data-flow)
6. [Technology Stack](#6-technology-stack)
7. [Component Details](#7-component-details)
8. [Security Architecture](#8-security-architecture)
9. [Scalability Considerations](#9-scalability-considerations)
10. [Development & Deployment](#10-development--deployment)

---

# 1. System Overview

## High-Level Architecture

The platform is built as a **microservices architecture** with the following major layers:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                                                                             │
│                           PRESENTATION LAYER                                │
│                    (What users see and interact with)                       │
│                                                                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│                              API LAYER                                      │
│                  (Gateway between frontend and backend)                     │
│                                                                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│                           SERVICE LAYER                                     │
│              (Business logic, agent orchestration, integrations)            │
│                                                                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│                         AGENT RUNTIME LAYER                                 │
│              (Where AI agents actually execute and think)                   │
│                                                                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│                             DATA LAYER                                      │
│                (Databases, caches, file storage, vectors)                   │
│                                                                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│                         INFRASTRUCTURE LAYER                                │
│              (Containers, orchestration, monitoring, logging)               │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Core Components Summary

| # | Component | Purpose | Technology |
|---|-----------|---------|------------|
| 1 | **Web Frontend** | User interface | Next.js 14 |
| 2 | **API Gateway** | Request routing, auth, rate limiting | FastAPI / Kong |
| 3 | **Auth Service** | Authentication & authorization | Clerk / Custom |
| 4 | **Core API Service** | Main business logic | FastAPI (Python) |
| 5 | **Agent Orchestrator** | Manages agent lifecycle | Custom (Python) |
| 6 | **Agent Runtime** | Executes agent logic | LangGraph |
| 7 | **Task Queue** | Async task processing | Redis Queue / Celery |
| 8 | **Event Bus** | Inter-service communication | Redis Pub/Sub / Kafka |
| 9 | **Integration Service** | External API connections | FastAPI (Python) |
| 10 | **Knowledge Service** | RAG & document management | FastAPI + Qdrant |
| 11 | **Notification Service** | Alerts & notifications | FastAPI |
| 12 | **Scheduler Service** | Cron jobs & scheduling | APScheduler / Celery Beat |
| 13 | **Webhook Service** | Receive external events | FastAPI |
| 14 | **Analytics Service** | Metrics & reporting | FastAPI + ClickHouse |
| 15 | **File Service** | File upload/storage | FastAPI + S3 |
| 16 | **Primary Database** | Core data storage | PostgreSQL |
| 17 | **Cache Layer** | Fast data access | Redis |
| 18 | **Vector Database** | Embeddings for RAG | Qdrant |
| 19 | **Object Storage** | Files & documents | S3 / MinIO |

---

# 2. Architecture Diagram

## Complete System Architecture

```
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│                                    CLIENTS                                                │
│                                                                                          │
│    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐        │
│    │   Web App    │    │  Mobile App  │    │   CLI Tool   │    │  Public API  │        │
│    │  (Next.js)   │    │(React Native)│    │   (Python)   │    │  (REST/WS)   │        │
│    └──────┬───────┘    └──────┬───────┘    └──────┬───────┘    └──────┬───────┘        │
│           │                   │                   │                   │                │
└───────────┼───────────────────┼───────────────────┼───────────────────┼────────────────┘
            │                   │                   │                   │
            └───────────────────┴───────────────────┴───────────────────┘
                                          │
                                          ↓
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│                                  API GATEWAY                                              │
│                                                                                          │
│    ┌─────────────────────────────────────────────────────────────────────────────────┐  │
│    │                              NGINX / Kong / Traefik                             │  │
│    │                                                                                 │  │
│    │   ┌───────────┐  ┌───────────┐  ┌───────────┐  ┌───────────┐  ┌───────────┐   │  │
│    │   │   Load    │  │   SSL     │  │   Rate    │  │   Auth    │  │  Request  │   │  │
│    │   │ Balancer  │→ │Termination│→ │  Limiter  │→ │  Check    │→ │  Router   │   │  │
│    │   └───────────┘  └───────────┘  └───────────┘  └───────────┘  └───────────┘   │  │
│    └─────────────────────────────────────────────────────────────────────────────────┘  │
│                                                                                          │
└──────────────────────────────────────────────────────────────────────────────────────────┘
                                          │
            ┌─────────────────────────────┼─────────────────────────────┐
            │                             │                             │
            ↓                             ↓                             ↓
┌───────────────────────┐   ┌───────────────────────┐   ┌───────────────────────┐
│    AUTH SERVICE       │   │   REALTIME SERVICE    │   │    CORE API SERVICE   │
│                       │   │                       │   │                       │
│  ┌─────────────────┐  │   │  ┌─────────────────┐  │   │  ┌─────────────────┐  │
│  │  User Auth      │  │   │  │  WebSocket Hub  │  │   │  │  REST API       │  │
│  │  OAuth Flows    │  │   │  │  SSE Streams    │  │   │  │  GraphQL (opt)  │  │
│  │  Session Mgmt   │  │   │  │  Live Updates   │  │   │  │  Business Logic │  │
│  │  Token Refresh  │  │   │  │  Notifications  │  │   │  │  Validation     │  │
│  └─────────────────┘  │   │  └─────────────────┘  │   │  └─────────────────┘  │
│                       │   │                       │   │                       │
│  Tech: Clerk/Custom   │   │  Tech: FastAPI + WS   │   │  Tech: FastAPI        │
└───────────────────────┘   └───────────────────────┘   └───────────────────────┘
                                          │
                                          ↓
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│                                  SERVICE LAYER                                            │
│                                                                                          │
│  ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│  │                           AGENT ORCHESTRATOR                                        │ │
│  │                                                                                     │ │
│  │   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │ │
│  │   │   Agent     │  │    Task     │  │   State     │  │  Trigger    │              │ │
│  │   │  Registry   │  │   Queue     │  │  Manager    │  │  Handler    │              │ │
│  │   │             │  │             │  │             │  │             │              │ │
│  │   │ - Agent     │  │ - Priority  │  │ - Agent     │  │ - Cron      │              │ │
│  │   │   configs   │  │   queues    │  │   state     │  │ - Events    │              │ │
│  │   │ - Registry  │  │ - Task      │  │ - Memory    │  │ - Webhooks  │              │ │
│  │   │ - Health    │  │   routing   │  │ - Context   │  │ - Manual    │              │ │
│  │   └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘              │ │
│  │                                                                                     │ │
│  └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                          │                                              │
│         ┌────────────────────────────────┼────────────────────────────────┐            │
│         ↓                                ↓                                ↓            │
│  ┌─────────────────┐          ┌─────────────────┐          ┌─────────────────┐        │
│  │  INTEGRATION    │          │   KNOWLEDGE     │          │  NOTIFICATION   │        │
│  │    SERVICE      │          │    SERVICE      │          │    SERVICE      │        │
│  │                 │          │                 │          │                 │        │
│  │ - OAuth Manager │          │ - Doc Indexer   │          │ - Email         │        │
│  │ - API Wrappers  │          │ - RAG Engine    │          │ - Slack         │        │
│  │ - MCP Protocol  │          │ - Vector Search │          │ - Push          │        │
│  │ - Webhooks      │          │ - Embeddings    │          │ - In-App        │        │
│  └─────────────────┘          └─────────────────┘          └─────────────────┘        │
│                                                                                          │
│  ┌─────────────────┐          ┌─────────────────┐          ┌─────────────────┐        │
│  │   SCHEDULER     │          │    WEBHOOK      │          │   ANALYTICS     │        │
│  │    SERVICE      │          │    SERVICE      │          │    SERVICE      │        │
│  │                 │          │                 │          │                 │        │
│  │ - Cron Jobs     │          │ - Receive hooks │          │ - Metrics       │        │
│  │ - Intervals     │          │ - Parse events  │          │ - Reports       │        │
│  │ - One-time      │          │ - Route to      │          │ - Dashboards    │        │
│  │   schedules     │          │   agents        │          │ - Export        │        │
│  └─────────────────┘          └─────────────────┘          └─────────────────┘        │
│                                                                                          │
└──────────────────────────────────────────────────────────────────────────────────────────┘
                                          │
                                          ↓
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│                              AGENT RUNTIME LAYER                                          │
│                                                                                          │
│  ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│  │                              LANGGRAPH RUNTIME                                       │ │
│  │                                                                                     │ │
│  │   ┌─────────────────────────────────────────────────────────────────────────────┐  │ │
│  │   │                         AGENT EXECUTOR POOL                                  │  │ │
│  │   │                                                                              │  │ │
│  │   │   ┌───────────┐  ┌───────────┐  ┌───────────┐  ┌───────────┐              │  │ │
│  │   │   │  Agent    │  │  Agent    │  │  Agent    │  │  Agent    │              │  │ │
│  │   │   │ Instance  │  │ Instance  │  │ Instance  │  │ Instance  │   ...        │  │ │
│  │   │   │    1      │  │    2      │  │    3      │  │    4      │              │  │ │
│  │   │   └─────┬─────┘  └─────┬─────┘  └─────┬─────┘  └─────┬─────┘              │  │ │
│  │   │         │              │              │              │                     │  │ │
│  │   └─────────┼──────────────┼──────────────┼──────────────┼─────────────────────┘  │ │
│  │             │              │              │              │                        │ │
│  │             └──────────────┴──────────────┴──────────────┘                        │ │
│  │                                    │                                              │ │
│  │                                    ↓                                              │ │
│  │   ┌─────────────────────────────────────────────────────────────────────────────┐│ │
│  │   │                           TOOL EXECUTOR                                      ││ │
│  │   │                                                                              ││ │
│  │   │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐         ││ │
│  │   │  │  GitHub  │ │  Slack   │ │  Email   │ │  Search  │ │  Custom  │         ││ │
│  │   │  │   Tool   │ │   Tool   │ │   Tool   │ │   Tool   │ │   Tools  │         ││ │
│  │   │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘         ││ │
│  │   └─────────────────────────────────────────────────────────────────────────────┘│ │
│  │                                                                                     │ │
│  │   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │ │
│  │   │    LLM      │  │   Memory    │  │  Checkpoint │  │   Human     │              │ │
│  │   │  Provider   │  │   Store     │  │    Store    │  │   Approval  │              │ │
│  │   │             │  │             │  │             │  │   Handler   │              │ │
│  │   │ - OpenAI    │  │ - Short     │  │ - State     │  │             │              │ │
│  │   │ - Anthropic │  │ - Long term │  │ - Recovery  │  │ - Queue     │              │ │
│  │   │ - Local     │  │ - Semantic  │  │ - History   │  │ - Timeout   │              │ │
│  │   └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘              │ │
│  │                                                                                     │ │
│  └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                          │
└──────────────────────────────────────────────────────────────────────────────────────────┘
                                          │
                                          ↓
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│                                    DATA LAYER                                             │
│                                                                                          │
│   ┌────────────────┐  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐       │
│   │   PostgreSQL   │  │     Redis      │  │     Qdrant     │  │    S3/MinIO    │       │
│   │                │  │                │  │                │  │                │       │
│   │  ┌──────────┐  │  │  ┌──────────┐  │  │  ┌──────────┐  │  │  ┌──────────┐  │       │
│   │  │  Users   │  │  │  │  Cache   │  │  │  │ Document │  │  │  │  Files   │  │       │
│   │  │  Orgs    │  │  │  │  Layer   │  │  │  │ Vectors  │  │  │  │  Docs    │  │       │
│   │  │  Agents  │  │  │  └──────────┘  │  │  └──────────┘  │  │  │  Media   │  │       │
│   │  │  Tasks   │  │  │                │  │                │  │  └──────────┘  │       │
│   │  │  Products│  │  │  ┌──────────┐  │  │  ┌──────────┐  │  │                │       │
│   │  │  Logs    │  │  │  │  Pub/Sub │  │  │  │ Knowledge│  │  │                │       │
│   │  └──────────┘  │  │  │  Events  │  │  │  │  Graph   │  │  │                │       │
│   │                │  │  └──────────┘  │  │  └──────────┘  │  │                │       │
│   │  ┌──────────┐  │  │                │  │                │  │                │       │
│   │  │ Approvals│  │  │  ┌──────────┐  │  │                │  │                │       │
│   │  │ Schedules│  │  │  │  Task    │  │  │                │  │                │       │
│   │  │ Webhooks │  │  │  │  Queue   │  │  │                │  │                │       │
│   │  └──────────┘  │  │  └──────────┘  │  │                │  │                │       │
│   │                │  │                │  │                │  │                │       │
│   └────────────────┘  └────────────────┘  └────────────────┘  └────────────────┘       │
│                                                                                          │
│   ┌────────────────┐                                                                    │
│   │   ClickHouse   │  (Optional - for high-volume analytics)                           │
│   │                │                                                                    │
│   │  Analytics     │                                                                    │
│   │  Time-series   │                                                                    │
│   │  Metrics       │                                                                    │
│   └────────────────┘                                                                    │
│                                                                                          │
└──────────────────────────────────────────────────────────────────────────────────────────┘
                                          │
                                          ↓
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│                              INFRASTRUCTURE LAYER                                         │
│                                                                                          │
│   ┌────────────────┐  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐       │
│   │    Docker      │  │   Kubernetes   │  │   Terraform    │  │   Prometheus   │       │
│   │   Containers   │  │   (Optional)   │  │   (IaC)        │  │   + Grafana    │       │
│   └────────────────┘  └────────────────┘  └────────────────┘  └────────────────┘       │
│                                                                                          │
│   ┌────────────────┐  ┌────────────────┐  ┌────────────────┐                           │
│   │    GitHub      │  │   Sentry       │  │   ELK Stack    │                           │
│   │    Actions     │  │   (Errors)     │  │   (Logging)    │                           │
│   └────────────────┘  └────────────────┘  └────────────────┘                           │
│                                                                                          │
└──────────────────────────────────────────────────────────────────────────────────────────┘
```

---

# 3. Component Breakdown

## 3.1 Presentation Layer

### Web Frontend (Next.js 14)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           WEB FRONTEND                                       │
│                                                                             │
│   Framework: Next.js 14 (App Router)                                        │
│   Language: TypeScript                                                       │
│   Styling: Tailwind CSS + shadcn/ui                                         │
│   State: Zustand + React Query (TanStack Query)                             │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         PAGES / ROUTES                               │  │
│   │                                                                      │  │
│   │   /                     → Landing page                               │  │
│   │   /login                → Authentication                             │  │
│   │   /dashboard            → Main dashboard                             │  │
│   │   /agents               → Agent management                           │  │
│   │   /agents/[id]          → Single agent view                          │  │
│   │   /agents/create        → Create new agent                           │  │
│   │   /tasks                → Task management                            │  │
│   │   /approvals            → Approval queue                             │  │
│   │   /products             → Product management                         │  │
│   │   /knowledge            → Knowledge base                             │  │
│   │   /integrations         → Connected services                         │  │
│   │   /analytics            → Reports & metrics                          │  │
│   │   /settings             → User/org settings                          │  │
│   │   /workspace            → Notes, boards, docs                        │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         KEY FEATURES                                 │  │
│   │                                                                      │  │
│   │   - Server-side rendering for SEO and performance                    │  │
│   │   - Real-time updates via WebSocket connection                       │  │
│   │   - Optimistic UI updates                                            │  │
│   │   - Responsive design (mobile-friendly)                              │  │
│   │   - Dark mode support                                                │  │
│   │   - Keyboard shortcuts                                               │  │
│   │   - Drag-and-drop interfaces                                         │  │
│   │   - Rich text editors (for knowledge base)                           │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                      COMPONENT STRUCTURE                             │  │
│   │                                                                      │  │
│   │   /components                                                        │  │
│   │   ├── /ui              → Base UI components (shadcn)                │  │
│   │   ├── /agents          → Agent-related components                   │  │
│   │   ├── /tasks           → Task components                            │  │
│   │   ├── /dashboard       → Dashboard widgets                          │  │
│   │   ├── /knowledge       → KB components                              │  │
│   │   ├── /workspace       → Notes, boards                              │  │
│   │   └── /layout          → Layout components                          │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Communicates With**:
- API Gateway (REST/GraphQL calls)
- Realtime Service (WebSocket)

---

## 3.2 API Layer

### API Gateway

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              API GATEWAY                                     │
│                                                                             │
│   Purpose: Single entry point for all API requests                          │
│   Technology: NGINX / Kong / Traefik / Custom FastAPI                       │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         RESPONSIBILITIES                             │  │
│   │                                                                      │  │
│   │   1. LOAD BALANCING                                                  │  │
│   │      - Distribute requests across service instances                  │  │
│   │      - Health checks                                                 │  │
│   │      - Failover handling                                             │  │
│   │                                                                      │  │
│   │   2. SSL/TLS TERMINATION                                             │  │
│   │      - Handle HTTPS                                                  │  │
│   │      - Certificate management                                        │  │
│   │                                                                      │  │
│   │   3. RATE LIMITING                                                   │  │
│   │      - Per-user limits                                               │  │
│   │      - Per-endpoint limits                                           │  │
│   │      - Burst handling                                                │  │
│   │                                                                      │  │
│   │   4. AUTHENTICATION                                                  │  │
│   │      - JWT validation                                                │  │
│   │      - API key verification                                          │  │
│   │      - Session checking                                              │  │
│   │                                                                      │  │
│   │   5. REQUEST ROUTING                                                 │  │
│   │      - Route to appropriate service                                  │  │
│   │      - Path-based routing                                            │  │
│   │      - Header-based routing                                          │  │
│   │                                                                      │  │
│   │   6. CACHING                                                         │  │
│   │      - Response caching                                              │  │
│   │      - Cache invalidation                                            │  │
│   │                                                                      │  │
│   │   7. LOGGING & MONITORING                                            │  │
│   │      - Request logging                                               │  │
│   │      - Metrics collection                                            │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         ROUTE MAPPINGS                               │  │
│   │                                                                      │  │
│   │   /api/v1/auth/*        →  Auth Service                             │  │
│   │   /api/v1/users/*       →  Core API Service                         │  │
│   │   /api/v1/agents/*      →  Core API Service → Agent Orchestrator    │  │
│   │   /api/v1/tasks/*       →  Core API Service → Agent Orchestrator    │  │
│   │   /api/v1/products/*    →  Core API Service                         │  │
│   │   /api/v1/knowledge/*   →  Knowledge Service                        │  │
│   │   /api/v1/integrations/*→  Integration Service                      │  │
│   │   /api/v1/analytics/*   →  Analytics Service                        │  │
│   │   /api/v1/webhooks/*    →  Webhook Service                          │  │
│   │   /ws/*                 →  Realtime Service                         │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Communicates With**:
- All backend services (routes requests)
- Auth Service (validates tokens)

---

## 3.3 Service Layer

### Auth Service

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              AUTH SERVICE                                    │
│                                                                             │
│   Purpose: Handle all authentication and authorization                       │
│   Technology: Clerk (hosted) OR Custom FastAPI + JWT                        │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         RESPONSIBILITIES                             │  │
│   │                                                                      │  │
│   │   AUTHENTICATION:                                                    │  │
│   │   ├── Email/Password login                                          │  │
│   │   ├── OAuth providers (Google, GitHub, etc.)                        │  │
│   │   ├── Magic link login                                              │  │
│   │   ├── MFA/2FA support                                               │  │
│   │   ├── Session management                                            │  │
│   │   └── Token refresh                                                 │  │
│   │                                                                      │  │
│   │   AUTHORIZATION:                                                     │  │
│   │   ├── Role-based access control (RBAC)                              │  │
│   │   ├── Permission checking                                           │  │
│   │   ├── Resource-level permissions                                    │  │
│   │   └── API key management                                            │  │
│   │                                                                      │  │
│   │   USER MANAGEMENT:                                                   │  │
│   │   ├── User CRUD operations                                          │  │
│   │   ├── Organization management                                       │  │
│   │   ├── Team/workspace management                                     │  │
│   │   └── Invitation system                                             │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         DATA MODELS                                  │  │
│   │                                                                      │  │
│   │   User {                                                             │  │
│   │     id, email, name, avatar,                                        │  │
│   │     created_at, last_login,                                         │  │
│   │     organizations[], settings                                       │  │
│   │   }                                                                  │  │
│   │                                                                      │  │
│   │   Organization {                                                     │  │
│   │     id, name, slug, plan,                                           │  │
│   │     owner_id, members[], settings                                   │  │
│   │   }                                                                  │  │
│   │                                                                      │  │
│   │   Membership {                                                       │  │
│   │     user_id, org_id, role,                                          │  │
│   │     permissions[], joined_at                                        │  │
│   │   }                                                                  │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Communicates With**:
- PostgreSQL (user data)
- Redis (sessions, tokens)
- Core API Service (user context)

---

### Core API Service

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           CORE API SERVICE                                   │
│                                                                             │
│   Purpose: Main business logic and CRUD operations                          │
│   Technology: FastAPI (Python)                                              │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         API ENDPOINTS                                │  │
│   │                                                                      │  │
│   │   AGENTS:                                                            │  │
│   │   ├── GET    /agents              - List all agents                 │  │
│   │   ├── POST   /agents              - Create agent                    │  │
│   │   ├── GET    /agents/{id}         - Get agent details               │  │
│   │   ├── PUT    /agents/{id}         - Update agent                    │  │
│   │   ├── DELETE /agents/{id}         - Delete agent                    │  │
│   │   ├── POST   /agents/{id}/start   - Start agent                     │  │
│   │   ├── POST   /agents/{id}/stop    - Stop agent                      │  │
│   │   └── GET    /agents/{id}/logs    - Get agent logs                  │  │
│   │                                                                      │  │
│   │   TASKS:                                                             │  │
│   │   ├── GET    /tasks               - List tasks                      │  │
│   │   ├── POST   /tasks               - Create task                     │  │
│   │   ├── GET    /tasks/{id}          - Get task details                │  │
│   │   ├── PUT    /tasks/{id}          - Update task                     │  │
│   │   ├── DELETE /tasks/{id}          - Cancel task                     │  │
│   │   └── POST   /tasks/{id}/approve  - Approve task                    │  │
│   │                                                                      │  │
│   │   PRODUCTS:                                                          │  │
│   │   ├── GET    /products            - List products                   │  │
│   │   ├── POST   /products            - Create product                  │  │
│   │   ├── GET    /products/{id}       - Get product                     │  │
│   │   ├── PUT    /products/{id}       - Update product                  │  │
│   │   └── DELETE /products/{id}       - Delete product                  │  │
│   │                                                                      │  │
│   │   APPROVALS:                                                         │  │
│   │   ├── GET    /approvals           - List pending approvals          │  │
│   │   ├── POST   /approvals/{id}/approve - Approve item                 │  │
│   │   ├── POST   /approvals/{id}/reject  - Reject item                  │  │
│   │   └── POST   /approvals/{id}/feedback - Provide feedback            │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         RESPONSIBILITIES                             │  │
│   │                                                                      │  │
│   │   - Input validation (Pydantic models)                               │  │
│   │   - Business logic execution                                         │  │
│   │   - Database operations (SQLAlchemy ORM)                             │  │
│   │   - Delegating to other services                                     │  │
│   │   - Response formatting                                              │  │
│   │   - Error handling                                                   │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Communicates With**:
- PostgreSQL (data storage)
- Redis (caching)
- Agent Orchestrator (agent operations)
- Event Bus (publishing events)
- Other services as needed

---

### Agent Orchestrator

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          AGENT ORCHESTRATOR                                  │
│                                                                             │
│   Purpose: Manage agent lifecycle, task routing, and coordination           │
│   Technology: Custom Python service                                         │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         SUB-COMPONENTS                               │  │
│   │                                                                      │  │
│   │   ┌───────────────────────────────────────────────────────────────┐ │  │
│   │   │                    AGENT REGISTRY                              │ │  │
│   │   │                                                                │ │  │
│   │   │   - Stores all agent configurations                           │ │  │
│   │   │   - Agent metadata (name, type, status)                       │ │  │
│   │   │   - Agent capabilities and tools                              │ │  │
│   │   │   - Agent permissions                                         │ │  │
│   │   │   - Health status tracking                                    │ │  │
│   │   │                                                                │ │  │
│   │   │   Methods:                                                     │ │  │
│   │   │   - register_agent(config) → agent_id                         │ │  │
│   │   │   - get_agent(agent_id) → AgentConfig                         │ │  │
│   │   │   - update_agent(agent_id, config)                            │ │  │
│   │   │   - list_agents(filters) → List[AgentConfig]                  │ │  │
│   │   │   - get_agent_status(agent_id) → Status                       │ │  │
│   │   │                                                                │ │  │
│   │   └───────────────────────────────────────────────────────────────┘ │  │
│   │                                                                      │  │
│   │   ┌───────────────────────────────────────────────────────────────┐ │  │
│   │   │                    TASK QUEUE                                  │ │  │
│   │   │                                                                │ │  │
│   │   │   - Priority-based task queuing                               │ │  │
│   │   │   - Task routing to appropriate agents                        │ │  │
│   │   │   - Queue management per agent                                │ │  │
│   │   │   - Retry logic for failed tasks                              │ │  │
│   │   │   - Dead letter queue for unprocessable tasks                 │ │  │
│   │   │                                                                │ │  │
│   │   │   Methods:                                                     │ │  │
│   │   │   - enqueue_task(task, agent_id, priority) → task_id          │ │  │
│   │   │   - dequeue_task(agent_id) → Task                             │ │  │
│   │   │   - get_queue_status(agent_id) → QueueStatus                  │ │  │
│   │   │   - cancel_task(task_id)                                      │ │  │
│   │   │   - retry_task(task_id)                                       │ │  │
│   │   │                                                                │ │  │
│   │   └───────────────────────────────────────────────────────────────┘ │  │
│   │                                                                      │  │
│   │   ┌───────────────────────────────────────────────────────────────┐ │  │
│   │   │                    STATE MANAGER                               │ │  │
│   │   │                                                                │ │  │
│   │   │   - Agent execution state                                     │ │  │
│   │   │   - Task progress tracking                                    │ │  │
│   │   │   - Checkpoint management (for recovery)                      │ │  │
│   │   │   - Memory/context management                                 │ │  │
│   │   │                                                                │ │  │
│   │   │   Methods:                                                     │ │  │
│   │   │   - save_state(agent_id, state)                               │ │  │
│   │   │   - load_state(agent_id) → State                              │ │  │
│   │   │   - checkpoint(agent_id, task_id, state)                      │ │  │
│   │   │   - restore_from_checkpoint(checkpoint_id) → State            │ │  │
│   │   │                                                                │ │  │
│   │   └───────────────────────────────────────────────────────────────┘ │  │
│   │                                                                      │  │
│   │   ┌───────────────────────────────────────────────────────────────┐ │  │
│   │   │                    TRIGGER HANDLER                             │ │  │
│   │   │                                                                │ │  │
│   │   │   - Process incoming triggers                                 │ │  │
│   │   │   - Route triggers to appropriate agents                      │ │  │
│   │   │   - Handle trigger conditions                                 │ │  │
│   │   │                                                                │ │  │
│   │   │   Trigger Types:                                               │ │  │
│   │   │   - Manual (user-initiated)                                   │ │  │
│   │   │   - Scheduled (cron)                                          │ │  │
│   │   │   - Event (external webhook)                                  │ │  │
│   │   │   - Agent (parent agent delegation)                           │ │  │
│   │   │   - Conditional (metric-based)                                │ │  │
│   │   │                                                                │ │  │
│   │   └───────────────────────────────────────────────────────────────┘ │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    ORCHESTRATION FLOW                                │  │
│   │                                                                      │  │
│   │   1. Receive task (from API, scheduler, webhook, or another agent)  │  │
│   │   2. Identify target agent (explicit or auto-route)                 │  │
│   │   3. Validate agent can handle task (permissions, capabilities)     │  │
│   │   4. Enqueue task with priority                                     │  │
│   │   5. Agent Executor picks up task                                   │  │
│   │   6. Track execution state                                          │  │
│   │   7. Handle completion/failure/approval-needed                      │  │
│   │   8. Emit events for downstream processing                          │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Communicates With**:
- Agent Runtime (dispatches tasks)
- Core API Service (receives commands)
- Event Bus (publishes/subscribes events)
- Redis (task queues, state)
- PostgreSQL (persistent state)

---

### Integration Service

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          INTEGRATION SERVICE                                 │
│                                                                             │
│   Purpose: Manage connections to external services (GitHub, Slack, etc.)    │
│   Technology: FastAPI (Python)                                              │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         SUB-COMPONENTS                               │  │
│   │                                                                      │  │
│   │   ┌───────────────────────────────────────────────────────────────┐ │  │
│   │   │                    OAUTH MANAGER                               │ │  │
│   │   │                                                                │ │  │
│   │   │   - OAuth 2.0 flow handling                                   │ │  │
│   │   │   - Token storage (encrypted)                                 │ │  │
│   │   │   - Token refresh automation                                  │ │  │
│   │   │   - Scope management                                          │ │  │
│   │   │                                                                │ │  │
│   │   └───────────────────────────────────────────────────────────────┘ │  │
│   │                                                                      │  │
│   │   ┌───────────────────────────────────────────────────────────────┐ │  │
│   │   │                    API WRAPPERS                                │ │  │
│   │   │                                                                │ │  │
│   │   │   Standardized interfaces for each integration:               │ │  │
│   │   │                                                                │ │  │
│   │   │   GitHubIntegration:                                          │ │  │
│   │   │   ├── create_pr(repo, title, body, branch)                   │ │  │
│   │   │   ├── get_issues(repo, filters)                              │ │  │
│   │   │   ├── comment_on_pr(repo, pr_number, comment)                │ │  │
│   │   │   └── ...                                                     │ │  │
│   │   │                                                                │ │  │
│   │   │   SlackIntegration:                                           │ │  │
│   │   │   ├── send_message(channel, message)                         │ │  │
│   │   │   ├── create_channel(name)                                   │ │  │
│   │   │   └── ...                                                     │ │  │
│   │   │                                                                │ │  │
│   │   │   (Similar for each integration...)                           │ │  │
│   │   │                                                                │ │  │
│   │   └───────────────────────────────────────────────────────────────┘ │  │
│   │                                                                      │  │
│   │   ┌───────────────────────────────────────────────────────────────┐ │  │
│   │   │                    MCP PROTOCOL                                │ │  │
│   │   │                                                                │ │  │
│   │   │   - Model Context Protocol implementation                     │ │  │
│   │   │   - Tool discovery                                            │ │  │
│   │   │   - Capability negotiation                                    │ │  │
│   │   │   - Secure tool execution                                     │ │  │
│   │   │                                                                │ │  │
│   │   └───────────────────────────────────────────────────────────────┘ │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    SUPPORTED INTEGRATIONS                            │  │
│   │                                                                      │  │
│   │   Development:    GitHub, GitLab, Jira, Linear                      │  │
│   │   DevOps:         AWS, GCP, Vercel, Datadog                         │  │
│   │   Communication:  Slack, Discord, Email                             │  │
│   │   Marketing:      Meta, LinkedIn, Twitter/X, Mailchimp              │  │
│   │   Design:         Canva, Figma                                      │  │
│   │   Analytics:      Google Analytics, Mixpanel                        │  │
│   │   Storage:        Google Drive, Dropbox, S3                         │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Communicates With**:
- External APIs (GitHub, Slack, etc.)
- Agent Runtime (provides tools)
- PostgreSQL (stores credentials)
- Redis (caches responses)

---

### Knowledge Service

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          KNOWLEDGE SERVICE                                   │
│                                                                             │
│   Purpose: Document management, RAG, and knowledge graph                    │
│   Technology: FastAPI + LangChain + Qdrant                                  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         SUB-COMPONENTS                               │  │
│   │                                                                      │  │
│   │   ┌───────────────────────────────────────────────────────────────┐ │  │
│   │   │                    DOCUMENT INDEXER                            │ │  │
│   │   │                                                                │ │  │
│   │   │   - Parse uploaded documents (MD, PDF, DOCX, etc.)            │ │  │
│   │   │   - Chunk documents into semantic units                       │ │  │
│   │   │   - Generate embeddings                                       │ │  │
│   │   │   - Store in vector database                                  │ │  │
│   │   │   - Maintain metadata                                         │ │  │
│   │   │                                                                │ │  │
│   │   │   Flow:                                                        │ │  │
│   │   │   Document → Parse → Chunk → Embed → Store                    │ │  │
│   │   │                                                                │ │  │
│   │   └───────────────────────────────────────────────────────────────┘ │  │
│   │                                                                      │  │
│   │   ┌───────────────────────────────────────────────────────────────┐ │  │
│   │   │                    RAG ENGINE                                  │ │  │
│   │   │                                                                │ │  │
│   │   │   - Receive query from agent                                  │ │  │
│   │   │   - Generate query embedding                                  │ │  │
│   │   │   - Search vector database                                    │ │  │
│   │   │   - Retrieve relevant chunks                                  │ │  │
│   │   │   - Rerank results                                            │ │  │
│   │   │   - Return context to agent                                   │ │  │
│   │   │                                                                │ │  │
│   │   │   Query → Embed → Search → Rerank → Return                    │ │  │
│   │   │                                                                │ │  │
│   │   └───────────────────────────────────────────────────────────────┘ │  │
│   │                                                                      │  │
│   │   ┌───────────────────────────────────────────────────────────────┐ │  │
│   │   │                    KNOWLEDGE GRAPH                             │ │  │
│   │   │                                                                │ │  │
│   │   │   - Entity extraction from documents                          │ │  │
│   │   │   - Relationship mapping                                      │ │  │
│   │   │   - Graph queries                                             │ │  │
│   │   │   - Visual representation                                     │ │  │
│   │   │                                                                │ │  │
│   │   │   Entities: Products, Features, Competitors, People, etc.     │ │  │
│   │   │   Relationships: has_feature, competes_with, works_on, etc.  │ │  │
│   │   │                                                                │ │  │
│   │   └───────────────────────────────────────────────────────────────┘ │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         API ENDPOINTS                                │  │
│   │                                                                      │  │
│   │   POST   /knowledge/documents      - Upload document                │  │
│   │   GET    /knowledge/documents      - List documents                 │  │
│   │   DELETE /knowledge/documents/{id} - Delete document                │  │
│   │   POST   /knowledge/query          - RAG query                      │  │
│   │   GET    /knowledge/graph          - Get knowledge graph            │  │
│   │   POST   /knowledge/reindex        - Reindex all documents          │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Communicates With**:
- Qdrant (vector storage)
- PostgreSQL (metadata)
- S3 (file storage)
- Agent Runtime (provides context)
- OpenAI/Embedding service (generates embeddings)

---

### Scheduler Service

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          SCHEDULER SERVICE                                   │
│                                                                             │
│   Purpose: Manage cron jobs and scheduled agent executions                  │
│   Technology: APScheduler / Celery Beat                                     │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         RESPONSIBILITIES                             │  │
│   │                                                                      │  │
│   │   - Store scheduled job definitions                                  │  │
│   │   - Execute jobs at specified times                                  │  │
│   │   - Handle cron expressions                                          │  │
│   │   - Support one-time, recurring, and interval schedules              │  │
│   │   - Timezone handling                                                │  │
│   │   - Job history and logging                                          │  │
│   │   - Missed job handling                                              │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         SCHEDULE TYPES                               │  │
│   │                                                                      │  │
│   │   CRON:                                                              │  │
│   │   "0 9 * * *"          → Daily at 9 AM                              │  │
│   │   "0 9 * * 1"          → Every Monday at 9 AM                       │  │
│   │   "0 */2 * * *"        → Every 2 hours                              │  │
│   │                                                                      │  │
│   │   INTERVAL:                                                          │  │
│   │   every: 30 minutes    → Run every 30 minutes                       │  │
│   │   every: 2 hours       → Run every 2 hours                          │  │
│   │                                                                      │  │
│   │   ONE-TIME:                                                          │  │
│   │   at: "2024-01-15 10:00:00" → Run once at specific time            │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         FLOW                                         │  │
│   │                                                                      │  │
│   │   1. User creates schedule (via API)                                │  │
│   │   2. Schedule stored in database                                    │  │
│   │   3. Scheduler Service loads schedule                               │  │
│   │   4. At trigger time, sends task to Agent Orchestrator              │  │
│   │   5. Logs execution                                                 │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Communicates With**:
- PostgreSQL (schedule definitions)
- Agent Orchestrator (triggers tasks)
- Redis (distributed locking for HA)

---

### Webhook Service

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           WEBHOOK SERVICE                                    │
│                                                                             │
│   Purpose: Receive and process webhooks from external services              │
│   Technology: FastAPI                                                       │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         RESPONSIBILITIES                             │  │
│   │                                                                      │  │
│   │   - Expose webhook endpoints for each integration                   │  │
│   │   - Verify webhook signatures                                       │  │
│   │   - Parse webhook payloads                                          │  │
│   │   - Route events to appropriate agents                              │  │
│   │   - Handle retries and deduplication                                │  │
│   │   - Log all incoming webhooks                                       │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         ENDPOINTS                                    │  │
│   │                                                                      │  │
│   │   POST /webhooks/github/{org_id}     - GitHub events                │  │
│   │   POST /webhooks/slack/{org_id}      - Slack events                 │  │
│   │   POST /webhooks/stripe/{org_id}     - Stripe events                │  │
│   │   POST /webhooks/custom/{webhook_id} - Custom webhooks              │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         FLOW                                         │  │
│   │                                                                      │  │
│   │   External Service → Webhook Endpoint                                │  │
│   │         ↓                                                            │  │
│   │   Verify Signature                                                   │  │
│   │         ↓                                                            │  │
│   │   Parse Payload                                                      │  │
│   │         ↓                                                            │  │
│   │   Match to Trigger Rule                                              │  │
│   │         ↓                                                            │  │
│   │   Create Task → Agent Orchestrator                                   │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Communicates With**:
- External services (receives webhooks)
- Agent Orchestrator (triggers tasks)
- PostgreSQL (webhook logs, rules)

---

### Notification Service

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         NOTIFICATION SERVICE                                 │
│                                                                             │
│   Purpose: Send notifications through various channels                       │
│   Technology: FastAPI + Celery workers                                      │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         CHANNELS                                     │  │
│   │                                                                      │  │
│   │   EMAIL:                                                             │  │
│   │   - Transactional emails (SendGrid/AWS SES)                         │  │
│   │   - Templates for different notification types                      │  │
│   │   - HTML and plain text                                             │  │
│   │                                                                      │  │
│   │   SLACK:                                                             │  │
│   │   - Direct messages                                                 │  │
│   │   - Channel messages                                                │  │
│   │   - Rich formatting (blocks)                                        │  │
│   │                                                                      │  │
│   │   IN-APP:                                                            │  │
│   │   - Real-time via WebSocket                                         │  │
│   │   - Stored for history                                              │  │
│   │   - Read/unread tracking                                            │  │
│   │                                                                      │  │
│   │   PUSH:                                                              │  │
│   │   - Mobile push notifications (future)                              │  │
│   │   - Browser push notifications                                      │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    NOTIFICATION TYPES                                │  │
│   │                                                                      │  │
│   │   - Task completed                                                  │  │
│   │   - Task failed                                                     │  │
│   │   - Approval needed                                                 │  │
│   │   - Agent error                                                     │  │
│   │   - Human help needed (e.g., CAPTCHA)                               │  │
│   │   - Weekly reports ready                                            │  │
│   │   - Competitor alerts                                               │  │
│   │   - System alerts                                                   │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Communicates With**:
- Event Bus (subscribes to events)
- External services (Slack, SendGrid)
- Realtime Service (in-app notifications)
- PostgreSQL (notification history)

---

### Realtime Service

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          REALTIME SERVICE                                    │
│                                                                             │
│   Purpose: WebSocket connections for live updates                           │
│   Technology: FastAPI + WebSockets / Socket.io                              │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         RESPONSIBILITIES                             │  │
│   │                                                                      │  │
│   │   - Maintain WebSocket connections with clients                     │  │
│   │   - Authenticate connections                                        │  │
│   │   - Subscribe clients to relevant channels                          │  │
│   │   - Broadcast updates to subscribed clients                         │  │
│   │   - Handle connection lifecycle (connect, disconnect, reconnect)    │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         CHANNELS                                     │  │
│   │                                                                      │  │
│   │   user:{user_id}           - Personal notifications                 │  │
│   │   org:{org_id}             - Organization-wide updates              │  │
│   │   agent:{agent_id}         - Specific agent updates                 │  │
│   │   task:{task_id}           - Specific task progress                 │  │
│   │   dashboard:{org_id}       - Dashboard metrics updates              │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         EVENT TYPES                                  │  │
│   │                                                                      │  │
│   │   - agent.status_changed                                            │  │
│   │   - task.created / task.updated / task.completed                    │  │
│   │   - approval.needed                                                 │  │
│   │   - notification.new                                                │  │
│   │   - metrics.updated                                                 │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Communicates With**:
- Web Frontend (WebSocket connections)
- Event Bus (receives events to broadcast)
- Redis (pub/sub for scaling)

---

## 3.4 Agent Runtime Layer

### LangGraph Runtime

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          LANGGRAPH RUNTIME                                   │
│                                                                             │
│   Purpose: Execute AI agent logic using LangGraph framework                 │
│   Technology: LangGraph + LangChain                                         │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    AGENT EXECUTOR POOL                               │  │
│   │                                                                      │  │
│   │   - Pool of worker processes/threads                                │  │
│   │   - Each worker can run one agent at a time                         │  │
│   │   - Auto-scaling based on queue depth                               │  │
│   │   - Resource limits per agent                                       │  │
│   │                                                                      │  │
│   │   Agent Instance:                                                    │  │
│   │   ┌─────────────────────────────────────────────────────────────┐   │  │
│   │   │  ┌──────────┐   ┌──────────┐   ┌──────────┐               │   │  │
│   │   │  │  State   │ → │  Graph   │ → │  Output  │               │   │  │
│   │   │  │  Input   │   │ Execution│   │          │               │   │  │
│   │   │  └──────────┘   └──────────┘   └──────────┘               │   │  │
│   │   │        ↑              │                                    │   │  │
│   │   │        │              ↓                                    │   │  │
│   │   │        │       ┌──────────┐                               │   │  │
│   │   │        └───────│   LLM    │                               │   │  │
│   │   │                │  Calls   │                               │   │  │
│   │   │                └──────────┘                               │   │  │
│   │   └─────────────────────────────────────────────────────────────┘   │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    AGENT GRAPH STRUCTURE                             │  │
│   │                                                                      │  │
│   │   ┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐      │  │
│   │   │  START  │ ──→ │ REASON  │ ──→ │  TOOL   │ ──→ │ OBSERVE │      │  │
│   │   └─────────┘     └────┬────┘     └────┬────┘     └────┬────┘      │  │
│   │                        │               │               │            │  │
│   │                        │               │               │            │  │
│   │                        └───────────────┴───────────────┘            │  │
│   │                                       │                             │  │
│   │                                       ↓                             │  │
│   │                              ┌────────────────┐                     │  │
│   │                              │   CONTINUE?    │                     │  │
│   │                              └───────┬────────┘                     │  │
│   │                         ┌────────────┼────────────┐                 │  │
│   │                         ↓            ↓            ↓                 │  │
│   │                    ┌─────────┐  ┌─────────┐  ┌─────────┐           │  │
│   │                    │   END   │  │ HUMAN   │  │  LOOP   │           │  │
│   │                    │(Complete│  │APPROVAL │  │  BACK   │           │  │
│   │                    └─────────┘  └─────────┘  └────┬────┘           │  │
│   │                                                    │                │  │
│   │                                                    └──→ REASON     │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    TOOL EXECUTOR                                     │  │
│   │                                                                      │  │
│   │   - Executes tools requested by agent                               │  │
│   │   - Handles tool errors                                             │  │
│   │   - Rate limiting per tool                                          │  │
│   │   - Timeout handling                                                │  │
│   │                                                                      │  │
│   │   Available Tools (examples):                                        │  │
│   │   ├── github_create_pr                                              │  │
│   │   ├── github_comment                                                │  │
│   │   ├── slack_send_message                                            │  │
│   │   ├── email_send                                                    │  │
│   │   ├── web_search                                                    │  │
│   │   ├── knowledge_query                                               │  │
│   │   ├── create_approval_request                                       │  │
│   │   └── delegate_to_agent                                             │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    LLM PROVIDER                                      │  │
│   │                                                                      │  │
│   │   Supported Providers:                                               │  │
│   │   ├── OpenAI (GPT-4o, GPT-4-turbo)                                  │  │
│   │   ├── Anthropic (Claude 3.5 Sonnet, Claude 3 Opus)                  │  │
│   │   ├── Google (Gemini Pro)                                           │  │
│   │   ├── Local (Ollama - Llama, Mixtral)                               │  │
│   │   └── Azure OpenAI                                                  │  │
│   │                                                                      │  │
│   │   Features:                                                          │  │
│   │   - Automatic fallback                                              │  │
│   │   - Token counting                                                  │  │
│   │   - Cost tracking                                                   │  │
│   │   - Response caching                                                │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    MEMORY STORE                                      │  │
│   │                                                                      │  │
│   │   SHORT-TERM:                                                        │  │
│   │   - Current conversation/task context                               │  │
│   │   - Stored in Redis                                                 │  │
│   │   - Cleared after task completion                                   │  │
│   │                                                                      │  │
│   │   LONG-TERM:                                                         │  │
│   │   - Agent's learned knowledge                                       │  │
│   │   - Past task summaries                                             │  │
│   │   - Stored in Vector DB                                             │  │
│   │   - Semantic retrieval                                              │  │
│   │                                                                      │  │
│   │   EPISODIC:                                                          │  │
│   │   - Specific past experiences                                       │  │
│   │   - Used for similar task retrieval                                 │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    HUMAN APPROVAL HANDLER                            │  │
│   │                                                                      │  │
│   │   When agent needs approval:                                         │  │
│   │   1. Agent outputs "NEED_APPROVAL" state                            │  │
│   │   2. Create approval request in database                            │  │
│   │   3. Notify user via Notification Service                           │  │
│   │   4. Pause agent execution (checkpoint state)                       │  │
│   │   5. Wait for approval (async)                                      │  │
│   │   6. On approval: resume from checkpoint                            │  │
│   │   7. On rejection: handle gracefully                                │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Communicates With**:
- Agent Orchestrator (receives tasks)
- Integration Service (executes tools)
- Knowledge Service (RAG queries)
- LLM Providers (AI inference)
- Redis (state, memory)
- Qdrant (long-term memory)

---

## 3.5 Data Layer

### PostgreSQL (Primary Database)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                             POSTGRESQL                                       │
│                                                                             │
│   Purpose: Primary relational database for all structured data              │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         CORE TABLES                                  │  │
│   │                                                                      │  │
│   │   users                    - User accounts                          │  │
│   │   organizations            - Customer organizations                 │  │
│   │   memberships              - User-org relationships                 │  │
│   │   products                 - Product definitions                    │  │
│   │   agents                   - Agent configurations                   │  │
│   │   agent_versions           - Agent config history                   │  │
│   │   tasks                    - Task records                           │  │
│   │   task_logs                - Task execution logs                    │  │
│   │   approvals                - Approval requests                      │  │
│   │   schedules                - Scheduled jobs                         │  │
│   │   integrations             - Connected integrations                 │  │
│   │   integration_credentials  - OAuth tokens (encrypted)               │  │
│   │   webhook_endpoints        - Webhook configurations                 │  │
│   │   webhook_logs             - Incoming webhook logs                  │  │
│   │   documents                - Knowledge base documents (metadata)    │  │
│   │   notifications            - Notification history                   │  │
│   │   audit_logs               - All user/agent actions                 │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Redis

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                                REDIS                                         │
│                                                                             │
│   Purpose: Caching, queues, pub/sub, sessions                               │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         USE CASES                                    │  │
│   │                                                                      │  │
│   │   CACHING:                                                           │  │
│   │   - API response caching                                            │  │
│   │   - Database query caching                                          │  │
│   │   - Integration response caching                                    │  │
│   │                                                                      │  │
│   │   QUEUES:                                                            │  │
│   │   - Task queues (per agent)                                         │  │
│   │   - Notification queues                                             │  │
│   │   - Background job queues                                           │  │
│   │                                                                      │  │
│   │   PUB/SUB:                                                           │  │
│   │   - Event broadcasting                                              │  │
│   │   - Real-time updates                                               │  │
│   │   - Inter-service communication                                     │  │
│   │                                                                      │  │
│   │   SESSION/STATE:                                                     │  │
│   │   - User sessions                                                   │  │
│   │   - Agent execution state                                           │  │
│   │   - Rate limiting counters                                          │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Qdrant (Vector Database)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                               QDRANT                                         │
│                                                                             │
│   Purpose: Vector storage for RAG and semantic search                       │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         COLLECTIONS                                  │  │
│   │                                                                      │  │
│   │   documents_{org_id}:                                               │  │
│   │   - Knowledge base document chunks                                  │  │
│   │   - Metadata: doc_id, chunk_index, source                          │  │
│   │                                                                      │  │
│   │   agent_memory_{agent_id}:                                          │  │
│   │   - Long-term agent memories                                        │  │
│   │   - Task summaries                                                  │  │
│   │   - Learned patterns                                                │  │
│   │                                                                      │  │
│   │   product_knowledge_{product_id}:                                   │  │
│   │   - Product-specific information                                    │  │
│   │   - Feature descriptions                                            │  │
│   │   - FAQ content                                                     │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### S3/MinIO (Object Storage)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            S3 / MINIO                                        │
│                                                                             │
│   Purpose: File and document storage                                        │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                         BUCKETS                                      │  │
│   │                                                                      │  │
│   │   documents/                                                        │  │
│   │   ├── {org_id}/                                                     │  │
│   │   │   ├── knowledge/          - Knowledge base files                │  │
│   │   │   ├── uploads/            - User uploads                        │  │
│   │   │   └── exports/            - Generated reports                   │  │
│   │   │                                                                  │  │
│   │   agent-outputs/                                                    │  │
│   │   ├── {org_id}/                                                     │  │
│   │   │   ├── reports/            - Generated reports                   │  │
│   │   │   ├── content/            - Created content                     │  │
│   │   │   └── artifacts/          - Other outputs                       │  │
│   │   │                                                                  │  │
│   │   backups/                                                          │  │
│   │   └── database/               - Database backups                    │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

# 4. Communication Patterns

## 4.1 Synchronous Communication (REST/gRPC)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    SYNCHRONOUS COMMUNICATION                                 │
│                                                                             │
│   Used for: Direct request-response operations                              │
│                                                                             │
│   Frontend → API Gateway → Service                                          │
│   Service ← API Gateway ← Frontend                                          │
│                                                                             │
│   Examples:                                                                 │
│   - User creates agent                                                      │
│   - User requests task list                                                 │
│   - User approves task                                                      │
│                                                                             │
│   Protocol: REST (JSON over HTTPS)                                          │
│   Future: gRPC for internal service-to-service                              │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 4.2 Asynchronous Communication (Event Bus)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    ASYNCHRONOUS COMMUNICATION                                │
│                                                                             │
│   Used for: Decoupled, non-blocking operations                              │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                        EVENT BUS (Redis Pub/Sub)                     │  │
│   │                                                                      │  │
│   │   Publishers:                 Subscribers:                          │  │
│   │   - Core API                  - Agent Orchestrator                  │  │
│   │   - Agent Orchestrator        - Notification Service                │  │
│   │   - Webhook Service           - Analytics Service                   │  │
│   │   - Scheduler Service         - Realtime Service                    │  │
│   │                                                                      │  │
│   │   Event Flow:                                                        │  │
│   │   Publisher → Event Bus → Subscribers                               │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                        EVENT TYPES                                   │  │
│   │                                                                      │  │
│   │   agent.created              task.created                           │  │
│   │   agent.updated              task.started                           │  │
│   │   agent.started              task.completed                         │  │
│   │   agent.stopped              task.failed                            │  │
│   │   agent.error                task.approval_needed                   │  │
│   │                                                                      │  │
│   │   approval.created           webhook.received                       │  │
│   │   approval.completed         schedule.triggered                     │  │
│   │   approval.rejected                                                 │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 4.3 Real-time Communication (WebSocket)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    REAL-TIME COMMUNICATION                                   │
│                                                                             │
│   Used for: Live updates to connected clients                               │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                                                                      │  │
│   │   Backend Services                                                   │  │
│   │         │                                                            │  │
│   │         ↓ (publish event)                                            │  │
│   │   ┌──────────────┐                                                  │  │
│   │   │  Event Bus   │                                                  │  │
│   │   └──────┬───────┘                                                  │  │
│   │          ↓ (subscribe)                                               │  │
│   │   ┌──────────────────┐                                              │  │
│   │   │ Realtime Service │                                              │  │
│   │   └──────┬───────────┘                                              │  │
│   │          ↓ (WebSocket)                                               │  │
│   │   ┌──────────────────┐                                              │  │
│   │   │   Web Clients    │                                              │  │
│   │   └──────────────────┘                                              │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 4.4 Task Queue Communication

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    TASK QUEUE COMMUNICATION                                  │
│                                                                             │
│   Used for: Background job processing                                       │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                                                                      │  │
│   │   Producer (any service)                                             │  │
│   │         │                                                            │  │
│   │         ↓ (enqueue task)                                             │  │
│   │   ┌──────────────────┐                                              │  │
│   │   │   Redis Queue    │  (or Celery)                                 │  │
│   │   └──────┬───────────┘                                              │  │
│   │          ↓ (dequeue)                                                 │  │
│   │   ┌──────────────────┐                                              │  │
│   │   │  Worker Pool     │                                              │  │
│   │   │  (Agent Runtime) │                                              │  │
│   │   └──────────────────┘                                              │  │
│   │                                                                      │  │
│   │   Queue Types:                                                       │  │
│   │   - agent_tasks:{agent_id}  - Tasks for specific agent              │  │
│   │   - notifications           - Notification sending                  │  │
│   │   - indexing                - Document indexing                     │  │
│   │   - reports                 - Report generation                     │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

# 5. Data Flow

## 5.1 User Creates Task Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    USER CREATES TASK FLOW                                    │
│                                                                             │
│   1. User clicks "New Task" in frontend                                     │
│   2. Frontend sends POST /api/v1/tasks to API Gateway                       │
│   3. API Gateway validates auth, routes to Core API                         │
│   4. Core API validates input, creates task in PostgreSQL                   │
│   5. Core API sends task to Agent Orchestrator                              │
│   6. Agent Orchestrator enqueues task in Redis                              │
│   7. Agent Orchestrator publishes "task.created" event                      │
│   8. Realtime Service receives event, broadcasts to client                  │
│   9. Frontend updates UI with new task                                      │
│   10. Agent Runtime picks up task from queue                                │
│   11. Agent executes task (with tools, LLM calls)                           │
│   12. Agent completes/fails, updates task status                            │
│   13. "task.completed" event published                                      │
│   14. User sees completion in real-time                                     │
│                                                                             │
│   ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐               │
│   │Frontend │───→│  API    │───→│  Core   │───→│  Agent  │               │
│   │         │    │ Gateway │    │   API   │    │ Orchest.│               │
│   └─────────┘    └─────────┘    └─────────┘    └────┬────┘               │
│        ↑                                            │                     │
│        │                                            ↓                     │
│        │         ┌─────────┐    ┌─────────┐    ┌─────────┐               │
│        └─────────│Realtime │←───│ Event   │←───│  Agent  │               │
│                  │ Service │    │   Bus   │    │ Runtime │               │
│                  └─────────┘    └─────────┘    └─────────┘               │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 5.2 Scheduled Task Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    SCHEDULED TASK FLOW                                       │
│                                                                             │
│   1. Scheduler Service checks schedules (every minute)                      │
│   2. Finds schedule due for execution                                       │
│   3. Creates task based on schedule config                                  │
│   4. Sends task to Agent Orchestrator                                       │
│   5. (Same as manual task from here...)                                     │
│                                                                             │
│   ┌─────────────┐                                                           │
│   │  Scheduler  │                                                           │
│   │  Service    │                                                           │
│   └──────┬──────┘                                                           │
│          │ (schedule triggered)                                             │
│          ↓                                                                   │
│   ┌─────────────┐      ┌─────────────┐      ┌─────────────┐                │
│   │    Agent    │ ───→ │    Agent    │ ───→ │     ...     │                │
│   │ Orchestrator│      │   Runtime   │      │             │                │
│   └─────────────┘      └─────────────┘      └─────────────┘                │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 5.3 Webhook Trigger Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    WEBHOOK TRIGGER FLOW                                      │
│                                                                             │
│   1. External service (GitHub) sends webhook                                │
│   2. API Gateway routes to Webhook Service                                  │
│   3. Webhook Service verifies signature                                     │
│   4. Parses payload, matches to trigger rules                               │
│   5. Creates task based on trigger config                                   │
│   6. Sends task to Agent Orchestrator                                       │
│   7. (Same as manual task from here...)                                     │
│                                                                             │
│   ┌─────────────┐                                                           │
│   │   GitHub    │                                                           │
│   │  (External) │                                                           │
│   └──────┬──────┘                                                           │
│          │ (webhook POST)                                                   │
│          ↓                                                                   │
│   ┌─────────────┐      ┌─────────────┐      ┌─────────────┐                │
│   │   Webhook   │ ───→ │    Agent    │ ───→ │    Agent    │                │
│   │   Service   │      │ Orchestrator│      │   Runtime   │                │
│   └─────────────┘      └─────────────┘      └─────────────┘                │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 5.4 Agent Needs Approval Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    AGENT NEEDS APPROVAL FLOW                                 │
│                                                                             │
│   1. Agent running task determines approval needed                          │
│   2. Agent creates approval request via tool                                │
│   3. Approval saved to PostgreSQL                                           │
│   4. Agent state checkpointed                                               │
│   5. "approval.needed" event published                                      │
│   6. Notification Service sends alert (email, Slack)                        │
│   7. Realtime Service updates dashboard                                     │
│   8. User sees approval request                                             │
│   9. User approves/rejects                                                  │
│   10. "approval.completed" event published                                  │
│   11. Agent Orchestrator resumes agent from checkpoint                      │
│   12. Agent continues execution                                             │
│                                                                             │
│   ┌─────────────┐                                                           │
│   │    Agent    │ (needs approval)                                         │
│   │   Runtime   │                                                           │
│   └──────┬──────┘                                                           │
│          │                                                                   │
│          ↓                                                                   │
│   ┌─────────────┐      ┌─────────────┐      ┌─────────────┐                │
│   │   Create    │ ───→ │   Event:    │ ───→ │Notification │                │
│   │  Approval   │      │  approval.  │      │  Service    │                │
│   │  Request    │      │  needed     │      └──────┬──────┘                │
│   └─────────────┘      └──────┬──────┘             │                       │
│                               │                    ↓                        │
│                               │             ┌─────────────┐                │
│                               └────────────→│  Realtime   │                │
│                                             │  Service    │                │
│                                             └──────┬──────┘                │
│                                                    │                        │
│                                                    ↓                        │
│                                             ┌─────────────┐                │
│                                             │  Frontend   │                │
│                                             │  Dashboard  │                │
│                                             └─────────────┘                │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 5.5 Agent Uses Knowledge Base Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    AGENT USES KNOWLEDGE BASE FLOW                            │
│                                                                             │
│   1. Agent needs context for task                                           │
│   2. Agent calls "knowledge_query" tool                                     │
│   3. Query sent to Knowledge Service                                        │
│   4. Knowledge Service embeds query                                         │
│   5. Searches Qdrant for similar chunks                                     │
│   6. Retrieves relevant documents                                           │
│   7. Reranks results                                                        │
│   8. Returns context to agent                                               │
│   9. Agent uses context in LLM prompt                                       │
│                                                                             │
│   ┌─────────────┐      ┌─────────────┐      ┌─────────────┐                │
│   │    Agent    │ ───→ │  Knowledge  │ ───→ │   OpenAI    │                │
│   │   Runtime   │      │   Service   │      │ (Embedding) │                │
│   └─────────────┘      └──────┬──────┘      └─────────────┘                │
│         ↑                     │                                             │
│         │                     ↓                                             │
│         │              ┌─────────────┐                                     │
│         │              │   Qdrant    │                                     │
│         │              │ (Vector DB) │                                     │
│         │              └──────┬──────┘                                     │
│         │                     │                                             │
│         └─────────────────────┘                                            │
│              (context returned)                                             │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

# 6. Technology Stack

## Complete Technology Stack

| Layer | Component | Technology | Why This Choice |
|-------|-----------|------------|-----------------|
| **Frontend** | Web App | Next.js 14 | Server components, great DX, Vercel deployment |
| | Styling | Tailwind + shadcn/ui | Rapid development, beautiful defaults |
| | State | Zustand + React Query | Simple state + powerful data fetching |
| | Forms | React Hook Form + Zod | Type-safe forms |
| | Charts | Recharts | Simple, customizable |
| **API** | Gateway | NGINX / Traefik | Battle-tested, great performance |
| | Backend | FastAPI (Python) | Async, fast, great for AI/ML |
| | Validation | Pydantic | Type validation, OpenAPI generation |
| | ORM | SQLAlchemy 2.0 | Mature, async support |
| **Agent** | Framework | LangGraph | State machines, human-in-loop built-in |
| | Chains | LangChain | Tool ecosystem, memory |
| | LLM | OpenAI / Anthropic | Best models available |
| **Database** | Primary | PostgreSQL | Reliable, feature-rich |
| | Cache | Redis | Fast, queues, pub/sub |
| | Vector | Qdrant | Self-hosted, fast, good Python client |
| | Files | S3 / MinIO | Standard, cheap storage |
| | Analytics | ClickHouse (optional) | Blazing fast analytics |
| **Queue** | Tasks | Redis Queue / Celery | Simple, reliable |
| | Scheduler | APScheduler / Celery Beat | Cron support |
| **Auth** | Provider | Clerk / Custom | Easy OAuth, user management |
| **Infra** | Containers | Docker | Standard containerization |
| | Orchestration | Docker Compose / K8s | Simple → scalable |
| | CI/CD | GitHub Actions | Free, well-integrated |
| | Monitoring | Prometheus + Grafana | Industry standard |
| | Logging | Loki / ELK | Centralized logs |
| | Errors | Sentry | Error tracking |

---

# 7. Component Details

## Detailed Component Specifications

Each component section below can be expanded into its own deep-dive document:

### 7.1 Frontend Components
- Pages and routing
- Component library
- State management patterns
- API client setup
- WebSocket handling
- Authentication flow

### 7.2 API Service Components
- Endpoint specifications
- Request/Response schemas
- Error handling
- Middleware
- Database queries

### 7.3 Agent System Components
- Agent configuration schema
- Graph definitions
- Tool implementations
- Memory systems
- Approval workflows

### 7.4 Integration Components
- OAuth implementations
- API wrapper patterns
- Webhook handlers
- Rate limiting

### 7.5 Knowledge System Components
- Document processing pipeline
- Embedding strategies
- Search algorithms
- Graph construction

---

# 8. Security Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          SECURITY LAYERS                                     │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    NETWORK SECURITY                                  │  │
│   │                                                                      │  │
│   │   - All traffic over HTTPS/TLS 1.3                                  │  │
│   │   - API Gateway as single entry point                               │  │
│   │   - Internal services not exposed to internet                       │  │
│   │   - VPC/private networking                                          │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    AUTHENTICATION                                    │  │
│   │                                                                      │  │
│   │   - JWT tokens (short-lived)                                        │  │
│   │   - Refresh tokens (secure, HTTP-only cookies)                      │  │
│   │   - OAuth 2.0 for third-party auth                                  │  │
│   │   - API keys for programmatic access                                │  │
│   │   - MFA support                                                     │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    AUTHORIZATION                                     │  │
│   │                                                                      │  │
│   │   - Role-based access control (RBAC)                                │  │
│   │   - Resource-level permissions                                      │  │
│   │   - Organization isolation (multi-tenant)                           │  │
│   │   - Agent permission boundaries                                     │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    DATA SECURITY                                     │  │
│   │                                                                      │  │
│   │   - Encryption at rest (database, files)                            │  │
│   │   - Encryption in transit (TLS)                                     │  │
│   │   - Secrets management (Vault / AWS Secrets Manager)                │  │
│   │   - OAuth token encryption                                          │  │
│   │   - PII handling compliance                                         │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                    AUDIT & COMPLIANCE                                │  │
│   │                                                                      │  │
│   │   - All actions logged with user/agent attribution                  │  │
│   │   - Audit trail for compliance                                      │  │
│   │   - Data retention policies                                         │  │
│   │   - GDPR/CCPA compliance features                                   │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

# 9. Scalability Considerations

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      SCALABILITY ARCHITECTURE                                │
│                                                                             │
│   HORIZONTAL SCALING:                                                       │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                                                                      │  │
│   │   Stateless Services (scale horizontally):                          │  │
│   │   - API Gateway                                                     │  │
│   │   - Core API Service                                                │  │
│   │   - Agent Runtime Workers                                           │  │
│   │   - Integration Service                                             │  │
│   │   - Webhook Service                                                 │  │
│   │                                                                      │  │
│   │   Scaling Strategy:                                                  │  │
│   │   - Container orchestration (Kubernetes)                            │  │
│   │   - Auto-scaling based on queue depth / CPU                         │  │
│   │   - Load balancing across instances                                 │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   DATABASE SCALING:                                                         │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                                                                      │  │
│   │   PostgreSQL:                                                        │  │
│   │   - Read replicas for read-heavy workloads                          │  │
│   │   - Connection pooling (PgBouncer)                                  │  │
│   │   - Partitioning for large tables                                   │  │
│   │                                                                      │  │
│   │   Redis:                                                             │  │
│   │   - Redis Cluster for sharding                                      │  │
│   │   - Sentinel for HA                                                 │  │
│   │                                                                      │  │
│   │   Qdrant:                                                            │  │
│   │   - Distributed mode for large datasets                             │  │
│   │   - Sharding across collections                                     │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│   AGENT SCALING:                                                            │
│   ┌─────────────────────────────────────────────────────────────────────┐  │
│   │                                                                      │  │
│   │   - Worker pool auto-scaling                                        │  │
│   │   - Queue-based load distribution                                   │  │
│   │   - Per-organization resource limits                                │  │
│   │   - LLM request pooling and caching                                 │  │
│   │                                                                      │  │
│   └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

# 10. Development & Deployment

## 10.1 Repository Structure

```
multi-agentic-platform/
├── apps/
│   ├── web/                    # Next.js frontend
│   ├── api/                    # FastAPI backend
│   ├── agent-runtime/          # LangGraph agent runtime
│   └── workers/                # Background workers
│
├── packages/
│   ├── shared/                 # Shared types, utils
│   ├── ui/                     # Shared UI components
│   └── sdk/                    # Client SDK
│
├── services/
│   ├── knowledge/              # Knowledge service
│   ├── integration/            # Integration service
│   ├── notification/           # Notification service
│   ├── scheduler/              # Scheduler service
│   └── webhook/                # Webhook service
│
├── infrastructure/
│   ├── docker/                 # Dockerfiles
│   ├── k8s/                    # Kubernetes manifests
│   ├── terraform/              # Infrastructure as code
│   └── scripts/                # Deployment scripts
│
├── docs/                       # Documentation
├── tests/                      # E2E tests
├── docker-compose.yml          # Local development
├── docker-compose.prod.yml     # Production compose
└── README.md
```

## 10.2 Development Environment

```bash
# Start all services locally
docker-compose up -d

# Services available at:
# - Frontend:     http://localhost:3000
# - API:          http://localhost:8000
# - PostgreSQL:   localhost:5432
# - Redis:        localhost:6379
# - Qdrant:       localhost:6333
# - MinIO:        localhost:9000
```

## 10.3 Deployment Pipeline

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      CI/CD PIPELINE                                          │
│                                                                             │
│   Push to main                                                              │
│        │                                                                    │
│        ↓                                                                    │
│   ┌─────────────┐                                                          │
│   │   Lint &    │                                                          │
│   │   Type Check│                                                          │
│   └──────┬──────┘                                                          │
│          ↓                                                                  │
│   ┌─────────────┐                                                          │
│   │    Tests    │                                                          │
│   │ (Unit, Int.)│                                                          │
│   └──────┬──────┘                                                          │
│          ↓                                                                  │
│   ┌─────────────┐                                                          │
│   │   Build     │                                                          │
│   │   Images    │                                                          │
│   └──────┬──────┘                                                          │
│          ↓                                                                  │
│   ┌─────────────┐      ┌─────────────┐      ┌─────────────┐              │
│   │   Deploy    │ ───→ │   Deploy    │ ───→ │   Deploy    │              │
│   │   Staging   │      │ Production  │      │  (Manual)   │              │
│   └─────────────┘      └─────────────┘      └─────────────┘              │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

# Summary - What We Have

## Components at a Glance

| # | Component | Tech | Talks To |
|---|-----------|------|----------|
| 1 | **Web Frontend** | Next.js | API Gateway, Realtime Service |
| 2 | **API Gateway** | NGINX | All backend services |
| 3 | **Auth Service** | Clerk/Custom | PostgreSQL, Redis |
| 4 | **Core API** | FastAPI | PostgreSQL, Redis, Orchestrator |
| 5 | **Agent Orchestrator** | Python | Runtime, Redis, PostgreSQL |
| 6 | **Agent Runtime** | LangGraph | LLMs, Tools, Knowledge |
| 7 | **Integration Service** | FastAPI | External APIs, Runtime |
| 8 | **Knowledge Service** | FastAPI | Qdrant, S3 |
| 9 | **Notification Service** | FastAPI | Email, Slack, Realtime |
| 10 | **Scheduler Service** | APScheduler | Orchestrator, PostgreSQL |
| 11 | **Webhook Service** | FastAPI | External webhooks, Orchestrator |
| 12 | **Realtime Service** | FastAPI+WS | Frontend, Event Bus |
| 13 | **PostgreSQL** | Database | All services |
| 14 | **Redis** | Cache/Queue | All services |
| 15 | **Qdrant** | Vector DB | Knowledge, Runtime |
| 16 | **S3/MinIO** | Storage | Knowledge, Analytics |

---

## Next Steps

Now that we understand the complete technical architecture, we can deep-dive into each component:

1. **Database Schema Design** - Complete data models
2. **API Specification** - OpenAPI/Swagger docs
3. **Agent System Deep Dive** - LangGraph implementation
4. **Frontend Architecture** - Component design
5. **Integration Patterns** - How to add new integrations
6. **Deployment Guide** - Production setup

---

*This document provides the complete technical overview. Each section can be expanded into detailed implementation guides.*
