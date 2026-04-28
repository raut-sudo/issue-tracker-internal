# High-Level Design — Issue Tracker

> **Version:** 1.0  
> **Date:** April 26, 2026  
> **Status:** Approved

---

## 1. System Overview

A production-grade, multi-project issue tracker with a Kanban-first UI. Teams create projects, manage work through a hierarchical issue structure (Epics → User Stories → Tasks → Subtasks), and track progress across a 7-status workflow. Think Jira, stripped to essentials.

**Architecture Style:** Microservices  
**Backend:** FastAPI + SQLAlchemy 2.0 (async) + asyncpg + Alembic  
**Frontend:** Next.js (App Router) + JavaScript + Tailwind CSS + shadcn/ui + Zustand  
**Gateway:** Nginx  
**Databases:** Independent PostgreSQL 16 per service  
**Message Broker:** RabbitMQ  
**Cache:** Redis  
**Containerization:** Docker Compose

---

## 2. Architecture Diagram

```
                         ┌──────────────┐
                         │   Browser    │
                         └──────┬───────┘
                                │
                         ┌──────▼───────┐
                         │    Nginx     │  :80 / :443
                         │  (Gateway)   │  Routing, TLS, Rate Limiting,
                         │              │  Compression, CORS
                         └──┬───┬───┬───┘
               ┌────────────┘   │   └────────────┐
               │                │                │
        ┌──────▼──────┐  ┌─────▼──────┐  ┌──────▼──────────┐
        │Auth Service │  │Core Service│  │Notification Svc │
        │   :8001     │  │   :8002    │  │     :8003       │
        │  (FastAPI)  │  │  (FastAPI) │  │   (FastAPI)     │
        └──────┬──────┘  └──┬────┬───┘  └──────┬──────────┘
               │             │    │             │
        ┌──────▼──────┐  ┌──▼────▼───┐  ┌──────▼──────┐
        │  auth_db    │  │  core_db  │  │  notif_db   │
        │  PG :5433   │  │  PG :5434 │  │  PG :5435   │
        └─────────────┘  └──────────┘  └─────────────┘

                    ┌────────────────────┐
                    │      Redis         │  :6379
                    │  (User info cache) │
                    └────────────────────┘

                    ┌────────────────────┐
                    │    RabbitMQ        │  :5672 / :15672
                    │  (Domain events)   │
                    └────────────────────┘

                    ┌────────────────────┐
                    │     Next.js        │  :3000
                    │    (Frontend)      │
                    └────────────────────┘
```

---

## 3. Service Decomposition

### 3.1 Auth Service (`:8001`)

**Responsibility:** User identity, authentication, token management.

**Bounded Context:** User accounts and credentials. This is a cross-cutting concern with a distinct security profile (stores password hashes, manages token lifecycle).

**Database:** `auth_db` (PostgreSQL :5433)

| Table | Columns |
|---|---|
| `users` | id (UUID PK), name (varchar, NOT NULL), email (varchar, UNIQUE, NOT NULL), password_hash (varchar, NOT NULL), is_active (bool, default true), created_at (timestamptz), updated_at (timestamptz) |
| `refresh_tokens` | id (UUID PK), user_id (UUID FK→users, NOT NULL), token (varchar, UNIQUE, indexed), expires_at (timestamptz, NOT NULL), is_revoked (bool, default false), created_at (timestamptz) |

**External API (exposed through Nginx):**

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/auth/register` | Register (name, email, password with policy) |
| POST | `/api/v1/auth/login` | Login (returns access_token + refresh_token) |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| POST | `/api/v1/auth/logout` | Revoke refresh token |
| GET | `/api/v1/auth/me` | Current user profile |
| GET | `/api/v1/users/search?email=` | Search user by email (for add-member flow) |
| GET | `/api/v1/auth/health` | Health check |

**Internal API (Docker network only, NOT exposed through Nginx):**

| Method | Endpoint | Description |
|---|---|---|
| POST | `/internal/users/batch` | Given list of UUIDs, return `{id, name, email}` for each |

---

### 3.2 Core Service (`:8002`)

**Responsibility:** All domain logic — projects, work item hierarchy, comments, file uploads.

**Bounded Context:** Project management. Projects, epics, stories, tasks, subtasks, and comments are tightly coupled — every operation requires project membership authorization, and the entity hierarchy shares deep FK chains. This is one bounded context, not multiple.

**Why not split further:**
- Every issue operation requires project membership + role check (splitting = inter-service auth call on every request)
- Soft-delete cascade (delete project → cascade to all children) is a single DB transaction
- Kanban board needs stories + task counts + epic names in one query (one service, one JOIN)

**Database:** `core_db` (PostgreSQL :5434)

| Table | Columns |
|---|---|
| `projects` | id (UUID PK), name (varchar, NOT NULL), description (text, nullable), key (varchar, UNIQUE, NOT NULL), owner_id (UUID, NOT NULL), is_deleted (bool, default false), created_at, updated_at |
| `project_members` | id (UUID PK), project_id (UUID FK→projects, NOT NULL), user_id (UUID, NOT NULL), role (enum: owner/member, NOT NULL), joined_at (timestamptz); UNIQUE(project_id, user_id) |
| `epics` | id (UUID PK), name (varchar, NOT NULL), description (text, nullable), project_id (UUID FK→projects, NOT NULL), reporter_id (UUID, NOT NULL), is_deleted (bool, default false), created_at, updated_at |
| `user_stories` | id (UUID PK), project_id (UUID FK→projects, NOT NULL), sequence_number (int, NOT NULL), title (varchar, NOT NULL), description (text, nullable), epic_id (UUID FK→epics, nullable), status (enum: backlog/todo/in_progress/in_review/testing/ready_for_production/done, default backlog), priority (enum: low/medium/high/critical, NOT NULL), story_points (int, nullable, CHECK IN (1,2,3,5,8,13,21)), assignee_id (UUID, nullable), reporter_id (UUID, NOT NULL), due_date (date, nullable), is_deleted (bool, default false), created_at, updated_at |
| `tasks` | id (UUID PK), user_story_id (UUID FK→user_stories, NOT NULL), project_id (UUID FK→projects, NOT NULL), title (varchar, NOT NULL), description (text, nullable), priority (enum, NOT NULL), assignee_id (UUID, nullable), reporter_id (UUID, NOT NULL), due_date (date, nullable), is_done (bool, default false), is_deleted (bool, default false), created_at, updated_at |
| `subtasks` | id (UUID PK), task_id (UUID FK→tasks, NOT NULL), project_id (UUID FK→projects, NOT NULL), title (varchar, NOT NULL), description (text, nullable), priority (enum, NOT NULL), assignee_id (UUID, nullable), reporter_id (UUID, NOT NULL), due_date (date, nullable), is_done (bool, default false), is_deleted (bool, default false), created_at, updated_at |
| `comments` | id (UUID PK), user_story_id (UUID FK→user_stories, NOT NULL), author_id (UUID, NOT NULL), body (text, NOT NULL), image_url (varchar, nullable), created_at, updated_at |

**Note:** `owner_id`, `assignee_id`, `reporter_id`, `author_id`, and `user_id` in `project_members` are **plain UUIDs with no foreign key to auth_db**. They reference users in the Auth Service and are resolved at runtime.

**Indexes:** All FK columns, `status`, `assignee_id`, `is_deleted`, `key` (unique), `project_members(project_id, user_id)` (unique).

**External API (exposed through Nginx):**

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/projects` | Create project |
| GET | `/api/v1/projects` | List user's projects |
| GET | `/api/v1/projects/:id` | Get project detail |
| PATCH | `/api/v1/projects/:id` | Update project |
| DELETE | `/api/v1/projects/:id` | Soft-delete project (cascades) |
| POST | `/api/v1/projects/:id/members` | Add member by email |
| DELETE | `/api/v1/projects/:id/members/:userId` | Remove member |
| PATCH | `/api/v1/projects/:id/transfer` | Transfer ownership |
| POST | `/api/v1/projects/:id/epics` | Create epic |
| GET | `/api/v1/projects/:id/epics` | List epics (with progress) |
| GET | `/api/v1/projects/:id/epics/:epicId` | Get epic detail |
| PATCH | `/api/v1/projects/:id/epics/:epicId` | Update epic |
| DELETE | `/api/v1/projects/:id/epics/:epicId` | Soft-delete epic |
| POST | `/api/v1/projects/:id/stories` | Create user story |
| GET | `/api/v1/projects/:id/stories` | List stories (filterable, searchable) |
| GET | `/api/v1/projects/:id/stories/:storyId` | Get story detail |
| PATCH | `/api/v1/projects/:id/stories/:storyId` | Update story |
| DELETE | `/api/v1/projects/:id/stories/:storyId` | Soft-delete story (cascades) |
| POST | `/api/v1/projects/:id/stories/:storyId/tasks` | Create task |
| GET | `/api/v1/projects/:id/stories/:storyId/tasks` | List tasks |
| PATCH | `/api/v1/projects/:id/stories/:storyId/tasks/:taskId` | Update task |
| DELETE | `/api/v1/projects/:id/stories/:storyId/tasks/:taskId` | Soft-delete task (cascades) |
| POST | `/api/v1/projects/:id/tasks/:taskId/subtasks` | Create subtask |
| GET | `/api/v1/projects/:id/tasks/:taskId/subtasks` | List subtasks |
| PATCH | `/api/v1/projects/:id/tasks/:taskId/subtasks/:subtaskId` | Update subtask |
| DELETE | `/api/v1/projects/:id/tasks/:taskId/subtasks/:subtaskId` | Soft-delete subtask |
| POST | `/api/v1/projects/:id/stories/:storyId/comments` | Add comment (multipart) |
| GET | `/api/v1/projects/:id/stories/:storyId/comments` | List comments |
| PATCH | `/api/v1/projects/:id/stories/:storyId/comments/:commentId` | Edit comment |
| DELETE | `/api/v1/projects/:id/stories/:storyId/comments/:commentId` | Delete comment |
| POST | `/api/v1/upload/image` | Upload image (PNG/JPG/GIF/WebP, ≤5MB) |
| GET | `/api/v1/projects/health` | Health check |

**Event Publishing (to RabbitMQ):**

| Event | Trigger | Payload |
|---|---|---|
| `story.status_changed` | Story moved across board | `{story_id, project_id, old_status, new_status, changed_by}` |
| `story.assigned` | Assignee changed | `{story_id, project_id, assignee_id, assigned_by}` |
| `comment.created` | New comment added | `{comment_id, story_id, project_id, author_id}` |
| `member.added` | Member added to project | `{project_id, user_id, added_by}` |
| `member.removed` | Member removed | `{project_id, user_id, removed_by}` |
| `project.deleted` | Project soft-deleted | `{project_id, deleted_by}` |

---

### 3.3 Notification Service (`:8003`)

**Responsibility:** Consume domain events, manage notification preferences, deliver notifications.

**Status in MVP:** Skeleton — infrastructure wired, RabbitMQ consumer running, events logged. No delivery logic yet. This avoids retrofitting the event pipeline later.

**Bounded Context:** Notification delivery — event-driven, async, different data model (JSONB payloads, read/unread state). Valid independent boundary.

**Database:** `notification_db` (PostgreSQL :5435)

| Table | Columns |
|---|---|
| `notification_preferences` | id (UUID PK), user_id (UUID, NOT NULL), channel (enum: email/in_app), event_type (varchar), enabled (bool, default true), created_at, updated_at |
| `notifications` | id (UUID PK), user_id (UUID, NOT NULL), event_type (varchar, NOT NULL), payload (JSONB, NOT NULL), is_read (bool, default false), created_at |

**External API (exposed through Nginx — future):**

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/notifications` | List user's notifications |
| PATCH | `/api/v1/notifications/:id/read` | Mark as read |
| GET | `/api/v1/notifications/health` | Health check |

---

## 4. Shared Library (`shared/`)

A Python package installed in all 3 services via `pip install -e /app/shared` in Docker builds.

| Module | Contents |
|---|---|
| `shared/jwt.py` | JWT encode/decode using shared HS256 secret |
| `shared/schemas.py` | `APIResponse`, `PaginatedResponse` Pydantic base schemas |
| `shared/middleware.py` | Request ID middleware, global error handlers |
| `shared/enums.py` | `ProjectRole`, `StoryStatus`, `Priority` Python StrEnums |
| `shared/database.py` | SQLAlchemy `Base` model with `id` (UUID), `created_at`, `updated_at` |
| `shared/exceptions.py` | Common exception classes (`NotFoundError`, `ForbiddenError`, etc.) |

---

## 5. Authentication & Authorization Flow

### 5.1 Authentication (JWT)

```
Browser → Nginx → Auth Service POST /auth/login
                   └→ Validate credentials
                   └→ Return {access_token, refresh_token}

Browser → Nginx → Any Service (with Authorization: Bearer <token>)
                   └→ Local JWT decode (shared HS256 secret)
                   └→ Extract user_id from payload
                   └→ Process request
```

- **Access token:** 15 min expiry, HS256 algorithm
- **Payload:** `{user_id, email, exp, iat}`
- **Refresh token:** 7 day expiry, stored in `refresh_tokens` table, revokable on logout
- **Each service validates JWT locally** — shared `JWT_SECRET` env var, no inter-service call for authentication

### 5.2 Authorization (Role-Based, in Core Service)

Authorization happens entirely within Core Service using the `project_members` table:

1. JWT decoded → `user_id` extracted
2. Query `project_members` WHERE `project_id` AND `user_id` → get `role`
3. Apply role-based rules per the requirements role table (Owner vs Member permissions)
4. For status change: check if story has assignee → only assignee or Owner can change

No inter-service call needed. Auth Service handles "who are you?", Core Service handles "what can you do?"

---

## 6. Inter-Service Communication

| Pattern | From → To | Use Case | Mechanism |
|---|---|---|---|
| **Sync REST** | Core → Auth | Resolve user display names (batch) | `POST /internal/users/batch` via `httpx.AsyncClient` |
| **Sync REST** | Core → Auth | Search user by email (add member) | Proxied through Nginx: `GET /api/v1/users/search` |
| **Async Events** | Core → Notification | Domain events (status change, assignment, comment) | RabbitMQ topic exchange |
| **Local** | Any service | JWT validation | Shared HS256 secret, zero network calls |
| **Cache** | Core Service | User info cache (name, email) | Redis, 5 min TTL |

### 6.1 User Info Resolution Pattern

Core Service stores user IDs as plain UUIDs. When API responses need display names:

1. Collect all unique `user_id` values from the response payload
2. Check Redis cache: `user:{uuid}` → `{name, email}`
3. For cache misses, call Auth Service: `POST /internal/users/batch` with list of UUIDs
4. Cache results with 5 min TTL
5. Enrich response with user display info

### 6.2 Internal API Security

Endpoints under `/internal/*` are **not exposed through Nginx**. They are only reachable within the Docker network via service DNS names (e.g., `http://auth-service:8001/internal/users/batch`).

---

## 7. API Gateway — Nginx

### 7.1 Why Nginx

| Option | Verdict | Reasoning |
|---|---|---|
| Kong | Rejected | Requires its own PostgreSQL + admin API. ~200MB+ RAM. Designed for 50-500+ services with dedicated platform teams. |
| Custom FastAPI Gateway | Rejected | Building and maintaining a reverse proxy is a solved problem. Every bug becomes a production incident. |
| **Nginx** | **Selected** | Battle-tested (Plane uses it). 5-10MB RAM. Handles routing, TLS, rate limiting, compression. Becomes K8s Ingress Controller in production — zero migration. |

### 7.2 Routing Rules

| Path Pattern | Upstream | Notes |
|---|---|---|
| `/api/v1/auth/*` | `auth-service:8001` | Registration, login, refresh, profile |
| `/api/v1/users/*` | `auth-service:8001` | User search |
| `/api/v1/projects/*` | `core-service:8002` | All domain operations |
| `/api/v1/upload/*` | `core-service:8002` | Image upload |
| `/api/v1/notifications/*` | `notification-service:8003` | Notification endpoints (future) |
| `/*` | `frontend:3000` | Next.js app (catch-all) |

### 7.3 Gateway Responsibilities

- **Routing:** Path-based proxying to upstream services
- **TLS termination:** HTTPS offloading (production)
- **Rate limiting:** `limit_req` per IP
- **Response compression:** gzip
- **Static file serving:** Uploaded images (optional, or delegate to service)
- **CORS:** Handled at Nginx level (single point of configuration)
- **Request size limit:** 5MB (for image uploads)

---

## 8. Database Architecture

### 8.1 Independent PostgreSQL per Service

Each service owns its own PostgreSQL instance — separate container, separate volume, separate credentials, separate Alembic migration chain.

| Service | Database | Container | Port | Owned Tables |
|---|---|---|---|---|
| Auth Service | `auth_db` | `auth-db` | 5433 | `users`, `refresh_tokens` |
| Core Service | `core_db` | `core-db` | 5434 | `projects`, `project_members`, `epics`, `user_stories`, `tasks`, `subtasks`, `comments` |
| Notification Service | `notification_db` | `notification-db` | 5435 | `notification_preferences`, `notifications` |

### 8.2 Cross-Service Data Integrity

- **No foreign keys across databases.** User references (`owner_id`, `assignee_id`, `reporter_id`, `author_id`) are stored as plain UUIDs.
- **Referential integrity** is maintained at the application layer: Core Service validates user existence by calling Auth Service when adding members.
- **Eventual consistency** for user display info: cached in Redis, refreshed on cache miss.
- **Orphan handling:** If a user is deleted in Auth Service, their UUID still exists in Core Service tables. API responses show "Unknown User" for unresolvable IDs.

### 8.3 Schema Conventions

All services follow the same PostgreSQL naming convention:

```
Index:       %(column_0_label)s_idx
Unique:      %(table_name)s_%(column_0_name)s_key
Check:       %(table_name)s_%(constraint_name)s_check
Foreign Key: %(table_name)s_%(column_0_name)s_fkey
Primary Key: %(table_name)s_pkey
```

---

## 9. Frontend Architecture

The frontend is a **single Next.js application** that talks exclusively to Nginx at one base URL. It has zero awareness of individual backend services.

```
NEXT_PUBLIC_API_URL=http://localhost/api/v1
```

### 9.1 Technology

- **Framework:** Next.js (App Router)
- **Language:** JavaScript
- **Styling:** Tailwind CSS + shadcn/ui
- **State Management:** Zustand (with persist for auth)
- **HTTP Client:** Axios (interceptors for JWT attachment + refresh)
- **Drag & Drop:** dnd-kit (Kanban board)

### 9.2 Route Structure

| Route | Page | Layout |
|---|---|---|
| `/login` | Login | Auth layout (centered card) |
| `/register` | Register | Auth layout (centered card) |
| `/projects` | Project list | Dashboard layout (sidebar + topbar) |
| `/projects/new` | Create project | Dashboard layout |
| `/projects/:id/backlog` | Backlog (epics + stories) | Dashboard layout |
| `/projects/:id/board` | Kanban board (primary view) | Dashboard layout |
| `/projects/:id/issues` | Table/list view (grouped tree) | Dashboard layout |
| `/projects/:id/stories/:storyId` | User story detail | Dashboard layout |
| `/projects/:id/epics` | Epic list with progress | Dashboard layout |
| `/projects/:id/settings` | Members + project settings | Dashboard layout |

### 9.3 Auth Flow (Frontend)

- **Next.js middleware** (`src/middleware.js`): checks for `access_token` cookie
  - Protected routes (`/projects/**`): redirect to `/login` if no token
  - Public routes (`/login`, `/register`): redirect to `/projects` if token exists
- **Zustand auth store**: persists `user`, `accessToken`, `refreshToken` to localStorage
- **Axios interceptors**: attach `Authorization: Bearer` header; on 401 → attempt refresh → retry; if refresh fails → logout → redirect to `/login`

---

## 10. Deployment Architecture

### 10.1 Docker Compose (Development)

10 containers total:

| Container | Image | Port | Depends On |
|---|---|---|---|
| `auth-db` | postgres:16-alpine | 5433 | — |
| `core-db` | postgres:16-alpine | 5434 | — |
| `notification-db` | postgres:16-alpine | 5435 | — |
| `redis` | valkey/valkey:7-alpine | 6379 | — |
| `rabbitmq` | rabbitmq:3.13-management-alpine | 5672, 15672 | — |
| `auth-service` | ./services/auth-service | 8001 | auth-db, redis |
| `core-service` | ./services/core-service | 8002 | core-db, redis, rabbitmq |
| `notification-service` | ./services/notification-service | 8003 | notification-db, rabbitmq |
| `frontend` | ./frontend | 3000 | — |
| `nginx` | ./nginx | 80 | auth-service, core-service, notification-service, frontend |

**Dependency chain:** Databases start first (healthcheck: `pg_isready`) → services start (healthcheck: HTTP `/health`) → Nginx starts last.

### 10.2 Production Path (Future)

| Phase | Infrastructure |
|---|---|
| Phase 1 (current) | Docker Compose on a single server |
| Phase 2 | Docker Swarm or single-node K3s |
| Phase 3 | Kubernetes with Nginx Ingress Controller, managed PostgreSQL (RDS/CloudSQL), managed Redis (ElastiCache), managed RabbitMQ (CloudAMQP) |

---

## 11. Monorepo Structure

```
issue-tracker/
├── gateway/
│   ├── Dockerfile
│   ├── cors.conf
│   ├── nginx.conf
│   └── nginx.dev.conf
│
├── services/
│   ├── auth/
│   │   ├── alembic/
│   │   │   ├── versions/
│   │   │   └── env.py
│   │   ├── app/
│   │   │   ├── api/
│   │   │   │   ├── v1/
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── auth.py
│   │   │   │   │   └── users.py
│   │   │   │   ├── __init__.py
│   │   │   │   └── deps.py
│   │   │   ├── core/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── config.py
│   │   │   │   ├── database.py
│   │   │   │   ├── exceptions.py
│   │   │   │   ├── logging.py
│   │   │   │   └── security.py
│   │   │   ├── events/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── payloads.py
│   │   │   │   └── publisher.py
│   │   │   ├── models/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── refresh_token.py
│   │   │   │   ├── role.py
│   │   │   │   └── user.py
│   │   │   ├── repositories/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── token_repo.py
│   │   │   │   └── user_repo.py
│   │   │   ├── schemas/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── auth.py
│   │   │   │   ├── common.py
│   │   │   │   └── user.py
│   │   │   ├── services/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── auth_service.py
│   │   │   │   └── user_service.py
│   │   │   ├── utils/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── constants.py
│   │   │   │   └── token.py
│   │   │   ├── __init__.py
│   │   │   └── main.py
│   │   ├── tests/
│   │   │   ├── __init__.py
│   │   │   └── conftest.py
│   │   ├── .dockerignore
│   │   ├── .env.example
│   │   ├── alembic.ini
│   │   ├── Dockerfile
│   │   ├── pyproject.toml
│   │   └── README.md
│   │
│   ├── core/
│   │   ├── alembic/
│   │   │   ├── versions/
│   │   │   └── env.py
│   │   ├── app/
│   │   │   ├── api/
│   │   │   │   ├── v1/
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── comments.py
│   │   │   │   │   ├── epics.py
│   │   │   │   │   ├── projects.py
│   │   │   │   │   ├── stories.py
│   │   │   │   │   ├── subtasks.py
│   │   │   │   │   ├── tasks.py
│   │   │   │   │   └── upload.py
│   │   │   │   ├── __init__.py
│   │   │   │   └── deps.py
│   │   │   ├── consumer/
│   │   │   │   ├── __init__.py
│   │   │   │   └── worker.py
│   │   │   ├── core/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── config.py
│   │   │   │   ├── database.py
│   │   │   │   ├── exceptions.py
│   │   │   │   └── logging.py
│   │   │   ├── events/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── payloads.py
│   │   │   │   └── publisher.py
│   │   │   ├── models/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── comment.py
│   │   │   │   ├── epic.py
│   │   │   │   ├── project.py
│   │   │   │   ├── project_member.py
│   │   │   │   ├── story.py
│   │   │   │   ├── subtask.py
│   │   │   │   ├── task.py
│   │   │   │   └── user_snap.py
│   │   │   ├── repositories/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── comment_repo.py
│   │   │   │   ├── epic_repo.py
│   │   │   │   ├── project_repo.py
│   │   │   │   ├── story_repo.py
│   │   │   │   ├── subtask_repo.py
│   │   │   │   ├── task_repo.py
│   │   │   │   └── user_snap_repo.py
│   │   │   ├── schemas/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── comment.py
│   │   │   │   ├── common.py
│   │   │   │   ├── epic.py
│   │   │   │   ├── project.py
│   │   │   │   ├── story.py
│   │   │   │   ├── subtask.py
│   │   │   │   ├── task.py
│   │   │   │   └── user_snap.py
│   │   │   ├── services/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── comment_service.py
│   │   │   │   ├── epic_service.py
│   │   │   │   ├── project_service.py
│   │   │   │   ├── story_service.py
│   │   │   │   ├── subtask_service.py
│   │   │   │   ├── task_service.py
│   │   │   │   └── upload_service.py
│   │   │   ├── utils/
│   │   │   │   ├── __init__.py
│   │   │   │   └── constants.py
│   │   │   ├── __init__.py
│   │   │   └── main.py
│   │   ├── tests/
│   │   │   ├── __init__.py
│   │   │   └── conftest.py
│   │   ├── .dockerignore
│   │   ├── .env.example
│   │   ├── alembic.ini
│   │   ├── Dockerfile
│   │   ├── pyproject.toml
│   │   └── README.md
│   │
│   └── notification/
│       ├── alembic/
│       │   ├── versions/
│       │   └── env.py
│       ├── app/
│       │   ├── api/
│       │   │   ├── v1/
│       │   │   │   ├── __init__.py
│       │   │   │   └── notifications.py
│       │   │   ├── __init__.py
│       │   │   └── deps.py
│       │   ├── consumer/
│       │   │   ├── __init__.py
│       │   │   └── worker.py
│       │   ├── core/
│       │   │   ├── __init__.py
│       │   │   ├── config.py
│       │   │   ├── database.py
│       │   │   ├── exceptions.py
│       │   │   └── logging.py
│       │   ├── events/
│       │   │   ├── __init__.py
│       │   │   ├── payloads.py
│       │   │   └── publisher.py
│       │   ├── models/
│       │   │   ├── __init__.py
│       │   │   └── notification.py
│       │   ├── repositories/
│       │   │   ├── __init__.py
│       │   │   └── notification_repo.py
│       │   ├── schemas/
│       │   │   ├── __init__.py
│       │   │   ├── common.py
│       │   │   └── notification.py
│       │   ├── services/
│       │   │   ├── __init__.py
│       │   │   └── notification_service.py
│       │   ├── utils/
│       │   │   ├── __init__.py
│       │   │   └── constants.py
│       │   ├── __init__.py
│       │   └── main.py
│       ├── tests/
│       │   ├── __init__.py
│       │   └── conftest.py
│       ├── .dockerignore
│       ├── .env.example
│       ├── alembic.ini
│       ├── Dockerfile
│       ├── pyproject.toml
│       └── README.md
│
├── shared/
│   ├── shared/
│   │   ├── __init__.py
│   │   ├── exceptions.py
│   │   ├── schemas.py
│   │   └── jwt.py
│   └── pyproject.toml
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── (auth)/
│   │   │   │   ├── login/page.jsx
│   │   │   │   ├── register/page.jsx
│   │   │   │   └── layout.jsx
│   │   │   ├── (dashboard)/
│   │   │   │   ├── projects/
│   │   │   │   │   ├── new/page.jsx
│   │   │   │   │   ├── [projectId]/
│   │   │   │   │   │   ├── backlog/page.jsx
│   │   │   │   │   │   ├── board/page.jsx
│   │   │   │   │   │   ├── issues/page.jsx
│   │   │   │   │   │   ├── stories/[storyId]/page.jsx
│   │   │   │   │   │   ├── epics/page.jsx
│   │   │   │   │   │   └── settings/page.jsx
│   │   │   │   │   └── page.jsx
│   │   │   │   └── layout.jsx
│   │   │   ├── layout.jsx
│   │   │   └── page.jsx
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── stores/
│   │   ├── lib/
│   │   ├── providers/
│   │   └── middleware.js
│   ├── public/
│   ├── package.json
│   └── Dockerfile
│
├── docs/
│   ├── HLD.md
│   ├── requirements_v2.md
│   └── product_backlog_v2.md
│
├── .env.example
├── .gitignore
├── docker-compose.yml
├── docker-compose.dev.yml
├── Makefile
└── README.md
```

---

## 12. API Design Conventions

### 12.1 Versioning

All endpoints prefixed with `/api/v1/`. Future versions use `/api/v2/` without breaking existing clients.

### 12.2 Response Format

Every API response follows a consistent envelope:

```json
{
  "success": true,
  "message": "Project created successfully",
  "data": { ... }
}
```

Error responses:

```json
{
  "success": false,
  "message": "Validation failed",
  "errors": [
    { "field": "email", "message": "Invalid email format" }
  ]
}
```

### 12.3 Pagination

List endpoints return paginated responses:

```json
{
  "success": true,
  "message": "OK",
  "data": {
    "items": [ ... ],
    "total": 42,
    "page": 1,
    "page_size": 20,
    "total_pages": 3
  }
}
```

### 12.4 Soft Delete

All delete operations are soft deletes (`is_deleted = true`). Queries filter `WHERE is_deleted = false` by default. Cascade rules:
- Delete project → cascade to epics, stories, tasks, subtasks, comments
- Delete story → cascade to tasks, subtasks
- Delete task → cascade to subtasks
- Delete epic → stories become unlinked (`epic_id = null`), NOT deleted

---

## 13. Security

| Concern | Implementation |
|---|---|
| Authentication | JWT (HS256, 15 min access, 7 day refresh, revokable) |
| Password storage | bcrypt via passlib |
| Password policy | Min 8 chars, 1 uppercase, 1 number |
| Authorization | Role-based (Owner/Member) per project, checked in Core Service |
| CORS | Configured at Nginx level, restricted to frontend origin |
| Rate limiting | Nginx `limit_req` per IP |
| Internal APIs | Not exposed through Nginx, Docker network only |
| Input validation | Pydantic v2 schemas on all request bodies |
| SQL injection | Prevented by SQLAlchemy parameterized queries |
| File upload | Format validation (PNG/JPG/GIF/WebP), size limit (5MB), filename sanitization |
| Secrets | Environment variables via `.env`, never in code |
| HTTPS | TLS termination at Nginx (production) |

---

## 14. Observability (Future)

| Layer | Tool |
|---|---|
| Logging | Structured JSON logs (Python `logging` + `structlog`) |
| Health checks | `GET /health` per service, Docker healthcheck |
| Metrics | Prometheus + Grafana (future) |
| Tracing | OpenTelemetry (future) |
| RabbitMQ monitoring | Management UI at `:15672` |

---

## 15. Decisions Log

| # | Decision | Rationale |
|---|---|---|
| 1 | **3 services** (Auth, Core, Notification) | Auth is a cross-cutting concern. Core is one bounded context (tightly coupled entities). Notification is a valid async boundary. |
| 2 | **Nginx** as gateway | Kong overkill (needs own PG, 200MB+). Custom gateway is anti-pattern. Nginx: 5MB RAM, battle-tested, K8s-ready. |
| 3 | **Independent PG per service** | True data isolation. Independent schema evolution, backups, and scaling. |
| 4 | **Local JWT validation** | Shared HS256 secret eliminates auth round-trip on every request — the #1 perf bottleneck in microservices. |
| 5 | **Redis cache for user info** | Core needs user names for display. 5-min TTL balances freshness vs performance. |
| 6 | **RabbitMQ for events** | Durable message queue. Messages survive restarts. More reliable than Redis Pub/Sub. |
| 7 | **Notification as skeleton** | Not in MVP requirements but avoids retrofitting event pipeline later. Fire-and-forget publishing from Core regardless. |
| 8 | **Internal API pattern** | `/internal/*` not exposed through Nginx. Service-to-service only via Docker DNS. |
| 9 | **No cross-DB foreign keys** | Microservices pattern. User IDs as plain UUIDs, resolved at runtime. |
| 10 | **UUID primary keys** | Prevents enumeration attacks. Better for distributed systems. |
| 11 | **Domain-based folder structure** | Each module (projects, stories, etc.) has own router/schemas/models/service. Scales better than file-type grouping. |
| 12 | **Single shared library** | DRY for JWT, enums, response schemas, base models. Installed as editable package in Docker. |
| 13 | **Soft delete everywhere** | Safer data handling. Can recover deleted items if needed. |
| 14 | **Axios over fetch** | Interceptors are more ergonomic for token refresh flow. |
| 15 | **Zustand over Redux** | Lighter, simpler API, built-in persist middleware. Sufficient for this scope. |
