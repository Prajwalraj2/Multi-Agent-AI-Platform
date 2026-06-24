# Multi-Agentic Company Platform

## Frontend Architecture - Complete Deep Dive

> **Purpose**: Complete frontend specification including all libraries, components, pages, state management, and production practices.

---

# Table of Contents

1. [Overview](#1-overview)
2. [Technology Stack & Libraries](#2-technology-stack--libraries)
3. [Project Structure](#3-project-structure)
4. [App Router & Pages](#4-app-router--pages)
5. [Component Architecture](#5-component-architecture)
6. [State Management](#6-state-management)
7. [API Client & Data Fetching](#7-api-client--data-fetching)
8. [Authentication Flow](#8-authentication-flow)
9. [Real-time Updates (WebSocket)](#9-real-time-updates-websocket)
10. [Forms & Validation](#10-forms--validation)
11. [Styling System](#11-styling-system)
12. [UI Components Library](#12-ui-components-library)
13. [Layouts & Navigation](#13-layouts--navigation)
14. [Error Handling](#14-error-handling)
15. [Performance Optimization](#15-performance-optimization)
16. [Testing Strategy](#16-testing-strategy)
17. [Internationalization (i18n)](#17-internationalization-i18n)
18. [Accessibility (a11y)](#18-accessibility-a11y)
19. [Production Best Practices](#19-production-best-practices)

---

# 1. Overview

## Frontend Architecture Pattern

We follow a **Feature-based Architecture** with clear separation:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              PAGES (App Router)                              │
│                    Route definitions, layouts, metadata                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                              FEATURES                                        │
│           Feature-specific components, hooks, and state                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                            SHARED/COMMON                                     │
│              Reusable components, hooks, utilities                           │
├─────────────────────────────────────────────────────────────────────────────┤
│                              UI LIBRARY                                      │
│                    Base components (shadcn/ui)                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                              SERVICES                                        │
│                   API clients, WebSocket, storage                            │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Key Principles

1. **Server Components First** - Use RSC where possible, client components when needed
2. **Colocation** - Keep related files together
3. **Composition** - Small, reusable components
4. **Type Safety** - TypeScript everywhere
5. **Accessibility** - WCAG 2.1 AA compliance
6. **Performance** - Core Web Vitals optimized

---

# 2. Technology Stack & Libraries

## Complete Library List

### Core Framework


| Library      | Version | Purpose         | Usage                       |
| ------------ | ------- | --------------- | --------------------------- |
| `next`       | 14.2+   | React framework | App Router, SSR, API routes |
| `react`      | 18.3+   | UI library      | Components, hooks           |
| `react-dom`  | 18.3+   | React DOM       | DOM rendering               |
| `typescript` | 5.4+    | Type safety     | Static typing               |


### UI & Styling


| Library                    | Version | Purpose          | Usage                              |
| -------------------------- | ------- | ---------------- | ---------------------------------- |
| `tailwindcss`              | 3.4+    | Utility CSS      | Styling                            |
| `@radix-ui/`*              | Various | Headless UI      | Accessible primitives              |
| `class-variance-authority` | 0.7+    | Variant styles   | Component variants                 |
| `clsx`                     | 2.1+    | Class merging    | Conditional classes                |
| `tailwind-merge`           | 2.3+    | Tailwind merging | Merge Tailwind classes             |
| `lucide-react`             | 0.378+  | Icons            | Icon library                       |
| `framer-motion`            | 11.1+   | Animations       | Page transitions, micro-animations |
| `@tailwindcss/typography`  | 0.5+    | Prose styles     | Rich text styling                  |
| `tailwindcss-animate`      | 1.0+    | Animations       | Tailwind animations                |


### State Management


| Library                 | Version | Purpose           | Usage                   |
| ----------------------- | ------- | ----------------- | ----------------------- |
| `zustand`               | 4.5+    | Global state      | Simple state management |
| `@tanstack/react-query` | 5.35+   | Server state      | Data fetching, caching  |
| `nuqs`                  | 1.17+   | URL state         | Search params state     |
| `immer`                 | 10.1+   | Immutable updates | State updates           |


### Data Fetching & API


| Library                 | Version | Purpose       | Usage                                 |
| ----------------------- | ------- | ------------- | ------------------------------------- |
| `axios`                 | 1.6+    | HTTP client   | API requests                          |
| `@tanstack/react-query` | 5.35+   | Data fetching | Caching, refetching                   |
| `socket.io-client`      | 4.7+    | WebSocket     | Real-time updates                     |
| `swr`                   | 2.2+    | Data fetching | Alternative to React Query (optional) |


### Forms & Validation


| Library               | Version | Purpose           | Usage                  |
| --------------------- | ------- | ----------------- | ---------------------- |
| `react-hook-form`     | 7.51+   | Form management   | Form state, validation |
| `@hookform/resolvers` | 3.3+    | Schema resolvers  | Zod integration        |
| `zod`                 | 3.23+   | Schema validation | Type-safe validation   |


### Tables & Data Display


| Library                   | Version | Purpose        | Usage       |
| ------------------------- | ------- | -------------- | ----------- |
| `@tanstack/react-table`   | 8.16+   | Tables         | Data tables |
| `@tanstack/react-virtual` | 3.5+    | Virtualization | Large lists |


### Rich Text & Editors


| Library                | Version | Purpose           | Usage                     |
| ---------------------- | ------- | ----------------- | ------------------------- |
| `@tiptap/react`        | 2.3+    | Rich text editor  | Knowledge base, notes     |
| `@tiptap/starter-kit`  | 2.3+    | Editor extensions | Basic formatting          |
| `@tiptap/extension-*`  | Various | Extensions        | Tables, code blocks, etc. |
| `monaco-editor`        | 0.48+   | Code editor       | Agent instructions        |
| `@monaco-editor/react` | 4.6+    | Monaco React      | React wrapper             |


### Charts & Visualization


| Library      | Version | Purpose       | Usage                        |
| ------------ | ------- | ------------- | ---------------------------- |
| `recharts`   | 2.12+   | Charts        | Analytics dashboards         |
| `@visx/visx` | 3.10+   | Data viz      | Advanced visualizations      |
| `react-flow` | 11.11+  | Flow diagrams | Agent workflow visualization |


### Date & Time


| Library            | Version | Purpose        | Usage               |
| ------------------ | ------- | -------------- | ------------------- |
| `date-fns`         | 3.6+    | Date utilities | Date formatting     |
| `react-day-picker` | 8.10+   | Date picker    | Calendar components |


### Drag & Drop


| Library             | Version | Purpose       | Usage              |
| ------------------- | ------- | ------------- | ------------------ |
| `@dnd-kit/core`     | 6.1+    | Drag and drop | Kanban, reordering |
| `@dnd-kit/sortable` | 8.0+    | Sortable      | List reordering    |


### File Handling


| Library          | Version | Purpose     | Usage                       |
| ---------------- | ------- | ----------- | --------------------------- |
| `react-dropzone` | 14.2+   | File upload | Document upload             |
| `@uppy/react`    | 3.3+    | File upload | Advanced uploads (optional) |


### Notifications & Toasts


| Library           | Version | Purpose | Usage                  |
| ----------------- | ------- | ------- | ---------------------- |
| `sonner`          | 1.4+    | Toasts  | Toast notifications    |
| `react-hot-toast` | 2.4+    | Toasts  | Alternative (optional) |


### Utilities


| Library             | Version | Purpose   | Usage                    |
| ------------------- | ------- | --------- | ------------------------ |
| `lodash-es`         | 4.17+   | Utilities | Debounce, throttle, etc. |
| `nanoid`            | 5.0+    | IDs       | Generate unique IDs      |
| `js-cookie`         | 3.0+    | Cookies   | Cookie management        |
| `copy-to-clipboard` | 3.3+    | Clipboard | Copy functionality       |
| `react-use`         | 17.5+   | Hooks     | Utility hooks            |


### Development & Testing


| Library                     | Version | Purpose       | Usage                   |
| --------------------------- | ------- | ------------- | ----------------------- |
| `@testing-library/react`    | 15.0+   | Testing       | Component testing       |
| `@testing-library/jest-dom` | 6.4+    | Jest matchers | DOM assertions          |
| `vitest`                    | 1.5+    | Test runner   | Unit/integration tests  |
| `playwright`                | 1.43+   | E2E testing   | End-to-end tests        |
| `msw`                       | 2.2+    | API mocking   | Mock API in tests       |
| `@storybook/react`          | 8.0+    | Component dev | Component documentation |
| `eslint`                    | 8.57+   | Linting       | Code quality            |
| `prettier`                  | 3.2+    | Formatting    | Code formatting         |


### Analytics & Monitoring


| Library                  | Version | Purpose        | Usage            |
| ------------------------ | ------- | -------------- | ---------------- |
| `@sentry/nextjs`         | 7.110+  | Error tracking | Error monitoring |
| `@vercel/analytics`      | 1.2+    | Analytics      | Page analytics   |
| `@vercel/speed-insights` | 1.0+    | Performance    | Core Web Vitals  |


---

## package.json

```json
{
  "name": "macp-frontend",
  "version": "0.1.0",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "lint": "next lint",
    "lint:fix": "next lint --fix",
    "format": "prettier --write .",
    "typecheck": "tsc --noEmit",
    "test": "vitest",
    "test:e2e": "playwright test",
    "storybook": "storybook dev -p 6006",
    "build-storybook": "storybook build"
  },
  "dependencies": {
    "next": "^14.2.3",
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    
    "tailwindcss": "^3.4.3",
    "@radix-ui/react-accordion": "^1.1.2",
    "@radix-ui/react-alert-dialog": "^1.0.5",
    "@radix-ui/react-avatar": "^1.0.4",
    "@radix-ui/react-checkbox": "^1.0.4",
    "@radix-ui/react-dialog": "^1.0.5",
    "@radix-ui/react-dropdown-menu": "^2.0.6",
    "@radix-ui/react-label": "^2.0.2",
    "@radix-ui/react-popover": "^1.0.7",
    "@radix-ui/react-progress": "^1.0.3",
    "@radix-ui/react-scroll-area": "^1.0.5",
    "@radix-ui/react-select": "^2.0.0",
    "@radix-ui/react-separator": "^1.0.3",
    "@radix-ui/react-slider": "^1.1.2",
    "@radix-ui/react-slot": "^1.0.2",
    "@radix-ui/react-switch": "^1.0.3",
    "@radix-ui/react-tabs": "^1.0.4",
    "@radix-ui/react-toast": "^1.1.5",
    "@radix-ui/react-tooltip": "^1.0.7",
    "class-variance-authority": "^0.7.0",
    "clsx": "^2.1.1",
    "tailwind-merge": "^2.3.0",
    "lucide-react": "^0.378.0",
    "framer-motion": "^11.1.9",
    
    "zustand": "^4.5.2",
    "@tanstack/react-query": "^5.35.1",
    "nuqs": "^1.17.4",
    "immer": "^10.1.1",
    
    "axios": "^1.6.8",
    "socket.io-client": "^4.7.5",
    
    "react-hook-form": "^7.51.4",
    "@hookform/resolvers": "^3.3.4",
    "zod": "^3.23.8",
    
    "@tanstack/react-table": "^8.16.0",
    "@tanstack/react-virtual": "^3.5.0",
    
    "@tiptap/react": "^2.3.2",
    "@tiptap/starter-kit": "^2.3.2",
    "@tiptap/extension-placeholder": "^2.3.2",
    "@tiptap/extension-link": "^2.3.2",
    "@tiptap/extension-image": "^2.3.2",
    "@tiptap/extension-code-block-lowlight": "^2.3.2",
    
    "recharts": "^2.12.6",
    "reactflow": "^11.11.3",
    
    "date-fns": "^3.6.0",
    "react-day-picker": "^8.10.1",
    
    "@dnd-kit/core": "^6.1.0",
    "@dnd-kit/sortable": "^8.0.0",
    
    "react-dropzone": "^14.2.3",
    "sonner": "^1.4.41",
    
    "lodash-es": "^4.17.21",
    "nanoid": "^5.0.7",
    "js-cookie": "^3.0.5",
    
    "@sentry/nextjs": "^7.110.1"
  },
  "devDependencies": {
    "typescript": "^5.4.5",
    "@types/node": "^20.12.11",
    "@types/react": "^18.3.1",
    "@types/react-dom": "^18.3.0",
    "@types/lodash-es": "^4.17.12",
    
    "postcss": "^8.4.38",
    "autoprefixer": "^10.4.19",
    "@tailwindcss/typography": "^0.5.13",
    "tailwindcss-animate": "^1.0.7",
    
    "eslint": "^8.57.0",
    "eslint-config-next": "^14.2.3",
    "eslint-config-prettier": "^9.1.0",
    "prettier": "^3.2.5",
    "prettier-plugin-tailwindcss": "^0.5.14",
    
    "@testing-library/react": "^15.0.6",
    "@testing-library/jest-dom": "^6.4.5",
    "vitest": "^1.5.3",
    "@vitejs/plugin-react": "^4.2.1",
    "playwright": "^1.43.1",
    "msw": "^2.2.14",
    
    "@storybook/react": "^8.0.10",
    "@storybook/nextjs": "^8.0.10"
  }
}
```

---

# 3. Project Structure

## Complete Folder Structure

```
frontend/
├── .env.example                    # Environment template
├── .env.local                      # Local environment (git ignored)
├── .eslintrc.json                  # ESLint configuration
├── .prettierrc                     # Prettier configuration
├── next.config.js                  # Next.js configuration
├── tailwind.config.ts              # Tailwind configuration
├── tsconfig.json                   # TypeScript configuration
├── postcss.config.js               # PostCSS configuration
├── package.json                    # Dependencies
├── README.md                       # Documentation
│
├── public/                         # Static files
│   ├── favicon.ico
│   ├── logo.svg
│   ├── images/
│   │   ├── hero.png
│   │   └── og-image.png
│   └── fonts/
│       └── inter.woff2
│
├── src/
│   ├── app/                        # App Router (Pages)
│   │   ├── layout.tsx              # Root layout
│   │   ├── page.tsx                # Home page (/)
│   │   ├── loading.tsx             # Global loading
│   │   ├── error.tsx               # Global error
│   │   ├── not-found.tsx           # 404 page
│   │   ├── globals.css             # Global styles
│   │   │
│   │   ├── (auth)/                 # Auth group (no layout)
│   │   │   ├── login/
│   │   │   │   └── page.tsx
│   │   │   ├── register/
│   │   │   │   └── page.tsx
│   │   │   ├── forgot-password/
│   │   │   │   └── page.tsx
│   │   │   └── reset-password/
│   │   │       └── page.tsx
│   │   │
│   │   ├── (marketing)/            # Marketing pages
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx            # Landing page
│   │   │   ├── pricing/
│   │   │   │   └── page.tsx
│   │   │   ├── features/
│   │   │   │   └── page.tsx
│   │   │   └── about/
│   │   │       └── page.tsx
│   │   │
│   │   ├── (dashboard)/            # Dashboard (authenticated)
│   │   │   ├── layout.tsx          # Dashboard layout
│   │   │   ├── dashboard/
│   │   │   │   └── page.tsx        # Main dashboard
│   │   │   │
│   │   │   ├── agents/
│   │   │   │   ├── page.tsx        # Agent list
│   │   │   │   ├── new/
│   │   │   │   │   └── page.tsx    # Create agent
│   │   │   │   └── [id]/
│   │   │   │       ├── page.tsx    # Agent detail
│   │   │   │       ├── edit/
│   │   │   │       │   └── page.tsx
│   │   │   │       ├── logs/
│   │   │   │       │   └── page.tsx
│   │   │   │       └── settings/
│   │   │   │           └── page.tsx
│   │   │   │
│   │   │   ├── tasks/
│   │   │   │   ├── page.tsx        # Task list
│   │   │   │   └── [id]/
│   │   │   │       └── page.tsx    # Task detail
│   │   │   │
│   │   │   ├── approvals/
│   │   │   │   ├── page.tsx        # Approval queue
│   │   │   │   └── [id]/
│   │   │   │       └── page.tsx    # Approval detail
│   │   │   │
│   │   │   ├── products/
│   │   │   │   ├── page.tsx
│   │   │   │   ├── new/
│   │   │   │   │   └── page.tsx
│   │   │   │   └── [id]/
│   │   │   │       ├── page.tsx
│   │   │   │       └── edit/
│   │   │   │           └── page.tsx
│   │   │   │
│   │   │   ├── knowledge/
│   │   │   │   ├── page.tsx        # Knowledge base
│   │   │   │   ├── new/
│   │   │   │   │   └── page.tsx
│   │   │   │   └── [id]/
│   │   │   │       └── page.tsx
│   │   │   │
│   │   │   ├── integrations/
│   │   │   │   ├── page.tsx        # Integration list
│   │   │   │   └── [provider]/
│   │   │   │       └── callback/
│   │   │   │           └── page.tsx
│   │   │   │
│   │   │   ├── schedules/
│   │   │   │   ├── page.tsx
│   │   │   │   └── new/
│   │   │   │       └── page.tsx
│   │   │   │
│   │   │   ├── analytics/
│   │   │   │   ├── page.tsx        # Analytics dashboard
│   │   │   │   ├── agents/
│   │   │   │   │   └── page.tsx
│   │   │   │   ├── tasks/
│   │   │   │   │   └── page.tsx
│   │   │   │   └── usage/
│   │   │   │       └── page.tsx
│   │   │   │
│   │   │   ├── workspace/
│   │   │   │   ├── page.tsx        # Workspace home
│   │   │   │   ├── notes/
│   │   │   │   │   ├── page.tsx
│   │   │   │   │   └── [id]/
│   │   │   │   │       └── page.tsx
│   │   │   │   └── boards/
│   │   │   │       ├── page.tsx
│   │   │   │       └── [id]/
│   │   │   │           └── page.tsx
│   │   │   │
│   │   │   └── settings/
│   │   │       ├── page.tsx        # Settings overview
│   │   │       ├── profile/
│   │   │       │   └── page.tsx
│   │   │       ├── organization/
│   │   │       │   └── page.tsx
│   │   │       ├── team/
│   │   │       │   └── page.tsx
│   │   │       ├── billing/
│   │   │       │   └── page.tsx
│   │   │       └── notifications/
│   │   │           └── page.tsx
│   │   │
│   │   └── api/                    # API routes (if needed)
│   │       └── auth/
│   │           └── [...nextauth]/
│   │               └── route.ts
│   │
│   ├── components/                 # Shared components
│   │   ├── ui/                     # Base UI (shadcn/ui)
│   │   │   ├── accordion.tsx
│   │   │   ├── alert-dialog.tsx
│   │   │   ├── alert.tsx
│   │   │   ├── avatar.tsx
│   │   │   ├── badge.tsx
│   │   │   ├── button.tsx
│   │   │   ├── calendar.tsx
│   │   │   ├── card.tsx
│   │   │   ├── checkbox.tsx
│   │   │   ├── command.tsx
│   │   │   ├── dialog.tsx
│   │   │   ├── dropdown-menu.tsx
│   │   │   ├── form.tsx
│   │   │   ├── input.tsx
│   │   │   ├── label.tsx
│   │   │   ├── popover.tsx
│   │   │   ├── progress.tsx
│   │   │   ├── scroll-area.tsx
│   │   │   ├── select.tsx
│   │   │   ├── separator.tsx
│   │   │   ├── sheet.tsx
│   │   │   ├── skeleton.tsx
│   │   │   ├── slider.tsx
│   │   │   ├── switch.tsx
│   │   │   ├── table.tsx
│   │   │   ├── tabs.tsx
│   │   │   ├── textarea.tsx
│   │   │   ├── toast.tsx
│   │   │   ├── toaster.tsx
│   │   │   └── tooltip.tsx
│   │   │
│   │   ├── layout/                 # Layout components
│   │   │   ├── header.tsx
│   │   │   ├── sidebar.tsx
│   │   │   ├── footer.tsx
│   │   │   ├── nav-item.tsx
│   │   │   ├── user-menu.tsx
│   │   │   ├── org-switcher.tsx
│   │   │   ├── notification-bell.tsx
│   │   │   ├── command-menu.tsx
│   │   │   └── mobile-nav.tsx
│   │   │
│   │   ├── shared/                 # Shared components
│   │   │   ├── page-header.tsx
│   │   │   ├── page-loading.tsx
│   │   │   ├── empty-state.tsx
│   │   │   ├── error-boundary.tsx
│   │   │   ├── confirm-dialog.tsx
│   │   │   ├── search-input.tsx
│   │   │   ├── data-table.tsx
│   │   │   ├── pagination.tsx
│   │   │   ├── file-upload.tsx
│   │   │   ├── rich-text-editor.tsx
│   │   │   ├── code-editor.tsx
│   │   │   ├── date-picker.tsx
│   │   │   ├── date-range-picker.tsx
│   │   │   ├── copy-button.tsx
│   │   │   ├── status-badge.tsx
│   │   │   └── avatar-group.tsx
│   │   │
│   │   └── providers/              # Context providers
│   │       ├── query-provider.tsx
│   │       ├── theme-provider.tsx
│   │       ├── auth-provider.tsx
│   │       ├── websocket-provider.tsx
│   │       └── toast-provider.tsx
│   │
│   ├── features/                   # Feature modules
│   │   ├── auth/
│   │   │   ├── components/
│   │   │   │   ├── login-form.tsx
│   │   │   │   ├── register-form.tsx
│   │   │   │   ├── forgot-password-form.tsx
│   │   │   │   └── social-login-buttons.tsx
│   │   │   ├── hooks/
│   │   │   │   ├── use-auth.ts
│   │   │   │   └── use-session.ts
│   │   │   └── api/
│   │   │       └── auth.ts
│   │   │
│   │   ├── agents/
│   │   │   ├── components/
│   │   │   │   ├── agent-card.tsx
│   │   │   │   ├── agent-list.tsx
│   │   │   │   ├── agent-form.tsx
│   │   │   │   ├── agent-detail.tsx
│   │   │   │   ├── agent-status.tsx
│   │   │   │   ├── agent-logs.tsx
│   │   │   │   ├── agent-tools-config.tsx
│   │   │   │   ├── agent-permissions.tsx
│   │   │   │   ├── agent-templates.tsx
│   │   │   │   └── agent-graph-view.tsx
│   │   │   ├── hooks/
│   │   │   │   ├── use-agents.ts
│   │   │   │   ├── use-agent.ts
│   │   │   │   └── use-agent-mutations.ts
│   │   │   ├── api/
│   │   │   │   └── agents.ts
│   │   │   ├── types/
│   │   │   │   └── agent.ts
│   │   │   └── schemas/
│   │   │       └── agent.ts
│   │   │
│   │   ├── tasks/
│   │   │   ├── components/
│   │   │   │   ├── task-card.tsx
│   │   │   │   ├── task-list.tsx
│   │   │   │   ├── task-form.tsx
│   │   │   │   ├── task-detail.tsx
│   │   │   │   ├── task-status.tsx
│   │   │   │   ├── task-logs.tsx
│   │   │   │   ├── task-filters.tsx
│   │   │   │   └── task-timeline.tsx
│   │   │   ├── hooks/
│   │   │   │   ├── use-tasks.ts
│   │   │   │   ├── use-task.ts
│   │   │   │   └── use-task-mutations.ts
│   │   │   ├── api/
│   │   │   │   └── tasks.ts
│   │   │   └── types/
│   │   │       └── task.ts
│   │   │
│   │   ├── approvals/
│   │   │   ├── components/
│   │   │   │   ├── approval-card.tsx
│   │   │   │   ├── approval-list.tsx
│   │   │   │   ├── approval-detail.tsx
│   │   │   │   ├── approval-actions.tsx
│   │   │   │   └── approval-diff-view.tsx
│   │   │   ├── hooks/
│   │   │   │   └── use-approvals.ts
│   │   │   └── api/
│   │   │       └── approvals.ts
│   │   │
│   │   ├── products/
│   │   │   ├── components/
│   │   │   │   ├── product-card.tsx
│   │   │   │   ├── product-list.tsx
│   │   │   │   ├── product-form.tsx
│   │   │   │   ├── product-detail.tsx
│   │   │   │   └── competitor-config.tsx
│   │   │   ├── hooks/
│   │   │   │   └── use-products.ts
│   │   │   └── api/
│   │   │       └── products.ts
│   │   │
│   │   ├── knowledge/
│   │   │   ├── components/
│   │   │   │   ├── document-list.tsx
│   │   │   │   ├── document-upload.tsx
│   │   │   │   ├── document-viewer.tsx
│   │   │   │   ├── document-editor.tsx
│   │   │   │   ├── search-interface.tsx
│   │   │   │   └── knowledge-graph.tsx
│   │   │   ├── hooks/
│   │   │   │   └── use-documents.ts
│   │   │   └── api/
│   │   │       └── documents.ts
│   │   │
│   │   ├── integrations/
│   │   │   ├── components/
│   │   │   │   ├── integration-card.tsx
│   │   │   │   ├── integration-list.tsx
│   │   │   │   ├── integration-connect.tsx
│   │   │   │   └── integration-status.tsx
│   │   │   ├── hooks/
│   │   │   │   └── use-integrations.ts
│   │   │   └── api/
│   │   │       └── integrations.ts
│   │   │
│   │   ├── schedules/
│   │   │   ├── components/
│   │   │   │   ├── schedule-card.tsx
│   │   │   │   ├── schedule-list.tsx
│   │   │   │   ├── schedule-form.tsx
│   │   │   │   └── cron-builder.tsx
│   │   │   ├── hooks/
│   │   │   │   └── use-schedules.ts
│   │   │   └── api/
│   │   │       └── schedules.ts
│   │   │
│   │   ├── analytics/
│   │   │   ├── components/
│   │   │   │   ├── dashboard-stats.tsx
│   │   │   │   ├── agent-performance.tsx
│   │   │   │   ├── task-chart.tsx
│   │   │   │   ├── usage-metrics.tsx
│   │   │   │   └── report-generator.tsx
│   │   │   ├── hooks/
│   │   │   │   └── use-analytics.ts
│   │   │   └── api/
│   │   │       └── analytics.ts
│   │   │
│   │   ├── workspace/
│   │   │   ├── components/
│   │   │   │   ├── note-editor.tsx
│   │   │   │   ├── note-list.tsx
│   │   │   │   ├── kanban-board.tsx
│   │   │   │   ├── kanban-column.tsx
│   │   │   │   └── kanban-card.tsx
│   │   │   └── hooks/
│   │   │       ├── use-notes.ts
│   │   │       └── use-boards.ts
│   │   │
│   │   ├── notifications/
│   │   │   ├── components/
│   │   │   │   ├── notification-list.tsx
│   │   │   │   ├── notification-item.tsx
│   │   │   │   └── notification-settings.tsx
│   │   │   ├── hooks/
│   │   │   │   └── use-notifications.ts
│   │   │   └── api/
│   │   │       └── notifications.ts
│   │   │
│   │   ├── settings/
│   │   │   ├── components/
│   │   │   │   ├── profile-form.tsx
│   │   │   │   ├── org-settings-form.tsx
│   │   │   │   ├── team-management.tsx
│   │   │   │   ├── invite-member.tsx
│   │   │   │   ├── billing-info.tsx
│   │   │   │   └── api-keys.tsx
│   │   │   └── hooks/
│   │   │       └── use-settings.ts
│   │   │
│   │   └── dashboard/
│   │       ├── components/
│   │       │   ├── overview-stats.tsx
│   │       │   ├── recent-activity.tsx
│   │       │   ├── agent-overview.tsx
│   │       │   ├── task-summary.tsx
│   │       │   ├── pending-approvals.tsx
│   │       │   └── quick-actions.tsx
│   │       └── hooks/
│   │           └── use-dashboard.ts
│   │
│   ├── lib/                        # Utilities & Services
│   │   ├── api/
│   │   │   ├── client.ts           # Axios instance
│   │   │   ├── interceptors.ts     # Request/response interceptors
│   │   │   └── types.ts            # API types
│   │   │
│   │   ├── websocket/
│   │   │   ├── client.ts           # Socket.io client
│   │   │   ├── events.ts           # Event types
│   │   │   └── hooks.ts            # WebSocket hooks
│   │   │
│   │   ├── auth/
│   │   │   ├── session.ts          # Session management
│   │   │   ├── tokens.ts           # Token handling
│   │   │   └── guards.ts           # Route guards
│   │   │
│   │   ├── utils/
│   │   │   ├── cn.ts               # Class name utility
│   │   │   ├── format.ts           # Formatters (date, number)
│   │   │   ├── validation.ts       # Validation helpers
│   │   │   ├── storage.ts          # Local storage
│   │   │   └── helpers.ts          # General helpers
│   │   │
│   │   └── constants/
│   │       ├── routes.ts           # Route constants
│   │       ├── api-routes.ts       # API endpoint constants
│   │       └── config.ts           # App config
│   │
│   ├── hooks/                      # Global hooks
│   │   ├── use-debounce.ts
│   │   ├── use-local-storage.ts
│   │   ├── use-media-query.ts
│   │   ├── use-mounted.ts
│   │   ├── use-click-outside.ts
│   │   ├── use-keyboard-shortcut.ts
│   │   └── use-copy-to-clipboard.ts
│   │
│   ├── stores/                     # Zustand stores
│   │   ├── auth-store.ts
│   │   ├── org-store.ts
│   │   ├── ui-store.ts
│   │   └── notification-store.ts
│   │
│   ├── types/                      # Global types
│   │   ├── api.ts
│   │   ├── auth.ts
│   │   ├── common.ts
│   │   └── index.ts
│   │
│   └── config/                     # Configuration
│       ├── site.ts                 # Site metadata
│       ├── navigation.ts           # Navigation config
│       └── env.ts                  # Environment config
│
├── tests/                          # Tests
│   ├── setup.ts
│   ├── mocks/
│   │   ├── handlers.ts
│   │   └── server.ts
│   ├── unit/
│   ├── integration/
│   └── e2e/
│
└── .storybook/                     # Storybook config
    ├── main.ts
    └── preview.ts
```

---

# 4. App Router & Pages

## Complete Route Map

### Public Routes (No Auth)


| Route              | Page     | Description            |
| ------------------ | -------- | ---------------------- |
| `/`                | Landing  | Marketing homepage     |
| `/pricing`         | Pricing  | Pricing plans          |
| `/features`        | Features | Feature showcase       |
| `/about`           | About    | Company info           |
| `/login`           | Login    | Sign in                |
| `/register`        | Register | Sign up                |
| `/forgot-password` | Forgot   | Password reset request |
| `/reset-password`  | Reset    | Password reset form    |


### Dashboard Routes (Auth Required)


| Route                               | Page            | Description        |
| ----------------------------------- | --------------- | ------------------ |
| `/dashboard`                        | Dashboard       | Main dashboard     |
| `/agents`                           | Agents          | Agent list         |
| `/agents/new`                       | New Agent       | Create agent       |
| `/agents/[id]`                      | Agent Detail    | Agent overview     |
| `/agents/[id]/edit`                 | Edit Agent      | Edit configuration |
| `/agents/[id]/logs`                 | Agent Logs      | Execution logs     |
| `/agents/[id]/settings`             | Agent Settings  | Agent settings     |
| `/tasks`                            | Tasks           | Task list          |
| `/tasks/[id]`                       | Task Detail     | Task details       |
| `/approvals`                        | Approvals       | Approval queue     |
| `/approvals/[id]`                   | Approval Detail | Approval details   |
| `/products`                         | Products        | Product list       |
| `/products/new`                     | New Product     | Create product     |
| `/products/[id]`                    | Product Detail  | Product overview   |
| `/products/[id]/edit`               | Edit Product    | Edit product       |
| `/knowledge`                        | Knowledge       | Document list      |
| `/knowledge/new`                    | Upload Doc      | Upload document    |
| `/knowledge/[id]`                   | Document        | View document      |
| `/integrations`                     | Integrations    | Integration list   |
| `/integrations/[provider]/callback` | OAuth Callback  | OAuth redirect     |
| `/schedules`                        | Schedules       | Schedule list      |
| `/schedules/new`                    | New Schedule    | Create schedule    |
| `/analytics`                        | Analytics       | Analytics overview |
| `/analytics/agents`                 | Agent Analytics | Agent metrics      |
| `/analytics/tasks`                  | Task Analytics  | Task metrics       |
| `/analytics/usage`                  | Usage           | Usage/cost metrics |
| `/workspace`                        | Workspace       | Workspace home     |
| `/workspace/notes`                  | Notes           | Note list          |
| `/workspace/notes/[id]`             | Note            | View/edit note     |
| `/workspace/boards`                 | Boards          | Kanban boards      |
| `/workspace/boards/[id]`            | Board           | View board         |
| `/settings`                         | Settings        | Settings overview  |
| `/settings/profile`                 | Profile         | User profile       |
| `/settings/organization`            | Organization    | Org settings       |
| `/settings/team`                    | Team            | Team management    |
| `/settings/billing`                 | Billing         | Billing info       |
| `/settings/notifications`           | Notifications   | Notification prefs |


---

## Page Structure Example

### Dashboard Page (src/app/(dashboard)/dashboard/page.tsx)

```tsx
import { Metadata } from "next";
import { Suspense } from "react";
import { PageHeader } from "@/components/shared/page-header";
import { OverviewStats } from "@/features/dashboard/components/overview-stats";
import { RecentActivity } from "@/features/dashboard/components/recent-activity";
import { AgentOverview } from "@/features/dashboard/components/agent-overview";
import { PendingApprovals } from "@/features/dashboard/components/pending-approvals";
import { QuickActions } from "@/features/dashboard/components/quick-actions";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata: Metadata = {
  title: "Dashboard | MACP",
  description: "Your multi-agentic company platform dashboard",
};

export default function DashboardPage() {
  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Dashboard"
        description="Overview of your AI agents and operations"
      />
      
      {/* Quick Actions */}
      <QuickActions />
      
      {/* Stats Grid */}
      <Suspense fallback={<StatsSkeletion />}>
        <OverviewStats />
      </Suspense>
      
      {/* Main Content Grid */}
      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        {/* Recent Activity */}
        <div className="lg:col-span-2">
          <Suspense fallback={<Skeleton className="h-[400px]" />}>
            <RecentActivity />
          </Suspense>
        </div>
        
        {/* Pending Approvals */}
        <div>
          <Suspense fallback={<Skeleton className="h-[400px]" />}>
            <PendingApprovals />
          </Suspense>
        </div>
      </div>
      
      {/* Agent Overview */}
      <Suspense fallback={<Skeleton className="h-[300px]" />}>
        <AgentOverview />
      </Suspense>
    </div>
  );
}

function StatsSkeletion() {
  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
      {Array.from({ length: 4 }).map((_, i) => (
        <Skeleton key={i} className="h-[120px]" />
      ))}
    </div>
  );
}
```

### Dashboard Layout (src/app/(dashboard)/layout.tsx)

```tsx
import { redirect } from "next/navigation";
import { getSession } from "@/lib/auth/session";
import { Sidebar } from "@/components/layout/sidebar";
import { Header } from "@/components/layout/header";
import { WebSocketProvider } from "@/components/providers/websocket-provider";

export default async function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const session = await getSession();
  
  if (!session) {
    redirect("/login");
  }
  
  return (
    <WebSocketProvider>
      <div className="flex min-h-screen">
        {/* Sidebar */}
        <Sidebar />
        
        {/* Main Content */}
        <div className="flex flex-1 flex-col">
          <Header />
          <main className="flex-1 overflow-auto bg-gray-50 dark:bg-gray-900">
            <div className="container mx-auto p-6">
              {children}
            </div>
          </main>
        </div>
      </div>
    </WebSocketProvider>
  );
}
```

---

# 5. Component Architecture

## Component Categories

### 1. UI Components (Primitives)

Base building blocks from shadcn/ui:

```tsx
// src/components/ui/button.tsx
import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils/cn";

const buttonVariants = cva(
  "inline-flex items-center justify-center whitespace-nowrap rounded-md text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        default: "bg-primary text-primary-foreground shadow hover:bg-primary/90",
        destructive: "bg-destructive text-destructive-foreground shadow-sm hover:bg-destructive/90",
        outline: "border border-input bg-background shadow-sm hover:bg-accent hover:text-accent-foreground",
        secondary: "bg-secondary text-secondary-foreground shadow-sm hover:bg-secondary/80",
        ghost: "hover:bg-accent hover:text-accent-foreground",
        link: "text-primary underline-offset-4 hover:underline",
      },
      size: {
        default: "h-9 px-4 py-2",
        sm: "h-8 rounded-md px-3 text-xs",
        lg: "h-10 rounded-md px-8",
        icon: "h-9 w-9",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
  loading?: boolean;
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, loading, children, disabled, ...props }, ref) => {
    const Comp = asChild ? Slot : "button";
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        disabled={disabled || loading}
        {...props}
      >
        {loading ? (
          <>
            <svg
              className="mr-2 h-4 w-4 animate-spin"
              xmlns="http://www.w3.org/2000/svg"
              fill="none"
              viewBox="0 0 24 24"
            >
              <circle
                className="opacity-25"
                cx="12"
                cy="12"
                r="10"
                stroke="currentColor"
                strokeWidth="4"
              />
              <path
                className="opacity-75"
                fill="currentColor"
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
              />
            </svg>
            Loading...
          </>
        ) : (
          children
        )}
      </Comp>
    );
  }
);
Button.displayName = "Button";

export { Button, buttonVariants };
```

### 2. Shared Components

Reusable across features:

```tsx
// src/components/shared/data-table.tsx
"use client";

import {
  ColumnDef,
  flexRender,
  getCoreRowModel,
  useReactTable,
  getPaginationRowModel,
  getSortedRowModel,
  getFilteredRowModel,
  SortingState,
  ColumnFiltersState,
} from "@tanstack/react-table";
import { useState } from "react";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";

interface DataTableProps<TData, TValue> {
  columns: ColumnDef<TData, TValue>[];
  data: TData[];
  isLoading?: boolean;
  searchKey?: string;
  searchPlaceholder?: string;
}

export function DataTable<TData, TValue>({
  columns,
  data,
  isLoading,
  searchKey,
  searchPlaceholder = "Search...",
}: DataTableProps<TData, TValue>) {
  const [sorting, setSorting] = useState<SortingState>([]);
  const [columnFilters, setColumnFilters] = useState<ColumnFiltersState>([]);

  const table = useReactTable({
    data,
    columns,
    getCoreRowModel: getCoreRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    onSortingChange: setSorting,
    onColumnFiltersChange: setColumnFilters,
    state: {
      sorting,
      columnFilters,
    },
  });

  if (isLoading) {
    return <DataTableSkeleton columns={columns.length} />;
  }

  return (
    <div className="space-y-4">
      {/* Search */}
      {searchKey && (
        <Input
          placeholder={searchPlaceholder}
          value={(table.getColumn(searchKey)?.getFilterValue() as string) ?? ""}
          onChange={(event) =>
            table.getColumn(searchKey)?.setFilterValue(event.target.value)
          }
          className="max-w-sm"
        />
      )}

      {/* Table */}
      <div className="rounded-md border">
        <Table>
          <TableHeader>
            {table.getHeaderGroups().map((headerGroup) => (
              <TableRow key={headerGroup.id}>
                {headerGroup.headers.map((header) => (
                  <TableHead key={header.id}>
                    {header.isPlaceholder
                      ? null
                      : flexRender(
                          header.column.columnDef.header,
                          header.getContext()
                        )}
                  </TableHead>
                ))}
              </TableRow>
            ))}
          </TableHeader>
          <TableBody>
            {table.getRowModel().rows?.length ? (
              table.getRowModel().rows.map((row) => (
                <TableRow
                  key={row.id}
                  data-state={row.getIsSelected() && "selected"}
                >
                  {row.getVisibleCells().map((cell) => (
                    <TableCell key={cell.id}>
                      {flexRender(
                        cell.column.columnDef.cell,
                        cell.getContext()
                      )}
                    </TableCell>
                  ))}
                </TableRow>
              ))
            ) : (
              <TableRow>
                <TableCell
                  colSpan={columns.length}
                  className="h-24 text-center"
                >
                  No results.
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between">
        <div className="text-sm text-muted-foreground">
          {table.getFilteredRowModel().rows.length} row(s)
        </div>
        <div className="flex items-center space-x-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => table.previousPage()}
            disabled={!table.getCanPreviousPage()}
          >
            Previous
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => table.nextPage()}
            disabled={!table.getCanNextPage()}
          >
            Next
          </Button>
        </div>
      </div>
    </div>
  );
}

function DataTableSkeleton({ columns }: { columns: number }) {
  return (
    <div className="space-y-4">
      <Skeleton className="h-10 w-[250px]" />
      <div className="rounded-md border">
        <div className="p-4 space-y-4">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="flex space-x-4">
              {Array.from({ length: columns }).map((_, j) => (
                <Skeleton key={j} className="h-8 flex-1" />
              ))}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
```

### 3. Feature Components

Feature-specific components:

```tsx
// src/features/agents/components/agent-card.tsx
"use client";

import Link from "next/link";
import { Agent, AgentStatus } from "@/features/agents/types/agent";
import { Card, CardContent, CardFooter, CardHeader } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { MoreHorizontal, Play, Pause, Settings, Trash } from "lucide-react";
import { AgentStatusBadge } from "./agent-status";
import { useAgentMutations } from "../hooks/use-agent-mutations";

interface AgentCardProps {
  agent: Agent;
}

export function AgentCard({ agent }: AgentCardProps) {
  const { startAgent, stopAgent, deleteAgent, isLoading } = useAgentMutations();

  const handleStart = () => startAgent(agent.id);
  const handleStop = () => stopAgent(agent.id);
  const handleDelete = () => {
    if (confirm("Are you sure you want to delete this agent?")) {
      deleteAgent(agent.id);
    }
  };

  return (
    <Card className="flex flex-col">
      <CardHeader className="flex flex-row items-start justify-between space-y-0">
        <div>
          <Link
            href={`/agents/${agent.id}`}
            className="font-semibold hover:underline"
          >
            {agent.name}
          </Link>
          <p className="text-sm text-muted-foreground mt-1">
            {agent.description || "No description"}
          </p>
        </div>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="icon">
              <MoreHorizontal className="h-4 w-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuItem asChild>
              <Link href={`/agents/${agent.id}/settings`}>
                <Settings className="mr-2 h-4 w-4" />
                Settings
              </Link>
            </DropdownMenuItem>
            <DropdownMenuItem
              onClick={handleDelete}
              className="text-destructive"
            >
              <Trash className="mr-2 h-4 w-4" />
              Delete
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </CardHeader>

      <CardContent className="flex-1">
        <div className="flex flex-wrap gap-2">
          <Badge variant="outline">{agent.category}</Badge>
          <Badge variant="secondary">{agent.type}</Badge>
        </div>
        
        <div className="mt-4 space-y-2 text-sm">
          <div className="flex justify-between">
            <span className="text-muted-foreground">Model:</span>
            <span>{agent.model}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">Tools:</span>
            <span>{agent.tools.length} configured</span>
          </div>
        </div>
      </CardContent>

      <CardFooter className="flex items-center justify-between border-t pt-4">
        <AgentStatusBadge status={agent.status} />
        
        {agent.status === AgentStatus.RUNNING ? (
          <Button
            size="sm"
            variant="outline"
            onClick={handleStop}
            disabled={isLoading}
          >
            <Pause className="mr-2 h-4 w-4" />
            Stop
          </Button>
        ) : (
          <Button
            size="sm"
            onClick={handleStart}
            disabled={isLoading || agent.status === AgentStatus.DISABLED}
          >
            <Play className="mr-2 h-4 w-4" />
            Start
          </Button>
        )}
      </CardFooter>
    </Card>
  );
}
```

---

# 6. State Management

## State Management Strategy

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           STATE MANAGEMENT                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐        │
│  │   Server State  │    │   Client State  │    │    URL State    │        │
│  │                 │    │                 │    │                 │        │
│  │  TanStack Query │    │    Zustand      │    │      nuqs       │        │
│  │                 │    │                 │    │                 │        │
│  │  - API data     │    │  - UI state     │    │  - Filters      │        │
│  │  - Caching      │    │  - Auth state   │    │  - Pagination   │        │
│  │  - Mutations    │    │  - Theme        │    │  - Search       │        │
│  │  - Refetching   │    │  - Modals       │    │  - Sort         │        │
│  └─────────────────┘    └─────────────────┘    └─────────────────┘        │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Zustand Stores

### Auth Store

```tsx
// src/stores/auth-store.ts
import { create } from "zustand";
import { persist } from "zustand/middleware";
import { immer } from "zustand/middleware/immer";

export interface User {
  id: string;
  email: string;
  fullName: string;
  avatarUrl?: string;
}

interface AuthState {
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}

interface AuthActions {
  setUser: (user: User | null) => void;
  setTokens: (accessToken: string, refreshToken: string) => void;
  clearAuth: () => void;
  setLoading: (loading: boolean) => void;
}

export const useAuthStore = create<AuthState & AuthActions>()(
  persist(
    immer((set) => ({
      // State
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
      isLoading: true,

      // Actions
      setUser: (user) =>
        set((state) => {
          state.user = user;
          state.isAuthenticated = !!user;
        }),

      setTokens: (accessToken, refreshToken) =>
        set((state) => {
          state.accessToken = accessToken;
          state.refreshToken = refreshToken;
        }),

      clearAuth: () =>
        set((state) => {
          state.user = null;
          state.accessToken = null;
          state.refreshToken = null;
          state.isAuthenticated = false;
        }),

      setLoading: (loading) =>
        set((state) => {
          state.isLoading = loading;
        }),
    })),
    {
      name: "auth-storage",
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
      }),
    }
  )
);
```

### Organization Store

```tsx
// src/stores/org-store.ts
import { create } from "zustand";
import { persist } from "zustand/middleware";

export interface Organization {
  id: string;
  name: string;
  slug: string;
  plan: string;
  role: string;
}

interface OrgState {
  organizations: Organization[];
  currentOrg: Organization | null;
}

interface OrgActions {
  setOrganizations: (orgs: Organization[]) => void;
  setCurrentOrg: (org: Organization | null) => void;
  switchOrg: (orgId: string) => void;
}

export const useOrgStore = create<OrgState & OrgActions>()(
  persist(
    (set, get) => ({
      organizations: [],
      currentOrg: null,

      setOrganizations: (orgs) => {
        set({ organizations: orgs });
        // Auto-select first org if none selected
        if (!get().currentOrg && orgs.length > 0) {
          set({ currentOrg: orgs[0] });
        }
      },

      setCurrentOrg: (org) => set({ currentOrg: org }),

      switchOrg: (orgId) => {
        const org = get().organizations.find((o) => o.id === orgId);
        if (org) {
          set({ currentOrg: org });
        }
      },
    }),
    {
      name: "org-storage",
      partialize: (state) => ({
        currentOrg: state.currentOrg,
      }),
    }
  )
);
```

### UI Store

```tsx
// src/stores/ui-store.ts
import { create } from "zustand";

interface UIState {
  sidebarOpen: boolean;
  commandMenuOpen: boolean;
  theme: "light" | "dark" | "system";
}

interface UIActions {
  toggleSidebar: () => void;
  setSidebarOpen: (open: boolean) => void;
  toggleCommandMenu: () => void;
  setTheme: (theme: UIState["theme"]) => void;
}

export const useUIStore = create<UIState & UIActions>((set) => ({
  sidebarOpen: true,
  commandMenuOpen: false,
  theme: "system",

  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
  setSidebarOpen: (open) => set({ sidebarOpen: open }),
  toggleCommandMenu: () =>
    set((state) => ({ commandMenuOpen: !state.commandMenuOpen })),
  setTheme: (theme) => set({ theme }),
}));
```

---

# 7. API Client & Data Fetching

## Axios Client Setup

```tsx
// src/lib/api/client.ts
import axios, { AxiosError, AxiosRequestConfig, AxiosResponse } from "axios";
import { useAuthStore } from "@/stores/auth-store";
import { useOrgStore } from "@/stores/org-store";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// Create axios instance
export const apiClient = axios.create({
  baseURL: `${API_URL}/api/v1`,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 30000,
});

// Request interceptor
apiClient.interceptors.request.use(
  (config) => {
    // Add auth token
    const accessToken = useAuthStore.getState().accessToken;
    if (accessToken) {
      config.headers.Authorization = `Bearer ${accessToken}`;
    }

    // Add org header
    const currentOrg = useOrgStore.getState().currentOrg;
    if (currentOrg) {
      config.headers["X-Org-ID"] = currentOrg.id;
    }

    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor
apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as AxiosRequestConfig & {
      _retry?: boolean;
    };

    // Handle 401 - try to refresh token
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        const refreshToken = useAuthStore.getState().refreshToken;
        if (!refreshToken) {
          throw new Error("No refresh token");
        }

        const response = await axios.post(`${API_URL}/api/v1/auth/refresh`, {
          refreshToken,
        });

        const { accessToken, refreshToken: newRefreshToken } = response.data;
        useAuthStore.getState().setTokens(accessToken, newRefreshToken);

        // Retry original request
        return apiClient(originalRequest);
      } catch (refreshError) {
        // Refresh failed - logout
        useAuthStore.getState().clearAuth();
        window.location.href = "/login";
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

// Type-safe API methods
export const api = {
  get: <T>(url: string, config?: AxiosRequestConfig) =>
    apiClient.get<T>(url, config).then((res) => res.data),

  post: <T>(url: string, data?: unknown, config?: AxiosRequestConfig) =>
    apiClient.post<T>(url, data, config).then((res) => res.data),

  put: <T>(url: string, data?: unknown, config?: AxiosRequestConfig) =>
    apiClient.put<T>(url, data, config).then((res) => res.data),

  patch: <T>(url: string, data?: unknown, config?: AxiosRequestConfig) =>
    apiClient.patch<T>(url, data, config).then((res) => res.data),

  delete: <T>(url: string, config?: AxiosRequestConfig) =>
    apiClient.delete<T>(url, config).then((res) => res.data),
};
```

## React Query Setup

```tsx
// src/components/providers/query-provider.tsx
"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ReactQueryDevtools } from "@tanstack/react-query-devtools";
import { useState } from "react";

export function QueryProvider({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 60 * 1000, // 1 minute
            gcTime: 5 * 60 * 1000, // 5 minutes (formerly cacheTime)
            retry: 1,
            refetchOnWindowFocus: false,
          },
          mutations: {
            retry: 0,
          },
        },
      })
  );

  return (
    <QueryClientProvider client={queryClient}>
      {children}
      <ReactQueryDevtools initialIsOpen={false} />
    </QueryClientProvider>
  );
}
```

## Feature API & Hooks Example

```tsx
// src/features/agents/api/agents.ts
import { api } from "@/lib/api/client";
import { Agent, AgentCreate, AgentUpdate, AgentListResponse } from "../types/agent";

export const agentsApi = {
  // List agents
  list: (params?: { page?: number; limit?: number; category?: string }) =>
    api.get<AgentListResponse>("/agents", { params }),

  // Get single agent
  get: (id: string) => api.get<Agent>(`/agents/${id}`),

  // Create agent
  create: (data: AgentCreate) => api.post<Agent>("/agents", data),

  // Update agent
  update: (id: string, data: AgentUpdate) => api.put<Agent>(`/agents/${id}`, data),

  // Delete agent
  delete: (id: string) => api.delete(`/agents/${id}`),

  // Start agent
  start: (id: string) => api.post<Agent>(`/agents/${id}/start`),

  // Stop agent
  stop: (id: string) => api.post<Agent>(`/agents/${id}/stop`),

  // Get agent logs
  getLogs: (id: string, params?: { page?: number; limit?: number }) =>
    api.get(`/agents/${id}/logs`, { params }),
};

// src/features/agents/hooks/use-agents.ts
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { agentsApi } from "../api/agents";

export const agentKeys = {
  all: ["agents"] as const,
  lists: () => [...agentKeys.all, "list"] as const,
  list: (filters: Record<string, unknown>) => [...agentKeys.lists(), filters] as const,
  details: () => [...agentKeys.all, "detail"] as const,
  detail: (id: string) => [...agentKeys.details(), id] as const,
};

export function useAgents(params?: { page?: number; category?: string }) {
  return useQuery({
    queryKey: agentKeys.list(params ?? {}),
    queryFn: () => agentsApi.list(params),
  });
}

export function useAgent(id: string) {
  return useQuery({
    queryKey: agentKeys.detail(id),
    queryFn: () => agentsApi.get(id),
    enabled: !!id,
  });
}

// src/features/agents/hooks/use-agent-mutations.ts
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { agentsApi } from "../api/agents";
import { agentKeys } from "./use-agents";
import { AgentCreate, AgentUpdate } from "../types/agent";

export function useAgentMutations() {
  const queryClient = useQueryClient();

  const createAgent = useMutation({
    mutationFn: (data: AgentCreate) => agentsApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: agentKeys.lists() });
      toast.success("Agent created successfully");
    },
    onError: (error: Error) => {
      toast.error(`Failed to create agent: ${error.message}`);
    },
  });

  const updateAgent = useMutation({
    mutationFn: ({ id, data }: { id: string; data: AgentUpdate }) =>
      agentsApi.update(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: agentKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: agentKeys.lists() });
      toast.success("Agent updated successfully");
    },
    onError: (error: Error) => {
      toast.error(`Failed to update agent: ${error.message}`);
    },
  });

  const deleteAgent = useMutation({
    mutationFn: (id: string) => agentsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: agentKeys.lists() });
      toast.success("Agent deleted successfully");
    },
    onError: (error: Error) => {
      toast.error(`Failed to delete agent: ${error.message}`);
    },
  });

  const startAgent = useMutation({
    mutationFn: (id: string) => agentsApi.start(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: agentKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: agentKeys.lists() });
      toast.success("Agent started");
    },
    onError: (error: Error) => {
      toast.error(`Failed to start agent: ${error.message}`);
    },
  });

  const stopAgent = useMutation({
    mutationFn: (id: string) => agentsApi.stop(id),
    onSuccess: (_, id) => {
      queryClient.invalidateQueries({ queryKey: agentKeys.detail(id) });
      queryClient.invalidateQueries({ queryKey: agentKeys.lists() });
      toast.success("Agent stopped");
    },
    onError: (error: Error) => {
      toast.error(`Failed to stop agent: ${error.message}`);
    },
  });

  return {
    createAgent: createAgent.mutate,
    updateAgent: updateAgent.mutate,
    deleteAgent: deleteAgent.mutate,
    startAgent: startAgent.mutate,
    stopAgent: stopAgent.mutate,
    isLoading:
      createAgent.isPending ||
      updateAgent.isPending ||
      deleteAgent.isPending ||
      startAgent.isPending ||
      stopAgent.isPending,
  };
}
```

---

# 8. Authentication Flow

## Auth Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         AUTHENTICATION FLOW                                  │
└─────────────────────────────────────────────────────────────────────────────┘

                                    USER
                                      │
                                      ▼
                        ┌─────────────────────────┐
                        │      Login Page         │
                        │  (Email + Password)     │
                        └────────────┬────────────┘
                                     │
                                     ▼
                        ┌─────────────────────────┐
                        │   POST /auth/login      │
                        └────────────┬────────────┘
                                     │
                     ┌───────────────┴───────────────┐
                     │                               │
                     ▼                               ▼
            ┌────────────────┐              ┌────────────────┐
            │    Success     │              │    Failure     │
            │                │              │                │
            │ - accessToken  │              │ - Show error   │
            │ - refreshToken │              │ - Stay on page │
            │ - user data    │              └────────────────┘
            └───────┬────────┘
                    │
                    ▼
        ┌───────────────────────┐
        │  Store in Zustand +   │
        │  localStorage         │
        └───────────┬───────────┘
                    │
                    ▼
        ┌───────────────────────┐
        │  Redirect to          │
        │  /dashboard           │
        └───────────────────────┘

                    ┌─────────────────────────┐
                    │   PROTECTED REQUEST     │
                    └────────────┬────────────┘
                                 │
                                 ▼
                    ┌─────────────────────────┐
                    │  Axios Interceptor      │
                    │  adds Bearer token      │
                    └────────────┬────────────┘
                                 │
                     ┌───────────┴───────────┐
                     │                       │
                     ▼                       ▼
            ┌────────────────┐      ┌────────────────┐
            │   200 OK       │      │   401 Unauth   │
            │   Return data  │      │                │
            └────────────────┘      └───────┬────────┘
                                            │
                                            ▼
                               ┌─────────────────────────┐
                               │  Try refresh token      │
                               │  POST /auth/refresh     │
                               └────────────┬────────────┘
                                            │
                                ┌───────────┴───────────┐
                                │                       │
                                ▼                       ▼
                       ┌────────────────┐      ┌────────────────┐
                       │   Success      │      │   Failure      │
                       │   New tokens   │      │   Logout       │
                       │   Retry req    │      │   → /login     │
                       └────────────────┘      └────────────────┘
```

## Auth Provider

```tsx
// src/components/providers/auth-provider.tsx
"use client";

import { createContext, useContext, useEffect, ReactNode } from "react";
import { useRouter, usePathname } from "next/navigation";
import { useAuthStore } from "@/stores/auth-store";
import { useOrgStore } from "@/stores/org-store";
import { api } from "@/lib/api/client";

interface AuthContextType {
  isAuthenticated: boolean;
  isLoading: boolean;
  user: User | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  register: (data: RegisterData) => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const PUBLIC_ROUTES = ["/login", "/register", "/forgot-password", "/reset-password"];

export function AuthProvider({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const {
    user,
    accessToken,
    isAuthenticated,
    isLoading,
    setUser,
    setTokens,
    clearAuth,
    setLoading,
  } = useAuthStore();
  const { setOrganizations } = useOrgStore();

  // Check auth on mount
  useEffect(() => {
    const initAuth = async () => {
      if (!accessToken) {
        setLoading(false);
        return;
      }

      try {
        // Fetch current user
        const userData = await api.get<User>("/auth/me");
        setUser(userData);

        // Fetch user's organizations
        const orgs = await api.get<Organization[]>("/organizations");
        setOrganizations(orgs);
      } catch (error) {
        // Token invalid
        clearAuth();
      } finally {
        setLoading(false);
      }
    };

    initAuth();
  }, []);

  // Route protection
  useEffect(() => {
    if (isLoading) return;

    const isPublicRoute = PUBLIC_ROUTES.some((route) =>
      pathname.startsWith(route)
    );

    if (!isAuthenticated && !isPublicRoute) {
      router.push(`/login?redirect=${encodeURIComponent(pathname)}`);
    }

    if (isAuthenticated && isPublicRoute) {
      router.push("/dashboard");
    }
  }, [isAuthenticated, isLoading, pathname]);

  const login = async (email: string, password: string) => {
    const response = await api.post<{
      accessToken: string;
      refreshToken: string;
      user: User;
    }>("/auth/login", { email, password });

    setTokens(response.accessToken, response.refreshToken);
    setUser(response.user);

    // Fetch organizations
    const orgs = await api.get<Organization[]>("/organizations");
    setOrganizations(orgs);

    // Redirect
    const params = new URLSearchParams(window.location.search);
    const redirect = params.get("redirect") || "/dashboard";
    router.push(redirect);
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } catch {
      // Ignore logout errors
    }
    clearAuth();
    router.push("/login");
  };

  const register = async (data: RegisterData) => {
    const response = await api.post<{
      accessToken: string;
      refreshToken: string;
      user: User;
    }>("/auth/register", data);

    setTokens(response.accessToken, response.refreshToken);
    setUser(response.user);
    router.push("/dashboard");
  };

  return (
    <AuthContext.Provider
      value={{
        isAuthenticated,
        isLoading,
        user,
        login,
        logout,
        register,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
```

---

# 9. Real-time Updates (WebSocket)

## WebSocket Client

```tsx
// src/lib/websocket/client.ts
import { io, Socket } from "socket.io-client";
import { useAuthStore } from "@/stores/auth-store";
import { useOrgStore } from "@/stores/org-store";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || "http://localhost:8000";

let socket: Socket | null = null;

export function getSocket(): Socket | null {
  return socket;
}

export function connectSocket(): Socket {
  if (socket?.connected) {
    return socket;
  }

  const accessToken = useAuthStore.getState().accessToken;
  const orgId = useOrgStore.getState().currentOrg?.id;

  if (!accessToken || !orgId) {
    throw new Error("Cannot connect: missing auth or org");
  }

  socket = io(WS_URL, {
    path: "/ws",
    auth: {
      token: accessToken,
    },
    query: {
      orgId,
    },
    transports: ["websocket"],
    reconnection: true,
    reconnectionAttempts: 5,
    reconnectionDelay: 1000,
  });

  socket.on("connect", () => {
    console.log("WebSocket connected");
  });

  socket.on("disconnect", (reason) => {
    console.log("WebSocket disconnected:", reason);
  });

  socket.on("connect_error", (error) => {
    console.error("WebSocket error:", error);
  });

  return socket;
}

export function disconnectSocket() {
  if (socket) {
    socket.disconnect();
    socket = null;
  }
}

// Event types
export interface WebSocketEvents {
  // Agent events
  "agent.status_changed": { agentId: string; status: string };
  "agent.error": { agentId: string; error: string };
  
  // Task events
  "task.created": { taskId: string; agentId: string };
  "task.updated": { taskId: string; status: string };
  "task.completed": { taskId: string; result: unknown };
  "task.failed": { taskId: string; error: string };
  
  // Approval events
  "approval.needed": { approvalId: string; agentId: string };
  "approval.completed": { approvalId: string; decision: string };
  
  // Notification events
  "notification.new": { notification: Notification };
}
```

## WebSocket Provider

```tsx
// src/components/providers/websocket-provider.tsx
"use client";

import {
  createContext,
  useContext,
  useEffect,
  useState,
  ReactNode,
  useCallback,
} from "react";
import { Socket } from "socket.io-client";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { connectSocket, disconnectSocket, WebSocketEvents } from "@/lib/websocket/client";
import { useAuthStore } from "@/stores/auth-store";
import { useNotificationStore } from "@/stores/notification-store";
import { agentKeys } from "@/features/agents/hooks/use-agents";
import { taskKeys } from "@/features/tasks/hooks/use-tasks";
import { approvalKeys } from "@/features/approvals/hooks/use-approvals";

interface WebSocketContextType {
  socket: Socket | null;
  isConnected: boolean;
  subscribe: <K extends keyof WebSocketEvents>(
    event: K,
    callback: (data: WebSocketEvents[K]) => void
  ) => () => void;
}

const WebSocketContext = createContext<WebSocketContextType | undefined>(
  undefined
);

export function WebSocketProvider({ children }: { children: ReactNode }) {
  const [socket, setSocket] = useState<Socket | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const queryClient = useQueryClient();
  const { isAuthenticated } = useAuthStore();
  const { addNotification, incrementUnread } = useNotificationStore();

  useEffect(() => {
    if (!isAuthenticated) {
      disconnectSocket();
      setSocket(null);
      setIsConnected(false);
      return;
    }

    try {
      const newSocket = connectSocket();
      setSocket(newSocket);

      newSocket.on("connect", () => setIsConnected(true));
      newSocket.on("disconnect", () => setIsConnected(false));

      // Global event handlers
      newSocket.on("agent.status_changed", ({ agentId }) => {
        queryClient.invalidateQueries({ queryKey: agentKeys.detail(agentId) });
        queryClient.invalidateQueries({ queryKey: agentKeys.lists() });
      });

      newSocket.on("task.created", () => {
        queryClient.invalidateQueries({ queryKey: taskKeys.lists() });
      });

      newSocket.on("task.updated", ({ taskId }) => {
        queryClient.invalidateQueries({ queryKey: taskKeys.detail(taskId) });
        queryClient.invalidateQueries({ queryKey: taskKeys.lists() });
      });

      newSocket.on("task.completed", ({ taskId }) => {
        queryClient.invalidateQueries({ queryKey: taskKeys.detail(taskId) });
        queryClient.invalidateQueries({ queryKey: taskKeys.lists() });
        toast.success("Task completed!");
      });

      newSocket.on("task.failed", ({ taskId, error }) => {
        queryClient.invalidateQueries({ queryKey: taskKeys.detail(taskId) });
        queryClient.invalidateQueries({ queryKey: taskKeys.lists() });
        toast.error(`Task failed: ${error}`);
      });

      newSocket.on("approval.needed", ({ approvalId }) => {
        queryClient.invalidateQueries({ queryKey: approvalKeys.lists() });
        toast.info("New approval request", {
          action: {
            label: "View",
            onClick: () => window.location.href = `/approvals/${approvalId}`,
          },
        });
      });

      newSocket.on("notification.new", ({ notification }) => {
        addNotification(notification);
        incrementUnread();
      });

      return () => {
        disconnectSocket();
        setSocket(null);
        setIsConnected(false);
      };
    } catch (error) {
      console.error("WebSocket connection error:", error);
    }
  }, [isAuthenticated]);

  const subscribe = useCallback(
    <K extends keyof WebSocketEvents>(
      event: K,
      callback: (data: WebSocketEvents[K]) => void
    ) => {
      if (!socket) return () => {};

      socket.on(event, callback);
      return () => socket.off(event, callback);
    },
    [socket]
  );

  return (
    <WebSocketContext.Provider value={{ socket, isConnected, subscribe }}>
      {children}
    </WebSocketContext.Provider>
  );
}

export function useWebSocket() {
  const context = useContext(WebSocketContext);
  if (context === undefined) {
    throw new Error("useWebSocket must be used within WebSocketProvider");
  }
  return context;
}
```

---

# 10. Forms & Validation

## Form Example with React Hook Form + Zod

```tsx
// src/features/agents/schemas/agent.ts
import { z } from "zod";

export const agentFormSchema = z.object({
  name: z
    .string()
    .min(2, "Name must be at least 2 characters")
    .max(100, "Name must be less than 100 characters"),
  description: z.string().max(500).optional(),
  category: z.enum(["sdlc", "marketing", "business", "support", "custom"]),
  type: z.enum([
    "developer",
    "qa",
    "devops",
    "content",
    "social",
    "competitor",
    "custom",
  ]),
  instructions: z
    .string()
    .min(10, "Instructions must be at least 10 characters")
    .max(10000),
  model: z.string().default("gpt-4o"),
  temperature: z.number().min(0).max(2).default(0.7),
  tools: z.array(z.string()).default([]),
  permissions: z
    .object({
      canCreateContent: z.boolean().default(true),
      canPublishContent: z.boolean().default(false),
      canSendEmails: z.boolean().default(false),
      canModifyCode: z.boolean().default(false),
      requiresApprovalFor: z.array(z.string()).default([]),
    })
    .default({}),
});

export type AgentFormValues = z.infer<typeof agentFormSchema>;

// src/features/agents/components/agent-form.tsx
"use client";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { agentFormSchema, AgentFormValues } from "../schemas/agent";
import { useAgentMutations } from "../hooks/use-agent-mutations";
import { Agent } from "../types/agent";
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Slider } from "@/components/ui/slider";
import { Switch } from "@/components/ui/switch";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CodeEditor } from "@/components/shared/code-editor";

interface AgentFormProps {
  agent?: Agent; // If editing
  onSuccess?: () => void;
}

export function AgentForm({ agent, onSuccess }: AgentFormProps) {
  const router = useRouter();
  const { createAgent, updateAgent, isLoading } = useAgentMutations();

  const form = useForm<AgentFormValues>({
    resolver: zodResolver(agentFormSchema),
    defaultValues: agent
      ? {
          name: agent.name,
          description: agent.description || "",
          category: agent.category,
          type: agent.type,
          instructions: agent.instructions,
          model: agent.model,
          temperature: agent.temperature,
          tools: agent.tools,
          permissions: agent.permissions,
        }
      : {
          name: "",
          description: "",
          category: "custom",
          type: "custom",
          instructions: "",
          model: "gpt-4o",
          temperature: 0.7,
          tools: [],
          permissions: {
            canCreateContent: true,
            canPublishContent: false,
            canSendEmails: false,
            canModifyCode: false,
            requiresApprovalFor: [],
          },
        },
  });

  const onSubmit = (values: AgentFormValues) => {
    if (agent) {
      updateAgent(
        { id: agent.id, data: values },
        {
          onSuccess: () => {
            onSuccess?.();
            router.push(`/agents/${agent.id}`);
          },
        }
      );
    } else {
      createAgent(values, {
        onSuccess: (newAgent) => {
          onSuccess?.();
          router.push(`/agents/${newAgent.id}`);
        },
      });
    }
  };

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-8">
        {/* Basic Info */}
        <Card>
          <CardHeader>
            <CardTitle>Basic Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <FormField
              control={form.control}
              name="name"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Name</FormLabel>
                  <FormControl>
                    <Input placeholder="My Developer Agent" {...field} />
                  </FormControl>
                  <FormDescription>
                    A unique name for your agent
                  </FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="description"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Description</FormLabel>
                  <FormControl>
                    <Textarea
                      placeholder="This agent helps with..."
                      {...field}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <div className="grid gap-4 md:grid-cols-2">
              <FormField
                control={form.control}
                name="category"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Category</FormLabel>
                    <Select
                      onValueChange={field.onChange}
                      defaultValue={field.value}
                    >
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Select category" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        <SelectItem value="sdlc">SDLC</SelectItem>
                        <SelectItem value="marketing">Marketing</SelectItem>
                        <SelectItem value="business">Business</SelectItem>
                        <SelectItem value="support">Support</SelectItem>
                        <SelectItem value="custom">Custom</SelectItem>
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="type"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Type</FormLabel>
                    <Select
                      onValueChange={field.onChange}
                      defaultValue={field.value}
                    >
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Select type" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        <SelectItem value="developer">Developer</SelectItem>
                        <SelectItem value="qa">QA</SelectItem>
                        <SelectItem value="devops">DevOps</SelectItem>
                        <SelectItem value="content">Content</SelectItem>
                        <SelectItem value="social">Social</SelectItem>
                        <SelectItem value="competitor">Competitor</SelectItem>
                        <SelectItem value="custom">Custom</SelectItem>
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>
          </CardContent>
        </Card>

        {/* Instructions */}
        <Card>
          <CardHeader>
            <CardTitle>Instructions (System Prompt)</CardTitle>
          </CardHeader>
          <CardContent>
            <FormField
              control={form.control}
              name="instructions"
              render={({ field }) => (
                <FormItem>
                  <FormControl>
                    <CodeEditor
                      value={field.value}
                      onChange={field.onChange}
                      language="markdown"
                      height="300px"
                      placeholder="You are a helpful developer assistant..."
                    />
                  </FormControl>
                  <FormDescription>
                    Define the agent's behavior, personality, and capabilities
                  </FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />
          </CardContent>
        </Card>

        {/* Model Settings */}
        <Card>
          <CardHeader>
            <CardTitle>Model Settings</CardTitle>
          </CardHeader>
          <CardContent className="space-y-6">
            <FormField
              control={form.control}
              name="model"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Model</FormLabel>
                  <Select
                    onValueChange={field.onChange}
                    defaultValue={field.value}
                  >
                    <FormControl>
                      <SelectTrigger>
                        <SelectValue placeholder="Select model" />
                      </SelectTrigger>
                    </FormControl>
                    <SelectContent>
                      <SelectItem value="gpt-4o">GPT-4o</SelectItem>
                      <SelectItem value="gpt-4-turbo">GPT-4 Turbo</SelectItem>
                      <SelectItem value="gpt-3.5-turbo">GPT-3.5 Turbo</SelectItem>
                      <SelectItem value="claude-3-5-sonnet">
                        Claude 3.5 Sonnet
                      </SelectItem>
                      <SelectItem value="claude-3-opus">Claude 3 Opus</SelectItem>
                    </SelectContent>
                  </Select>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="temperature"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>
                    Temperature: {field.value}
                  </FormLabel>
                  <FormControl>
                    <Slider
                      min={0}
                      max={2}
                      step={0.1}
                      value={[field.value]}
                      onValueChange={(value) => field.onChange(value[0])}
                    />
                  </FormControl>
                  <FormDescription>
                    Lower = more focused, Higher = more creative
                  </FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />
          </CardContent>
        </Card>

        {/* Permissions */}
        <Card>
          <CardHeader>
            <CardTitle>Permissions</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <FormField
              control={form.control}
              name="permissions.canCreateContent"
              render={({ field }) => (
                <FormItem className="flex items-center justify-between rounded-lg border p-3">
                  <div className="space-y-0.5">
                    <FormLabel>Create Content</FormLabel>
                    <FormDescription>
                      Allow agent to create documents, posts, etc.
                    </FormDescription>
                  </div>
                  <FormControl>
                    <Switch
                      checked={field.value}
                      onCheckedChange={field.onChange}
                    />
                  </FormControl>
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="permissions.canPublishContent"
              render={({ field }) => (
                <FormItem className="flex items-center justify-between rounded-lg border p-3">
                  <div className="space-y-0.5">
                    <FormLabel>Publish Content</FormLabel>
                    <FormDescription>
                      Allow agent to publish without approval
                    </FormDescription>
                  </div>
                  <FormControl>
                    <Switch
                      checked={field.value}
                      onCheckedChange={field.onChange}
                    />
                  </FormControl>
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="permissions.canModifyCode"
              render={({ field }) => (
                <FormItem className="flex items-center justify-between rounded-lg border p-3">
                  <div className="space-y-0.5">
                    <FormLabel>Modify Code</FormLabel>
                    <FormDescription>
                      Allow agent to create PRs and modify code
                    </FormDescription>
                  </div>
                  <FormControl>
                    <Switch
                      checked={field.value}
                      onCheckedChange={field.onChange}
                    />
                  </FormControl>
                </FormItem>
              )}
            />
          </CardContent>
        </Card>

        {/* Submit */}
        <div className="flex justify-end gap-4">
          <Button
            type="button"
            variant="outline"
            onClick={() => router.back()}
          >
            Cancel
          </Button>
          <Button type="submit" loading={isLoading}>
            {agent ? "Update Agent" : "Create Agent"}
          </Button>
        </div>
      </form>
    </Form>
  );
}
```

---

# 11. Styling System

## Tailwind Configuration

```ts
// tailwind.config.ts
import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class"],
  content: [
    "./src/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    container: {
      center: true,
      padding: "2rem",
      screens: {
        "2xl": "1400px",
      },
    },
    extend: {
      colors: {
        border: "hsl(var(--border))",
        input: "hsl(var(--input))",
        ring: "hsl(var(--ring))",
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        primary: {
          DEFAULT: "hsl(var(--primary))",
          foreground: "hsl(var(--primary-foreground))",
        },
        secondary: {
          DEFAULT: "hsl(var(--secondary))",
          foreground: "hsl(var(--secondary-foreground))",
        },
        destructive: {
          DEFAULT: "hsl(var(--destructive))",
          foreground: "hsl(var(--destructive-foreground))",
        },
        muted: {
          DEFAULT: "hsl(var(--muted))",
          foreground: "hsl(var(--muted-foreground))",
        },
        accent: {
          DEFAULT: "hsl(var(--accent))",
          foreground: "hsl(var(--accent-foreground))",
        },
        popover: {
          DEFAULT: "hsl(var(--popover))",
          foreground: "hsl(var(--popover-foreground))",
        },
        card: {
          DEFAULT: "hsl(var(--card))",
          foreground: "hsl(var(--card-foreground))",
        },
      },
      borderRadius: {
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 4px)",
      },
      fontFamily: {
        sans: ["var(--font-inter)"],
        mono: ["var(--font-mono)"],
      },
      keyframes: {
        "accordion-down": {
          from: { height: "0" },
          to: { height: "var(--radix-accordion-content-height)" },
        },
        "accordion-up": {
          from: { height: "var(--radix-accordion-content-height)" },
          to: { height: "0" },
        },
        "fade-in": {
          from: { opacity: "0" },
          to: { opacity: "1" },
        },
        "fade-out": {
          from: { opacity: "1" },
          to: { opacity: "0" },
        },
        "slide-in-from-top": {
          from: { transform: "translateY(-100%)" },
          to: { transform: "translateY(0)" },
        },
        "slide-in-from-bottom": {
          from: { transform: "translateY(100%)" },
          to: { transform: "translateY(0)" },
        },
      },
      animation: {
        "accordion-down": "accordion-down 0.2s ease-out",
        "accordion-up": "accordion-up 0.2s ease-out",
        "fade-in": "fade-in 0.2s ease-out",
        "fade-out": "fade-out 0.2s ease-out",
        "slide-in-from-top": "slide-in-from-top 0.2s ease-out",
        "slide-in-from-bottom": "slide-in-from-bottom 0.2s ease-out",
      },
    },
  },
  plugins: [
    require("tailwindcss-animate"),
    require("@tailwindcss/typography"),
  ],
};

export default config;
```

## CSS Variables (globals.css)

```css
/* src/app/globals.css */
@tailwind base;
@tailwind components;
@tailwind utilities;

@layer base {
  :root {
    --background: 0 0% 100%;
    --foreground: 222.2 84% 4.9%;
    --card: 0 0% 100%;
    --card-foreground: 222.2 84% 4.9%;
    --popover: 0 0% 100%;
    --popover-foreground: 222.2 84% 4.9%;
    --primary: 221.2 83.2% 53.3%;
    --primary-foreground: 210 40% 98%;
    --secondary: 210 40% 96.1%;
    --secondary-foreground: 222.2 47.4% 11.2%;
    --muted: 210 40% 96.1%;
    --muted-foreground: 215.4 16.3% 46.9%;
    --accent: 210 40% 96.1%;
    --accent-foreground: 222.2 47.4% 11.2%;
    --destructive: 0 84.2% 60.2%;
    --destructive-foreground: 210 40% 98%;
    --border: 214.3 31.8% 91.4%;
    --input: 214.3 31.8% 91.4%;
    --ring: 221.2 83.2% 53.3%;
    --radius: 0.5rem;
  }

  .dark {
    --background: 222.2 84% 4.9%;
    --foreground: 210 40% 98%;
    --card: 222.2 84% 4.9%;
    --card-foreground: 210 40% 98%;
    --popover: 222.2 84% 4.9%;
    --popover-foreground: 210 40% 98%;
    --primary: 217.2 91.2% 59.8%;
    --primary-foreground: 222.2 47.4% 11.2%;
    --secondary: 217.2 32.6% 17.5%;
    --secondary-foreground: 210 40% 98%;
    --muted: 217.2 32.6% 17.5%;
    --muted-foreground: 215 20.2% 65.1%;
    --accent: 217.2 32.6% 17.5%;
    --accent-foreground: 210 40% 98%;
    --destructive: 0 62.8% 30.6%;
    --destructive-foreground: 210 40% 98%;
    --border: 217.2 32.6% 17.5%;
    --input: 217.2 32.6% 17.5%;
    --ring: 224.3 76.3% 48%;
  }
}

@layer base {
  * {
    @apply border-border;
  }
  body {
    @apply bg-background text-foreground;
  }
}

/* Custom scrollbar */
@layer utilities {
  .scrollbar-thin {
    scrollbar-width: thin;
    scrollbar-color: hsl(var(--muted)) transparent;
  }
  
  .scrollbar-thin::-webkit-scrollbar {
    width: 8px;
    height: 8px;
  }
  
  .scrollbar-thin::-webkit-scrollbar-track {
    background: transparent;
  }
  
  .scrollbar-thin::-webkit-scrollbar-thumb {
    background-color: hsl(var(--muted));
    border-radius: 4px;
  }
}
```

## Utility Function

```ts
// src/lib/utils/cn.ts
import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
```

---

# 12. UI Components Library

## Component List (shadcn/ui based)


| Component     | File                | Usage                     |
| ------------- | ------------------- | ------------------------- |
| Accordion     | `accordion.tsx`     | Collapsible sections      |
| Alert         | `alert.tsx`         | Info/warning/error alerts |
| Alert Dialog  | `alert-dialog.tsx`  | Confirm dialogs           |
| Avatar        | `avatar.tsx`        | User avatars              |
| Badge         | `badge.tsx`         | Status badges             |
| Button        | `button.tsx`        | Action buttons            |
| Calendar      | `calendar.tsx`      | Date picker calendar      |
| Card          | `card.tsx`          | Content cards             |
| Checkbox      | `checkbox.tsx`      | Checkboxes                |
| Command       | `command.tsx`       | Command palette           |
| Dialog        | `dialog.tsx`        | Modal dialogs             |
| Dropdown Menu | `dropdown-menu.tsx` | Dropdown menus            |
| Form          | `form.tsx`          | Form components           |
| Input         | `input.tsx`         | Text inputs               |
| Label         | `label.tsx`         | Form labels               |
| Popover       | `popover.tsx`       | Popovers                  |
| Progress      | `progress.tsx`      | Progress bars             |
| Scroll Area   | `scroll-area.tsx`   | Custom scrollbars         |
| Select        | `select.tsx`        | Select dropdowns          |
| Separator     | `separator.tsx`     | Visual separators         |
| Sheet         | `sheet.tsx`         | Slide-out panels          |
| Skeleton      | `skeleton.tsx`      | Loading skeletons         |
| Slider        | `slider.tsx`        | Range sliders             |
| Switch        | `switch.tsx`        | Toggle switches           |
| Table         | `table.tsx`         | Data tables               |
| Tabs          | `tabs.tsx`          | Tab navigation            |
| Textarea      | `textarea.tsx`      | Multi-line inputs         |
| Toast         | `toast.tsx`         | Toast notifications       |
| Tooltip       | `tooltip.tsx`       | Tooltips                  |


---

# 13. Layouts & Navigation

## Sidebar Component

```tsx
// src/components/layout/sidebar.tsx
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils/cn";
import { useUIStore } from "@/stores/ui-store";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  LayoutDashboard,
  Bot,
  ListTodo,
  CheckCircle,
  Package,
  BookOpen,
  Plug,
  Calendar,
  BarChart3,
  FileText,
  Settings,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";

const navigation = [
  {
    title: "Overview",
    items: [
      { name: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
    ],
  },
  {
    title: "Agents",
    items: [
      { name: "Agents", href: "/agents", icon: Bot },
      { name: "Tasks", href: "/tasks", icon: ListTodo },
      { name: "Approvals", href: "/approvals", icon: CheckCircle },
      { name: "Schedules", href: "/schedules", icon: Calendar },
    ],
  },
  {
    title: "Products",
    items: [
      { name: "Products", href: "/products", icon: Package },
      { name: "Knowledge", href: "/knowledge", icon: BookOpen },
    ],
  },
  {
    title: "Connect",
    items: [
      { name: "Integrations", href: "/integrations", icon: Plug },
    ],
  },
  {
    title: "Insights",
    items: [
      { name: "Analytics", href: "/analytics", icon: BarChart3 },
    ],
  },
  {
    title: "Workspace",
    items: [
      { name: "Notes", href: "/workspace/notes", icon: FileText },
      { name: "Boards", href: "/workspace/boards", icon: LayoutDashboard },
    ],
  },
];

export function Sidebar() {
  const pathname = usePathname();
  const { sidebarOpen, toggleSidebar } = useUIStore();

  return (
    <aside
      className={cn(
        "flex flex-col border-r bg-card transition-all duration-300",
        sidebarOpen ? "w-64" : "w-16"
      )}
    >
      {/* Logo */}
      <div className="flex h-16 items-center justify-between border-b px-4">
        {sidebarOpen && (
          <Link href="/dashboard" className="flex items-center gap-2">
            <Bot className="h-6 w-6 text-primary" />
            <span className="font-bold">MACP</span>
          </Link>
        )}
        <Button
          variant="ghost"
          size="icon"
          onClick={toggleSidebar}
          className={cn(!sidebarOpen && "mx-auto")}
        >
          {sidebarOpen ? (
            <ChevronLeft className="h-4 w-4" />
          ) : (
            <ChevronRight className="h-4 w-4" />
          )}
        </Button>
      </div>

      {/* Navigation */}
      <ScrollArea className="flex-1 px-3 py-4">
        <nav className="space-y-6">
          {navigation.map((group) => (
            <div key={group.title}>
              {sidebarOpen && (
                <h4 className="mb-2 px-2 text-xs font-semibold uppercase text-muted-foreground">
                  {group.title}
                </h4>
              )}
              <div className="space-y-1">
                {group.items.map((item) => {
                  const isActive = pathname.startsWith(item.href);
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      className={cn(
                        "flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors",
                        isActive
                          ? "bg-primary text-primary-foreground"
                          : "text-muted-foreground hover:bg-accent hover:text-accent-foreground",
                        !sidebarOpen && "justify-center"
                      )}
                    >
                      <item.icon className="h-4 w-4 shrink-0" />
                      {sidebarOpen && <span>{item.name}</span>}
                    </Link>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>
      </ScrollArea>

      {/* Settings */}
      <div className="border-t p-3">
        <Link
          href="/settings"
          className={cn(
            "flex items-center gap-3 rounded-lg px-3 py-2 text-sm text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground",
            pathname.startsWith("/settings") && "bg-accent text-accent-foreground",
            !sidebarOpen && "justify-center"
          )}
        >
          <Settings className="h-4 w-4" />
          {sidebarOpen && <span>Settings</span>}
        </Link>
      </div>
    </aside>
  );
}
```

## Header Component

```tsx
// src/components/layout/header.tsx
"use client";

import { Bell, Search, Menu } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { UserMenu } from "./user-menu";
import { OrgSwitcher } from "./org-switcher";
import { NotificationBell } from "./notification-bell";
import { CommandMenu } from "./command-menu";
import { useUIStore } from "@/stores/ui-store";

export function Header() {
  const { toggleSidebar, toggleCommandMenu } = useUIStore();

  return (
    <header className="flex h-16 items-center justify-between border-b bg-card px-4 lg:px-6">
      {/* Left */}
      <div className="flex items-center gap-4">
        <Button
          variant="ghost"
          size="icon"
          className="lg:hidden"
          onClick={toggleSidebar}
        >
          <Menu className="h-5 w-5" />
        </Button>
        <OrgSwitcher />
      </div>

      {/* Center - Search */}
      <div className="hidden flex-1 max-w-md px-4 lg:block">
        <Button
          variant="outline"
          className="w-full justify-start text-muted-foreground"
          onClick={toggleCommandMenu}
        >
          <Search className="mr-2 h-4 w-4" />
          <span>Search...</span>
          <kbd className="ml-auto pointer-events-none hidden h-5 select-none items-center gap-1 rounded border bg-muted px-1.5 font-mono text-[10px] font-medium opacity-100 sm:flex">
            <span className="text-xs">⌘</span>K
          </kbd>
        </Button>
      </div>

      {/* Right */}
      <div className="flex items-center gap-2">
        <NotificationBell />
        <UserMenu />
      </div>

      {/* Command Menu */}
      <CommandMenu />
    </header>
  );
}
```

---

# 14. Error Handling

## Error Boundary

```tsx
// src/components/shared/error-boundary.tsx
"use client";

import { Component, ReactNode } from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  hasError: boolean;
  error?: Error;
}

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    console.error("Error caught by boundary:", error, errorInfo);
    // Report to Sentry
    if (typeof window !== "undefined") {
      import("@sentry/nextjs").then((Sentry) => {
        Sentry.captureException(error, { extra: errorInfo });
      });
    }
  }

  render() {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return this.props.fallback;
      }

      return (
        <Card className="mx-auto max-w-md mt-8">
          <CardHeader>
            <div className="flex items-center gap-2 text-destructive">
              <AlertTriangle className="h-5 w-5" />
              <CardTitle>Something went wrong</CardTitle>
            </div>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              An unexpected error occurred. Please try again or contact support if
              the problem persists.
            </p>
            {process.env.NODE_ENV === "development" && this.state.error && (
              <pre className="mt-4 rounded bg-muted p-4 text-xs overflow-auto">
                {this.state.error.message}
              </pre>
            )}
          </CardContent>
          <CardFooter>
            <Button
              onClick={() => {
                this.setState({ hasError: false, error: undefined });
                window.location.reload();
              }}
            >
              <RefreshCw className="mr-2 h-4 w-4" />
              Try again
            </Button>
          </CardFooter>
        </Card>
      );
    }

    return this.props.children;
  }
}
```

## Error Page

```tsx
// src/app/(dashboard)/error.tsx
"use client";

import { useEffect } from "react";
import { AlertTriangle, RefreshCw, Home } from "lucide-react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";

export default function DashboardError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    // Log to error reporting service
    console.error(error);
  }, [error]);

  return (
    <div className="flex min-h-[calc(100vh-4rem)] items-center justify-center p-4">
      <Card className="max-w-md">
        <CardHeader>
          <div className="flex items-center gap-2 text-destructive">
            <AlertTriangle className="h-5 w-5" />
            <CardTitle>Something went wrong</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            We encountered an error while loading this page. This has been
            reported and we're working on a fix.
          </p>
          {error.digest && (
            <p className="mt-2 text-xs text-muted-foreground">
              Error ID: {error.digest}
            </p>
          )}
        </CardContent>
        <CardFooter className="gap-2">
          <Button onClick={reset}>
            <RefreshCw className="mr-2 h-4 w-4" />
            Try again
          </Button>
          <Button variant="outline" asChild>
            <Link href="/dashboard">
              <Home className="mr-2 h-4 w-4" />
              Go home
            </Link>
          </Button>
        </CardFooter>
      </Card>
    </div>
  );
}
```

---

# 15. Performance Optimization

## Optimization Strategies

### 1. React Server Components

```tsx
// Use server components by default
// src/app/(dashboard)/agents/page.tsx

import { AgentList } from "@/features/agents/components/agent-list";
import { agentsApi } from "@/features/agents/api/agents";

// This is a Server Component - data fetching happens on server
export default async function AgentsPage() {
  // Fetch on server - no client-side loading state needed
  const agents = await agentsApi.list();

  return <AgentList initialData={agents} />;
}
```

### 2. Dynamic Imports

```tsx
// src/features/agents/components/agent-detail.tsx
import dynamic from "next/dynamic";
import { Skeleton } from "@/components/ui/skeleton";

// Lazy load heavy components
const AgentGraphView = dynamic(
  () => import("./agent-graph-view").then((mod) => mod.AgentGraphView),
  {
    loading: () => <Skeleton className="h-[400px]" />,
    ssr: false, // Disable SSR for client-only components
  }
);

const CodeEditor = dynamic(
  () => import("@/components/shared/code-editor").then((mod) => mod.CodeEditor),
  {
    loading: () => <Skeleton className="h-[300px]" />,
    ssr: false,
  }
);
```

### 3. Image Optimization

```tsx
import Image from "next/image";

export function Avatar({ src, alt }: { src: string; alt: string }) {
  return (
    <Image
      src={src}
      alt={alt}
      width={40}
      height={40}
      className="rounded-full"
      loading="lazy"
      placeholder="blur"
      blurDataURL="data:image/png;base64,..."
    />
  );
}
```

### 4. Virtualization for Large Lists

```tsx
// src/features/tasks/components/task-list-virtualized.tsx
import { useVirtualizer } from "@tanstack/react-virtual";
import { useRef } from "react";

export function TaskListVirtualized({ tasks }: { tasks: Task[] }) {
  const parentRef = useRef<HTMLDivElement>(null);

  const virtualizer = useVirtualizer({
    count: tasks.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => 80, // Estimated row height
    overscan: 5,
  });

  return (
    <div ref={parentRef} className="h-[600px] overflow-auto">
      <div
        style={{
          height: `${virtualizer.getTotalSize()}px`,
          width: "100%",
          position: "relative",
        }}
      >
        {virtualizer.getVirtualItems().map((virtualRow) => (
          <div
            key={virtualRow.key}
            style={{
              position: "absolute",
              top: 0,
              left: 0,
              width: "100%",
              height: `${virtualRow.size}px`,
              transform: `translateY(${virtualRow.start}px)`,
            }}
          >
            <TaskCard task={tasks[virtualRow.index]} />
          </div>
        ))}
      </div>
    </div>
  );
}
```

### 5. Debounced Search

```tsx
// src/hooks/use-debounce.ts
import { useState, useEffect } from "react";

export function useDebounce<T>(value: T, delay: number): T {
  const [debouncedValue, setDebouncedValue] = useState<T>(value);

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedValue(value), delay);
    return () => clearTimeout(timer);
  }, [value, delay]);

  return debouncedValue;
}

// Usage
function SearchInput() {
  const [query, setQuery] = useState("");
  const debouncedQuery = useDebounce(query, 300);

  // Only fetch when debouncedQuery changes
  const { data } = useQuery({
    queryKey: ["search", debouncedQuery],
    queryFn: () => searchApi(debouncedQuery),
    enabled: debouncedQuery.length > 2,
  });
}
```

---

# 16. Testing Strategy

## Test Structure

```
tests/
├── setup.ts                    # Test setup
├── mocks/
│   ├── handlers.ts            # MSW handlers
│   └── server.ts              # MSW server
│
├── unit/
│   ├── hooks/
│   │   └── use-debounce.test.ts
│   ├── utils/
│   │   └── format.test.ts
│   └── components/
│       └── button.test.tsx
│
├── integration/
│   ├── features/
│   │   ├── auth/
│   │   │   └── login.test.tsx
│   │   └── agents/
│   │       └── agent-form.test.tsx
│
└── e2e/
    ├── auth.spec.ts
    ├── agents.spec.ts
    └── tasks.spec.ts
```

## Component Test Example

```tsx
// tests/integration/features/agents/agent-form.test.tsx
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AgentForm } from "@/features/agents/components/agent-form";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: false },
    mutations: { retry: false },
  },
});

const wrapper = ({ children }: { children: React.ReactNode }) => (
  <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
);

describe("AgentForm", () => {
  it("should render form fields", () => {
    render(<AgentForm />, { wrapper });

    expect(screen.getByLabelText(/name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/description/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/category/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /create agent/i })).toBeInTheDocument();
  });

  it("should show validation errors", async () => {
    const user = userEvent.setup();
    render(<AgentForm />, { wrapper });

    // Submit empty form
    await user.click(screen.getByRole("button", { name: /create agent/i }));

    await waitFor(() => {
      expect(screen.getByText(/name must be at least 2 characters/i)).toBeInTheDocument();
    });
  });

  it("should submit form successfully", async () => {
    const user = userEvent.setup();
    render(<AgentForm />, { wrapper });

    // Fill form
    await user.type(screen.getByLabelText(/name/i), "Test Agent");
    await user.type(
      screen.getByLabelText(/instructions/i),
      "You are a helpful assistant."
    );

    // Submit
    await user.click(screen.getByRole("button", { name: /create agent/i }));

    await waitFor(() => {
      // Verify mutation was called or redirect happened
    });
  });
});
```

## E2E Test Example (Playwright)

```ts
// tests/e2e/agents.spec.ts
import { test, expect } from "@playwright/test";

test.describe("Agents", () => {
  test.beforeEach(async ({ page }) => {
    // Login
    await page.goto("/login");
    await page.fill('input[name="email"]', "test@example.com");
    await page.fill('input[name="password"]', "password123");
    await page.click('button[type="submit"]');
    await page.waitForURL("/dashboard");
  });

  test("should create a new agent", async ({ page }) => {
    await page.goto("/agents");
    await page.click('a:has-text("New Agent")');

    // Fill form
    await page.fill('input[name="name"]', "E2E Test Agent");
    await page.fill('textarea[name="description"]', "Created by E2E test");
    await page.selectOption('select[name="category"]', "custom");

    // Submit
    await page.click('button:has-text("Create Agent")');

    // Verify redirect and agent created
    await expect(page).toHaveURL(/\/agents\/[a-z0-9-]+$/);
    await expect(page.locator("h1")).toContainText("E2E Test Agent");
  });

  test("should start and stop an agent", async ({ page }) => {
    await page.goto("/agents");
    
    // Find agent card and click start
    const agentCard = page.locator('[data-testid="agent-card"]').first();
    await agentCard.locator('button:has-text("Start")').click();

    // Verify status changed
    await expect(agentCard.locator('[data-testid="status-badge"]')).toContainText("Running");

    // Stop agent
    await agentCard.locator('button:has-text("Stop")').click();
    await expect(agentCard.locator('[data-testid="status-badge"]')).toContainText("Idle");
  });
});
```

---

# 17. Internationalization (i18n)

## Setup with next-intl (Optional)

```tsx
// src/lib/i18n/config.ts
export const locales = ["en", "es", "fr", "de", "ja"] as const;
export type Locale = (typeof locales)[number];
export const defaultLocale: Locale = "en";

// src/lib/i18n/dictionaries.ts
const dictionaries = {
  en: () => import("@/dictionaries/en.json").then((m) => m.default),
  es: () => import("@/dictionaries/es.json").then((m) => m.default),
  // ...
};

export const getDictionary = async (locale: Locale) => {
  return dictionaries[locale]?.() ?? dictionaries.en();
};
```

---

# 18. Accessibility (a11y)

## Accessibility Checklist

- [x] All interactive elements are keyboard accessible
- [x] Proper heading hierarchy (h1 → h2 → h3)
- [x] Alt text for images
- [x] ARIA labels for icon-only buttons
- [x] Focus indicators visible
- [x] Color contrast meets WCAG AA
- [x] Form labels properly associated
- [x] Error messages announced to screen readers
- [x] Skip to main content link
- [x] Reduced motion support

## Example: Accessible Button

```tsx
<Button
  aria-label="Delete agent"
  aria-describedby="delete-description"
>
  <Trash className="h-4 w-4" />
</Button>
<span id="delete-description" className="sr-only">
  This will permanently delete the agent and all its data.
</span>
```

---

# 19. Production Best Practices

## Checklist

### Performance

- [x] Server Components by default
- [x] Dynamic imports for heavy components
- [x] Image optimization with next/image
- [x] Font optimization with next/font
- [x] Virtualization for large lists
- [x] Debounced inputs
- [x] React Query caching
- [x] Bundle analysis

### Security

- [x] Environment variables for secrets
- [x] CSRF protection
- [x] XSS prevention (React default)
- [x] Secure HTTP-only cookies
- [x] Content Security Policy
- [x] Rate limiting awareness

### SEO

- [x] Metadata API for pages
- [x] OpenGraph tags
- [x] robots.txt
- [x] sitemap.xml
- [x] Semantic HTML

### Monitoring

- [x] Sentry error tracking
- [x] Vercel Analytics
- [x] Core Web Vitals monitoring
- [x] Custom event tracking

### Code Quality

- [x] TypeScript strict mode
- [x] ESLint configuration
- [x] Prettier formatting
- [x] Husky pre-commit hooks
- [x] Comprehensive tests

---

# Summary

This document covers the complete frontend architecture:


| Section        | Content                            |
| -------------- | ---------------------------------- |
| **Libraries**  | 50+ production-grade packages      |
| **Structure**  | Feature-based architecture         |
| **Pages**      | 40+ routes with App Router         |
| **Components** | UI, Shared, Feature components     |
| **State**      | Zustand + React Query + URL state  |
| **API**        | Axios + interceptors + React Query |
| **Auth**       | JWT + refresh + route protection   |
| **WebSocket**  | Real-time updates                  |
| **Forms**      | React Hook Form + Zod              |
| **Styling**    | Tailwind + shadcn/ui               |
| **Testing**    | Vitest + Playwright                |
| **A11y**       | WCAG 2.1 AA compliance             |


---

*Ready to start building the frontend!*