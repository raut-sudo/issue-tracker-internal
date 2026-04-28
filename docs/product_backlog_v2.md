# Product Backlog v2 — Issue Tracker

> **Sprint:** Single sprint | **Duration:** 5 days (1 week) | **Total Story Points:** 107

---

## Sprint Schedule Overview

| Day   | Focus Area                              | Epic                                           | Story Points |
| ----- | --------------------------------------- | ---------------------------------------------- | ------------ |
| Day 1 | Foundation, Auth, DB                    | Epic 1 — Setup & Authentication                | 23           |
| Day 2 | Projects, Members, Epics                | Epic 2 — Projects, Members & Epics             | 22           |
| Day 3 | User Stories, Tasks, Subtasks, Backlog  | Epic 3 — Work Items & Backlog                  | 25           |
| Day 4 | Kanban Board, Drag-Drop, Filters        | Epic 4 — Kanban Board & Issue Detail           | 24           |
| Day 5 | Comments, Table View                    | Epic 5 — Comments & Table View                 | 13           |

> **Day 1 Note:** US-1.1 (Repository Scaffold & Database Schema) is a **hard blocker** — it must be completed first (target: first half of Day 1) before any other developer can begin work on US-1.2, US-1.3, or US-1.4. Once the scaffold is merged, auth stories can proceed in parallel.

---

## Epic 1 — Setup & Authentication

> **Goal:** Project scaffolding, database schema, complete auth flow (register, login, token refresh, route protection) with both backend and frontend.
>
> **Total Points:** 23

---

### US-1.1 — Repository Scaffold & Database Schema

**Points:** 7 | **Priority:** Critical | **Day:** 1 (first half — BLOCKER for all other stories)

**Description:**
As a developer, I want the repository structure, database schema, API boilerplate, and frontend shell fully set up so all subsequent work can build on a running environment.

> **⚠️ BLOCKER:** This story must be completed and merged before any other story can begin. Target completion: first half of Day 1. Once merged, US-1.2, US-1.3, and US-1.4 can proceed in parallel.

**Acceptance Criteria:**

- [ ] Monorepo with `backend/`, `frontend/`, and `notification-service/` folders, each with `dev`, `build`, `start` scripts
- [ ] `.gitignore`, `README.md`, `.env.example` for both apps
- [ ] Linting + formatting configured
- [ ] Database schema with all tables: `users`, `projects`, `project_members`, `epics`, `user_stories`, `tasks`, `subtasks`, `comments`
- [ ] All FKs, indexes, enums, and constraints in place (including Fibonacci check on story_points)
- [ ] Migration files created and runnable
- [ ] API server starts with health check (`GET /api/health → 200`)
- [ ] Global error handler returning `{ success, message, data?, errors? }`
- [ ] CORS, request validation middleware, 404 handler configured
- [ ] Frontend app starts with routing for all pages (login, register, projects, board, backlog, settings, etc.)
- [ ] Protected route wrapper (redirects to `/login` if no token)
- [ ] HTTP client with base URL + auth token attachment
- [ ] `notification-service/` (Python) scaffolded in monorepo with `dev` and `start` scripts
- [ ] Notification service connects to RabbitMQ on startup and declares `issue-tracker` topic exchange + queues for all 6 notification routing keys
- [ ] `RABBITMQ_URL`, `SENDGRID_SMTP_HOST`, `SENDGRID_SMTP_PORT`, `SENDGRID_API_KEY`, `NOTIFICATION_FROM_EMAIL` added to root `.env.example`

**Tasks:**

1. **Initialize repository & tooling**
   - 1.1 Create monorepo with `backend/` and `frontend/` folders
   - 1.2 Configure ESLint + Prettier for both apps
   - 1.3 Create `.gitignore`, `README.md`, `.env.example` files
   - 1.4 Set up `dev`, `build`, `start` scripts for both apps

2. **Design & implement database schema**
   - 2.1 Create `users` table (id, name, email unique, password_hash, created_at, updated_at)
   - 2.2 Create `projects` table (id, name, description, key unique, owner_id FK, is_deleted, timestamps)
   - 2.3 Create `project_members` table (id, project_id FK, user_id FK, role enum, joined_at; unique on project_id+user_id)
   - 2.4 Create `epics` table (id, name, description, project_id FK, reporter_id FK, is_deleted, timestamps)
   - 2.5 Create `user_stories` table (id, project_id FK, sequence_number, title, description, epic_id nullable FK, status enum with 7 values, priority enum, story_points nullable with Fibonacci check, assignee_id nullable FK, reporter_id FK, due_date, is_deleted, timestamps)
   - 2.6 Create `tasks` table (id, user_story_id FK, project_id FK, title, description, priority enum, assignee_id nullable FK, reporter_id FK, due_date, is_done default false, is_deleted, timestamps)
   - 2.7 Create `subtasks` table (id, task_id FK, project_id FK, title, description, priority enum, assignee_id nullable FK, reporter_id FK, due_date, is_done default false, is_deleted, timestamps)
   - 2.8 Create `comments` table (id, user_story_id FK, author_id FK, body, image_url nullable, timestamps)
   - 2.9 Add indexes on all FKs and frequently queried columns (status, assignee_id, is_deleted)

3. **API boilerplate & middleware**
   - 3.1 Set up API server entry point with environment-based config (port, DB URL, JWT secret, token expiry)
   - 3.2 Implement global error handler with consistent JSON response format
   - 3.3 Add request validation middleware (body/params/query schema validation)
   - 3.4 Configure CORS for frontend origin
   - 3.5 Add health check endpoint and 404 handler
   - 3.6 Set up RabbitMQ publisher connection in backend (connect on startup, expose `publishEvent(routingKey, payload)` utility used by all notification-triggering endpoints)

4. **Frontend shell & routing**
   - 4.1 Scaffold frontend with all routes registered
   - 4.2 Implement protected route wrapper (redirect to `/login` if no token)
   - 4.3 Create app layout shell (navbar with app name, user menu, logout; sidebar nav; content area)
   - 4.4 Set up HTTP client (axios/fetch wrapper) with base URL and auto-attached auth token

5. **Unit tests — Setup**
   - 5.1 Configure test runner for backend (Jest or equivalent)
   - 5.2 Configure test runner for frontend (Vitest/Jest or equivalent)
   - 5.3 Write tests for health check endpoint (200 response, correct JSON format)
   - 5.4 Write tests for 404 handler and global error handler format

6. **Notification Service — Scaffold & infrastructure**
   - 6.1 Scaffold `notification-service/` as a Python project in the monorepo (pyproject.toml / requirements.txt, `dev` and `start` scripts)
   - 6.2 Implement RabbitMQ connection via aio-pika: connect on startup, declare `issue-tracker` topic exchange, declare and bind queues for all 6 notification routing keys (`member.added`, `member.removed`, `ownership.transferred`, `story.assigned`, `story.unassigned`, `comment.created`)
   - 6.3 Configure FastAPI-Mail with SendGrid SMTP transport (host, port, API key, sender address loaded from environment)
   - 6.4 Build base consumer loop: subscribe to all queues, route each incoming message to the appropriate event handler function
   - 6.5 Unit test: mock RabbitMQ connection — verify exchange and all 6 queues are declared; verify consumer loop dispatches to correct handler per routing key

---

### US-1.2 — User Registration

**Points:** 5 | **Priority:** Critical | **Day:** 1 (after US-1.1 is merged — can run in parallel with US-1.3, US-1.4)

**Description:**
As a new user, I want to register with my name, email, and password (meeting the password policy) so I can access the issue tracker.

**Acceptance Criteria:**

- [ ] `POST /api/auth/register` accepts `{ name, email, password }`
- [ ] Validates: name required, email format + unique, password min 8 chars with 1 number + 1 uppercase
- [ ] Password hashed (bcrypt) before storage
- [ ] Returns created user (id, name, email) — no password in response
- [ ] Returns 409 if email exists, 422 with field-level errors for validation failures
- [ ] Frontend: `/register` page with form, inline field validation, server error display
- [ ] On success: redirect to `/login`

**Tasks:**

1. **Backend — Registration endpoint**
   - 1.1 Create `POST /api/auth/register` route and controller
   - 1.2 Implement input validation schema (name required, email format, password policy: min 8, 1 num, 1 uppercase)
   - 1.3 Check email uniqueness — return 409 if duplicate
   - 1.4 Hash password with bcrypt before insert
   - 1.5 Insert user into `users` table, return user object (no password_hash)

2. **Frontend — Register page**
   - 2.1 Create `/register` page layout (card with form)
   - 2.2 Build form with fields: name, email, password, confirm password
   - 2.3 Implement inline validation (required, email format, password rules, password match)
   - 2.4 Submit form → call API → handle success (redirect to login) and errors (display server errors)

3. **Unit tests — Registration**
   - 3.1 Test successful registration returns 201 with user (no password)
   - 3.2 Test duplicate email returns 409
   - 3.3 Test weak password returns 422 (missing uppercase, missing number, too short)
   - 3.4 Test missing/invalid fields return 422 with field-level errors
   - 3.5 Test password is hashed in DB (not stored as plaintext)

---

### US-1.3 — User Login & Token Issuance

**Points:** 5 | **Priority:** Critical | **Day:** 1 (after US-1.1 is merged — can run in parallel with US-1.2, US-1.4)

**Description:**
As a registered user, I want to log in with email and password and receive JWT access + refresh tokens so I can access protected resources.

**Acceptance Criteria:**

- [ ] `POST /api/auth/login` accepts `{ email, password }`
- [ ] Returns 401 for invalid credentials (generic message, no hint which field is wrong)
- [ ] On success: returns `{ accessToken, refreshToken, user: { id, name, email } }`
- [ ] Access token: short-lived (15 min), contains user id
- [ ] Refresh token: long-lived (7 days), stored in DB
- [ ] Frontend: `/login` page with form, error display
- [ ] On success: store tokens, set auth context, redirect to `/projects`

**Tasks:**

1. **Backend — Login endpoint**
   - 1.1 Create `POST /api/auth/login` route and controller
   - 1.2 Look up user by email — return 401 if not found (generic message)
   - 1.3 Compare password hash with bcrypt — return 401 if mismatch
   - 1.4 Generate JWT access token (short-lived, user id in payload)
   - 1.5 Generate refresh token, store in DB (or separate `refresh_tokens` table)
   - 1.6 Return tokens + user object

2. **Frontend — Login page**
   - 2.1 Create `/login` page layout (card with form)
   - 2.2 Build form with email + password fields
   - 2.3 Submit → call API → on success: store tokens (localStorage/cookie), update auth context, redirect to `/projects`
   - 2.4 Handle error: display generic "Invalid credentials" message

3. **Frontend — Auth context**
   - 3.1 Create auth context/store with `user`, `isAuthenticated`, `login()`, `logout()`, `getToken()`
   - 3.2 On app load: check for existing tokens → validate → set context
   - 3.3 Expose auth state to all components

4. **Unit tests — Login**
   - 4.1 Test successful login returns 200 with accessToken, refreshToken, user
   - 4.2 Test invalid email returns 401
   - 4.3 Test invalid password returns 401 (same message as invalid email)
   - 4.4 Test tokens have correct expiry and payload structure
   - 4.5 Test refresh token is stored in DB

---

### US-1.4 — Token Refresh, Logout & Route Protection

**Points:** 6 | **Priority:** Critical | **Day:** 1 (after US-1.1 is merged — can run in parallel with US-1.2, US-1.3)

**Description:**
As a logged-in user, I want my session to auto-refresh, be able to log out, and have all routes protected so only authenticated users can access the app.

**Acceptance Criteria:**

- [ ] `POST /api/auth/refresh` returns new access token from valid refresh token; 401 if expired/invalid
- [ ] `POST /api/auth/logout` invalidates refresh token
- [ ] Auth middleware on all `/api/*` routes (except `/api/auth/*`) — extracts Bearer token, verifies, attaches `req.user`
- [ ] Returns 401 if token missing/expired/invalid
- [ ] Frontend: HTTP interceptor auto-refreshes on 401; if refresh fails → clear state → redirect to `/login`
- [ ] Logout button in navbar → calls API → clears state → redirects to `/login`

**Tasks:**

1. **Backend — Refresh & Logout endpoints**
   - 1.1 Create `POST /api/auth/refresh` — validate refresh token, return new access token (optionally rotate refresh token)
   - 1.2 Return 401 if refresh token expired or not found in DB
   - 1.3 Create `POST /api/auth/logout` — remove refresh token from DB
   - 1.4 Return 200 on successful logout

2. **Backend — Auth middleware**
   - 2.1 Create auth middleware that extracts `Authorization: Bearer <token>`
   - 2.2 Verify JWT — decode payload — attach `req.user = { id, email }` to request
   - 2.3 Return 401 if token missing, expired, or invalid signature
   - 2.4 Apply middleware to all `/api/*` routes except `/api/auth/*` and `/api/health`

3. **Frontend — Token refresh interceptor**
   - 3.1 Add HTTP interceptor: on 401 response → call `/api/auth/refresh` → retry original request with new token
   - 3.2 If refresh also returns 401 → clear tokens and auth state → redirect to `/login`
   - 3.3 Queue concurrent requests during refresh (avoid multiple refresh calls)

4. **Frontend — Logout flow**
   - 4.1 Add logout button to navbar user menu
   - 4.2 On click: call `/api/auth/logout` → clear local tokens/state → redirect to `/login`

5. **Unit tests — Auth middleware & refresh**
   - 5.1 Test middleware rejects request with no token (401)
   - 5.2 Test middleware rejects expired token (401)
   - 5.3 Test middleware passes valid token and attaches user to request
   - 5.4 Test refresh endpoint returns new access token for valid refresh token
   - 5.5 Test refresh endpoint returns 401 for expired/invalid refresh token
   - 5.6 Test logout invalidates refresh token (subsequent refresh returns 401)

---

## Epic 2 — Projects, Members & Epics

> **Goal:** Full project lifecycle (create, list, delete, settings), member management, ownership transfer, and epic CRUD with progress tracking.
>
> **Total Points:** 22

---

### US-2.1 — Create & List Projects

**Points:** 5 | **Priority:** Critical | **Day:** 2

**Description:**
As a logged-in user, I want to create projects with auto-generated keys and see all projects I belong to so I can organize my work.

**Acceptance Criteria:**

- [ ] `POST /api/projects` accepts `{ name, description? }` — creates project, auto-generates unique key (3–4 uppercase letters from name; appends number if key exists)
- [ ] Creator added to `project_members` with role = `owner`
- [ ] Returns created project with id, name, description, key, owner, created_at
- [ ] 422 if name missing
- [ ] `GET /api/projects` returns all projects where user is a member (is_deleted = false), includes: id, name, description, key, role, member count, created_at
- [ ] Sorted by most recently created
- [ ] Frontend: `/projects` page — project cards with name, key, description, role badge, member count
- [ ] "Create Project" button → `/projects/new` page with name + description form → on success redirect to `/projects/:id/backlog`

**Tasks:**

1. **Backend — Create project**
   - 1.1 Create `POST /api/projects` route and controller
   - 1.2 Implement key generation: extract first 3–4 uppercase letters from name
   - 1.3 Check key uniqueness — if duplicate, append incrementing number (SHOP → SHOP1 → SHOP2)
   - 1.4 Insert project into `projects` table
   - 1.5 Insert creator into `project_members` with role = `owner`
   - 1.6 Return created project

2. **Backend — List projects**
   - 2.1 Create `GET /api/projects` route and controller
   - 2.2 Query projects joined with project_members where user_id = current user and is_deleted = false
   - 2.3 Include member count (aggregate), user's role in each project
   - 2.4 Sort by created_at descending

3. **Frontend — Projects list page**
   - 3.1 Create `/projects` page with project cards/list layout
   - 3.2 Each card shows: name, key, description snippet, role badge (Owner/Member), member count
   - 3.3 Click card → navigate to `/projects/:id/backlog`
   - 3.4 "Create Project" button → navigate to `/projects/new`

4. **Frontend — Create project page**
   - 4.1 Create `/projects/new` page with name (required) + description (optional) form
   - 4.2 Submit → call API → redirect to `/projects/:id/backlog` on success
   - 4.3 Display validation errors inline

5. **Unit tests — Projects**
   - 5.1 Test create project returns 201 with generated key and owner membership
   - 5.2 Test duplicate key generates incremented key (SHOP → SHOP1)
   - 5.3 Test missing name returns 422
   - 5.4 Test list returns only user's non-deleted projects with correct role
   - 5.5 Test list returns empty array for user with no projects

---

### US-2.2 — Project Settings & Member Management

**Points:** 6 | **Priority:** High | **Day:** 2

**Description:**
As a project Owner, I want to add/remove members by email and see all project members, so I can control who has access.

**Acceptance Criteria:**

- [ ] `POST /api/projects/:id/members` — Owner only, accepts `{ email }`, adds user as member
- [ ] 404 if user not found, 409 if already a member, 403 if requester is not Owner
- [ ] `DELETE /api/projects/:id/members/:userId` — Owner only, cannot remove self (400)
- [ ] `GET /api/projects/:id/members` — returns list (id, name, email, role, joined_at)
- [ ] Frontend: `/projects/:id/settings` — member list with role badges
- [ ] Owner sees: add member input (email) + button, remove button next to each member (except self)
- [ ] Members see: read-only member list

**Tasks:**

1. **Backend — Member endpoints**
   - 1.1 Create `POST /api/projects/:id/members` — validate Owner role, look up user by email
   - 1.2 Return 404 if user doesn't exist, 409 if already member
   - 1.3 Insert into `project_members` with role = `member`
   - 1.4 Create `DELETE /api/projects/:id/members/:userId` — validate Owner, prevent self-removal (400)
   - 1.5 Remove membership record
   - 1.6 Create `GET /api/projects/:id/members` — return member list

2. **Backend — Role authorization middleware**
   - 2.1 Create middleware to check if current user is a member of the project (attach role to request)
   - 2.2 Create Owner-only guard middleware (returns 403 if not Owner)

3. **Frontend — Settings page**
   - 3.1 Create `/projects/:id/settings` page layout
   - 3.2 Fetch and display member list with role badges
   - 3.3 Owner view: add member input field (email) + add button, remove button next to each non-self member
   - 3.4 Member view: read-only member list
   - 3.5 Handle API errors (user not found, already member) with inline messages

4. **Unit tests — Members**
   - 4.1 Test add member succeeds (Owner adds valid user)
   - 4.2 Test add member returns 404 for non-existent email
   - 4.3 Test add member returns 409 for duplicate member
   - 4.4 Test add member returns 403 for non-Owner
   - 4.5 Test remove member succeeds, returns 400 for self-removal
   - 4.6 Test list members returns all members with correct roles

5. **Notifications — Membership events**
   - 5.1 Backend: after successfully adding a member, call `publishEvent('member.added', { userId, userEmail, userName, projectId, projectName, projectKey, actorName })`
   - 5.2 Backend: after successfully removing a member, call `publishEvent('member.removed', { userId, userEmail, userName, projectId, projectName, actorName })`
   - 5.3 Notification Service: implement `member.added` handler — compose and send "You've been added to {projectName}" email to the added user via FastAPI-Mail (SendGrid SMTP)
   - 5.4 Notification Service: implement `member.removed` handler — compose and send "You've been removed from {projectName}" email to the removed user
   - 5.5 Unit tests: verify `member.added` event published with correct payload; verify `member.removed` event published; verify email recipient and subject line for each handler

---

### US-2.3 — Ownership Transfer & Soft-Delete Project

**Points:** 6 | **Priority:** High | **Day:** 2

**Description:**
As a project Owner, I want to transfer ownership to another member and soft-delete the project for full lifecycle control.

**Acceptance Criteria:**

- [ ] `PATCH /api/projects/:id/transfer` accepts `{ newOwnerId }` — Owner only
- [ ] Updates roles: new owner → `owner`, old owner → `member`; updates `projects.owner_id`
- [ ] 403 if not Owner, 400 if target not a member
- [ ] `DELETE /api/projects/:id` — Owner only, sets is_deleted = true, cascades to all epics, stories, tasks, subtasks
- [ ] 403 if not Owner
- [ ] Deleted project excluded from project list
- [ ] Frontend: settings page has "Transfer Ownership" (member dropdown + confirm) and "Delete Project" (button + confirmation dialog) — Owner only

**Tasks:**

1. **Backend — Ownership transfer**
   - 1.1 Create `PATCH /api/projects/:id/transfer` — validate Owner, validate target is a member
   - 1.2 Update `project_members` roles (swap owner/member)
   - 1.3 Update `projects.owner_id`
   - 1.4 Return updated project

2. **Backend — Soft-delete project**
   - 2.1 Create `DELETE /api/projects/:id` — validate Owner
   - 2.2 Set `projects.is_deleted = true`
   - 2.3 Cascade: set is_deleted = true on all epics, user_stories, tasks, subtasks in the project
   - 2.4 Return 200

3. **Frontend — Transfer & delete UI**
   - 3.1 Add "Transfer Ownership" section to settings page (Owner only) — member dropdown + confirm button
   - 3.2 Add "Delete Project" section (Owner only) — delete button + confirmation dialog with project name re-type
   - 3.3 On transfer success: update local state (role changes)
   - 3.4 On delete success: redirect to `/projects`

4. **Unit tests — Transfer & delete**
   - 4.1 Test transfer updates roles correctly
   - 4.2 Test transfer returns 403 for non-Owner, 400 for non-member target
   - 4.3 Test soft-delete sets is_deleted on project + cascades to children
   - 4.4 Test deleted project excluded from GET /api/projects
   - 4.5 Test non-Owner cannot delete (403)

5. **Notifications — Ownership transfer event**
   - 5.1 Backend: after ownership transfer completes, call `publishEvent('ownership.transferred', { newOwnerId, newOwnerEmail, newOwnerName, previousOwnerId, previousOwnerEmail, previousOwnerName, projectId, projectName })`
   - 5.2 Notification Service: implement `ownership.transferred` handler — send "You are now the owner of {projectName}" email to the new owner AND "Your role in {projectName} has changed to Member" email to the previous owner
   - 5.3 Unit tests: verify event published with correct payload after transfer; verify two separate emails composed with correct recipients and subject lines

---

### US-2.4 — Epic CRUD & Progress Tracking

**Points:** 5 | **Priority:** High | **Day:** 2

**Description:**
As a project member, I want to create, edit, list, and delete epics, and see story completion progress per epic, so I can group related work.

**Acceptance Criteria:**

- [ ] `POST /api/projects/:id/epics` — any member, accepts `{ name, description? }`, auto-sets reporter
- [ ] `GET /api/projects/:id/epics` — returns non-deleted epics with story count + done count
- [ ] `GET /api/projects/:id/epics/:epicId` — epic detail with linked stories
- [ ] `PATCH /api/projects/:id/epics/:epicId` — update name/description
- [ ] `DELETE /api/projects/:id/epics/:epicId` — soft-delete (Owner: any, Member: own only); stories NOT deleted (unlinked)
- [ ] Frontend: `/projects/:id/epics` page — epic list with "X / Y stories done" progress bars
- [ ] Epic creation done via the Create Dialog (built in US-3.4)

**Tasks:**

1. **Backend — Epic CRUD endpoints**
   - 1.1 Create `POST /api/projects/:id/epics` — validate member, insert epic, set reporter_id
   - 1.2 Create `GET /api/projects/:id/epics` — query non-deleted epics with aggregated story count + done count (status = Done)
   - 1.3 Create `GET /api/projects/:id/epics/:epicId` — return epic detail with linked stories list
   - 1.4 Create `PATCH /api/projects/:id/epics/:epicId` — partial update (name, description)
   - 1.5 Create `DELETE /api/projects/:id/epics/:epicId` — soft-delete with role check; set epic_id = null on linked stories (unlink, not delete)

2. **Frontend — Epics list page**
   - 2.1 Create `/projects/:id/epics` page
   - 2.2 Display epic cards/list with name, description, progress bar ("X / Y stories done")
   - 2.3 Click epic → expand or navigate to detail (shows linked stories)
   - 2.4 Edit epic inline (name, description)
   - 2.5 Delete button with role-based visibility + confirmation dialog

3. **Unit tests — Epics**
   - 3.1 Test create epic returns 201, reporter auto-set
   - 3.2 Test list epics returns progress counts correctly
   - 3.3 Test delete epic soft-deletes and unlinks stories (epic_id set to null)
   - 3.4 Test Member can delete own epic, cannot delete others' (403)
   - 3.5 Test Owner can delete any epic
   - 3.6 Test non-member cannot access epics (403)

---

## Epic 3 — Work Items & Backlog

> **Goal:** Full CRUD for user stories (with 7-status workflow), tasks, subtasks, and the Backlog page with promote-to-Todo flow.
>
> **Total Points:** 25

---

### US-3.1 — User Story CRUD & Status Workflow

**Points:** 9 | **Priority:** Critical | **Day:** 3

**Description:**
As a project member, I want to create, edit, list, filter, search, and delete user stories with the full 7-status workflow and status change restrictions.

**Acceptance Criteria:**

- [ ] `POST /api/projects/:id/stories` — accepts `{ title, description?, epicId?, priority, storyPoints?, assigneeId?, dueDate?, status? }`, auto-sets reporter, sequence_number
- [ ] Issue ID displayed as `<key>-<seq>` (e.g. SHOP-1) — computed, not stored as single field
- [ ] Status defaults to Backlog or Todo (based on request param)
- [ ] Validates: title required, priority enum, storyPoints ∈ Fibonacci if set, assigneeId must be project member
- [ ] `GET /api/projects/:id/stories` — returns non-deleted stories with filters: assignee, priority, status, epic, search (title), sortBy + sortOrder
- [ ] Includes: all fields + reporter name + assignee name + task count + tasks done count
- [ ] `PATCH /api/projects/:id/stories/:storyId` — partial update; **status change rule**: if assigned, only assignee or Owner can change status (403 otherwise)
- [ ] `DELETE /api/projects/:id/stories/:storyId` — soft-delete with cascade to tasks + subtasks; Owner: any, Member: own only
- [ ] `GET /api/projects/:id/stories/:storyId` — full detail with tasks summary

**Tasks:**

1. **Backend — Create user story**
   - 1.1 Create `POST /api/projects/:id/stories` route and controller
   - 1.2 Auto-generate sequence_number (next in project)
   - 1.3 Validate all fields (title required, enums, Fibonacci check, assignee must be member)
   - 1.4 Set reporter_id = current user, status = Backlog or Todo based on input
   - 1.5 Return created story with all fields + computed ID (key-seq)

2. **Backend — List user stories with filters**
   - 2.1 Create `GET /api/projects/:id/stories` with query params: assignee, priority (csv), status (csv), epic, search (ILIKE on title)
   - 2.2 Join with users table for reporter/assignee names
   - 2.3 Aggregate task count + tasks done count per story
   - 2.4 Support sortBy (title, priority, status, story_points, due_date, created_at) + sortOrder (asc/desc)
   - 2.5 Default sort: priority desc, created_at desc

3. **Backend — Update user story**
   - 3.1 Create `PATCH /api/projects/:id/stories/:storyId`
   - 3.2 Accept partial update of any editable field
   - 3.3 Implement status change restriction: if story has assignee and status is changing, check that current user is assignee or Owner; return 403 otherwise
   - 3.4 Validate same constraints as create
   - 3.5 Auto-update `updated_at`

4. **Backend — Get story detail & soft-delete**
   - 4.1 Create `GET /api/projects/:id/stories/:storyId` — return full story with tasks summary
   - 4.2 Create `DELETE /api/projects/:id/stories/:storyId` — soft-delete with role check
   - 4.3 Cascade: set is_deleted = true on all child tasks and their subtasks

5. **Unit tests — User stories**
   - 5.1 Test create story with valid data returns 201, correct sequence number
   - 5.2 Test create story with invalid Fibonacci story points returns 422
   - 5.3 Test create story with non-member assignee returns 422
   - 5.4 Test list stories with filters returns correct subset
   - 5.5 Test status change restriction: non-assignee/non-owner on assigned story returns 403
   - 5.6 Test status change allowed for assignee, Owner, and on unassigned stories
   - 5.7 Test soft-delete cascades to tasks and subtasks
   - 5.8 Test Member can only delete own stories, Owner can delete any

6. **Notifications — Story assignment events**
   - 6.1 Backend: in PATCH story handler, detect assignee change — if `assignee_id` transitions from null/different → a user, call `publishEvent('story.assigned', { assigneeId, assigneeEmail, assigneeName, storyId, storyKey, storyTitle, projectName, actorName })`
   - 6.2 Backend: in PATCH story handler, if `assignee_id` transitions from a user → null, call `publishEvent('story.unassigned', { previousAssigneeId, previousAssigneeEmail, previousAssigneeName, storyId, storyKey, storyTitle, projectName })`
   - 6.3 Backend: no event published if `assignee_id` is absent from the PATCH request or is unchanged
   - 6.4 Notification Service: implement `story.assigned` handler — send "You've been assigned to {storyKey}: {storyTitle}" email to the assignee
   - 6.5 Notification Service: implement `story.unassigned` handler — send "You've been unassigned from {storyKey}: {storyTitle}" email to the previous assignee
   - 6.6 Unit tests: verify `story.assigned` published when assignee is set/changed; verify `story.unassigned` published when assignee cleared; verify no event when assignee field is unchanged; verify email recipient and subject for each handler

---

### US-3.2 — Task & Subtask CRUD

**Points:** 5 | **Priority:** Critical | **Day:** 3

**Description:**
As a project member, I want to create, edit, list, toggle done, and delete tasks under a user story, and subtasks under a task.

**Acceptance Criteria:**

- [ ] `POST /api/projects/:id/stories/:storyId/tasks` — any member, accepts `{ title, description?, priority, assigneeId?, dueDate? }`, auto-sets reporter, is_done = false
- [ ] `GET /api/projects/:id/stories/:storyId/tasks` — non-deleted tasks with subtask count + done count
- [ ] `PATCH /api/projects/:id/stories/:storyId/tasks/:taskId` — partial update including `is_done` toggle
- [ ] `DELETE /api/projects/:id/stories/:storyId/tasks/:taskId` — soft-delete, cascade to subtasks
- [ ] Same CRUD pattern for subtasks under tasks
- [ ] Subtask deletion does NOT cascade further

**Tasks:**

1. **Backend — Task CRUD**
   - 1.1 Create `POST /api/projects/:id/stories/:storyId/tasks` — validate member, validate story exists, insert task
   - 1.2 Create `GET /api/projects/:id/stories/:storyId/tasks` — list non-deleted tasks with subtask aggregates
   - 1.3 Create `PATCH .../tasks/:taskId` — partial update (title, description, priority, assignee, due_date, is_done)
   - 1.4 Create `DELETE .../tasks/:taskId` — soft-delete with role check; cascade to subtasks

2. **Backend — Subtask CRUD**
   - 2.1 Create `POST /api/projects/:id/tasks/:taskId/subtasks` — validate member, validate task exists, insert subtask
   - 2.2 Create `GET /api/projects/:id/tasks/:taskId/subtasks` — list non-deleted subtasks
   - 2.3 Create `PATCH .../subtasks/:subtaskId` — partial update (title, description, priority, assignee, due_date, is_done)
   - 2.4 Create `DELETE .../subtasks/:subtaskId` — soft-delete with role check

3. **Unit tests — Tasks & Subtasks**
   - 3.1 Test create task returns 201, is_done defaults to false
   - 3.2 Test toggle is_done on task updates correctly
   - 3.3 Test delete task cascades soft-delete to subtasks
   - 3.4 Test create subtask under valid task returns 201
   - 3.5 Test delete subtask does not affect parent task
   - 3.6 Test role-based deletion (Member: own only, Owner: any)

---

### US-3.3 — Backlog Page

**Points:** 5 | **Priority:** Critical | **Day:** 3

**Description:**
As a project member, I want a Backlog page showing epics and their stories (with status), with a "Move to Todo" button to promote stories to the Kanban board.

**Acceptance Criteria:**

- [ ] `/projects/:id/backlog` renders two-section layout: Epics panel (left/top) + Stories list (main)
- [ ] Epics panel shows epics with "X / Y stories done" progress indicators
- [ ] Stories list shows all stories for selected epic (or all): title, status, priority badge, story points, assignee, epic, due date
- [ ] "Move to Todo" button on Backlog-status stories — calls PATCH to set status = Todo
- [ ] Button hidden for stories already in Todo or above
- [ ] Sorted by priority (Critical → Low)
- [ ] Filters: epic (multi-select), priority (multi-select), assignee (multi-select)
- [ ] Live search by title (debounced)
- [ ] Click story → opens detail side drawer
- [ ] "Create" button opens Create Dialog (stories default to Backlog status)

**Tasks:**

1. **Frontend — Backlog layout**
   - 1.1 Create `/projects/:id/backlog` page with two-section layout
   - 1.2 Build Epics panel — fetch epics, show name + progress bar ("X/Y done")
   - 1.3 Clicking an epic filters the stories list to that epic; "All" option shows all

2. **Frontend — Stories list**
   - 2.1 Fetch stories from API (all statuses for backlog view)
   - 2.2 Render story rows: title, status badge, priority badge, story points, assignee avatar, epic name, due date
   - 2.3 Implement "Move to Todo" button — visible only on Backlog-status stories
   - 2.4 On click: call PATCH API with status = `todo` → update list optimistically
   - 2.5 Sort by priority descending

3. **Frontend — Backlog filters & search**
   - 3.1 Add filter bar: epic (multi-select), priority (multi-select), assignee (multi-select)
   - 3.2 Add search input (debounced, 300ms)
   - 3.3 Apply filters client-side on fetched data (or as API query params)
   - 3.4 "Clear filters" button

4. **Frontend — Create from Backlog**
   - 4.1 Add "Create" button that opens the Create Dialog
   - 4.2 Pass context = backlog so User Story tab defaults status to Backlog
   - 4.3 On success: refresh stories list

5. **Unit tests — Backlog**
   - 5.1 Test "Move to Todo" calls API with correct status update
   - 5.2 Test button visibility: shown for Backlog stories, hidden for Todo+ stories
   - 5.3 Test filter combinations render correct subset of stories
   - 5.4 Test search filters by title correctly

---

### US-3.4 — Create Dialog (Dual-Context)

**Points:** 6 | **Priority:** High | **Day:** 3

**Description:**
As a project member, I want a reusable Create Dialog with Epic/User Story toggle tabs that sets the correct default status depending on where it's opened (Backlog vs Board).

**Acceptance Criteria:**

- [ ] Modal with toggle tab at top: Epic | User Story
- [ ] Epic tab: name (required), description (optional) → submit creates epic
- [ ] User Story tab: title, description, priority, story points (Fibonacci dropdown), assignee (member dropdown), due date (picker), epic (dropdown)
- [ ] From Backlog: status defaults to Backlog
- [ ] From Board: status defaults to Todo
- [ ] Tasks/subtasks NOT creatable from this dialog (they're created from story/task detail)
- [ ] Close on success, Escape key, or clicking outside
- [ ] Inline validation on all required fields

**Tasks:**

1. **Frontend — Dialog shell**
   - 1.1 Build reusable modal component (overlay, close on Escape/outside click, focus trap)
   - 1.2 Implement toggle tab header: Epic | User Story
   - 1.3 Accept `context` prop (backlog | board) to determine default status

2. **Frontend — Epic creation form**
   - 2.1 Build Epic tab form: name (required) + description (markdown textarea)
   - 2.2 Inline validation: name required
   - 2.3 Submit → call `POST /api/projects/:id/epics` → close dialog, trigger refresh

3. **Frontend — User Story creation form**
   - 3.1 Build User Story tab form: title (required), description (textarea), priority (dropdown, default Medium), story points (Fibonacci dropdown: 1,2,3,5,8,13,21 + empty), assignee (member dropdown), due date (date picker), epic (dropdown from project epics + "None")
   - 3.2 Auto-set status based on context prop
   - 3.3 Inline validation: title required
   - 3.4 Submit → call `POST /api/projects/:id/stories` → close dialog, trigger refresh

4. **Unit tests — Create Dialog**
   - 4.1 Test Epic creation calls correct API with form data
   - 4.2 Test User Story from backlog context sets status = Backlog
   - 4.3 Test User Story from board context sets status = Todo
   - 4.4 Test validation prevents submit with empty title/name
   - 4.5 Test story points dropdown only shows Fibonacci values

---

## Epic 4 — Kanban Board & Issue Detail

> **Goal:** 6-column Kanban board with drag-and-drop (with status restrictions), filters, search, and full User Story detail side drawer with tasks/subtasks management.
>
> **Total Points:** 24

---

### US-4.1 — Kanban Board Layout & Story Cards

**Points:** 5 | **Priority:** Critical | **Day:** 4

**Description:**
As a project member, I want a Kanban board with 6 columns showing user story cards (sorted by priority) so I can visualize active work.

**Acceptance Criteria:**

- [ ] `/projects/:id/board` renders 6 columns: Todo, In Progress, In Review, Testing, Ready for Production, Done
- [ ] Only stories with status Todo+ appear (no Backlog stories)
- [ ] Column headers show status name + story count
- [ ] Cards display: title, priority (color badge), assignee (avatar/initials), due date (highlight if overdue), story points, task progress ("3/5 done")
- [ ] Cards do NOT show: story ID, comment count
- [ ] Cards sorted within columns by priority: Critical → High → Medium → Low
- [ ] Empty columns show "No stories" placeholder
- [ ] Loading skeleton while fetching

**Tasks:**

1. **Frontend — Board layout**
   - 1.1 Create `/projects/:id/board` page with 6-column horizontal layout
   - 1.2 Render column headers with status name + story count badge
   - 1.3 Fetch stories from API (status != Backlog) and distribute into columns by status

2. **Frontend — Story card component**
   - 2.1 Build story card: title, priority badge (color-coded: Critical=red, High=orange, Medium=yellow, Low=green), assignee avatar/initials, due date (red if overdue), story points badge, task progress indicator (e.g. "3/5")
   - 2.2 Exclude: story ID, comment count
   - 2.3 Click card → open detail side drawer (wired in US-4.3)

3. **Frontend — Column sorting & empty states**
   - 3.1 Sort cards within each column by priority descending (Critical first)
   - 3.2 Show "No stories" placeholder in empty columns
   - 3.3 Add loading skeleton for initial fetch

4. **Unit tests — Board layout**
   - 4.1 Test stories distributed to correct columns by status
   - 4.2 Test Backlog stories excluded from board
   - 4.3 Test cards sorted by priority within each column
   - 4.4 Test card displays correct fields (and omits ID, comment count)
   - 4.5 Test overdue due date is visually highlighted

---

### US-4.2 — Drag-and-Drop & Status Change Restrictions

**Points:** 8 | **Priority:** Critical | **Day:** 4

**Description:**
As a project member, I want to drag cards between columns to change status, with the restriction that assigned stories can only be dragged by the assignee or Owner.

**Acceptance Criteria:**

- [ ] Drag and drop between any two of the 6 columns
- [ ] On drop: calls `PATCH /api/projects/:id/stories/:storyId` with new status
- [ ] If story has assignee and current user is neither assignee nor Owner → card is non-draggable (visual cue: reduced opacity, cursor: not-allowed)
- [ ] Backend enforces same rule: returns 403 if unauthorized
- [ ] Optimistic UI: card moves immediately, reverts on API error with error toast
- [ ] Card maintains priority-sorted position in new column

**Tasks:**

1. **Frontend — Drag-and-drop library setup**
   - 1.1 Integrate drag-and-drop library (e.g. dnd-kit, react-beautiful-dnd, or equivalent)
   - 1.2 Make each column a droppable zone
   - 1.3 Make each card a draggable item

2. **Frontend — Drag restriction logic**
   - 2.1 Compute draggability per card: if story.assignee exists and user is not assignee and user is not Owner → isDraggable = false
   - 2.2 Non-draggable cards: reduced opacity, `cursor: not-allowed`, drag events suppressed
   - 2.3 Draggable cards: normal styling with drag handle

3. **Frontend — Drop handler & optimistic update**
   - 3.1 On drop: determine target column's status
   - 3.2 Optimistically move card to new column in correct priority-sorted position
   - 3.3 Call PATCH API with new status
   - 3.4 On success: show success toast
   - 3.5 On 403/error: revert card to original column, show error toast

4. **Unit tests — Drag-and-drop**
   - 4.1 Test drop handler calls PATCH with correct status
   - 4.2 Test card draggability: non-draggable when assigned to another user (non-Owner)
   - 4.3 Test card draggable when user is assignee
   - 4.4 Test card draggable when user is Owner (regardless of assignee)
   - 4.5 Test optimistic revert on API error

---

### US-4.3 — User Story Detail Side Drawer

**Points:** 5 | **Priority:** Critical | **Day:** 4

**Description:**
As a project member, I want to click a story card and see a side drawer with all fields (inline-editable), tasks with subtasks, and comments.

**Acceptance Criteria:**

- [ ] Side drawer slides in from right on card click
- [ ] Editable fields (click-to-edit): title, description (markdown), status, priority, story points, assignee, due date, epic
- [ ] Status dropdown respects restriction rule (disabled if user is not assignee/Owner on assigned stories)
- [ ] Read-only: story ID (SHOP-1), reporter, created_at, updated_at
- [ ] Tasks section: list of tasks with title, assignee, priority, due date, done/not-done checkbox toggle
- [ ] "Add Task" button → inline create form
- [ ] Click task → expand to show task detail (editable) + subtasks list with done/not-done toggles + "Add Subtask" button
- [ ] Comments section at bottom (wired in Epic 5)
- [ ] Close: X button, Escape, click outside
- [ ] Direct URL `/projects/:id/stories/:storyId` opens full-page detail

**Tasks:**

1. **Frontend — Side drawer component**
   - 1.1 Build side drawer (slides from right, overlay backdrop)
   - 1.2 Close on X button, Escape key, backdrop click
   - 1.3 Wire to board: clicking card opens drawer with story ID

2. **Frontend — Story fields (inline edit)**
   - 2.1 Display read-only fields: story ID, reporter, timestamps
   - 2.2 Build click-to-edit for: title (text input), description (markdown editor/textarea), status (dropdown with 7 values — disabled if restriction applies), priority (dropdown), story points (Fibonacci dropdown), assignee (member dropdown), due date (date picker), epic (dropdown)
   - 2.3 On blur/Enter: call PATCH API → save field → show success indicator
   - 2.4 On error: revert field, show error

3. **Frontend — Tasks section**
   - 3.1 Fetch tasks for the story, render list: title, assignee, priority, due date, checkbox (is_done)
   - 3.2 Checkbox toggle → call PATCH to update is_done
   - 3.3 "Add Task" button → inline form (title, priority, assignee) → call POST → add to list
   - 3.4 Click task row → expand accordion showing: editable task fields (title, description, assignee, priority, due date) + subtask list

4. **Frontend — Subtasks section (inside expanded task)**
   - 4.1 Render subtask list: title, checkbox (is_done)
   - 4.2 Checkbox toggle → call PATCH to update is_done
   - 4.3 "Add Subtask" button → inline form (title) → call POST → add to list
   - 4.4 Delete button on tasks/subtasks with role-based visibility + confirmation

5. **Unit tests — Detail drawer**
   - 5.1 Test inline edit calls PATCH with correct field and value
   - 5.2 Test status dropdown disabled when restriction applies
   - 5.3 Test task done toggle calls correct API
   - 5.4 Test add task inline form creates task and refreshes list
   - 5.5 Test subtask toggle and add subtask flow

---

### US-4.4 — Board Filter Bar & Live Search

**Points:** 6 | **Priority:** High | **Day:** 4

**Description:**
As a project member, I want to filter the board and search stories by title so I can focus on relevant work.

**Acceptance Criteria:**

- [ ] Filter bar above the board with: Assignee (multi-select), Priority (multi-select chips), Epic (multi-select + "No Epic"), Status (multi-select chips for the 6 board columns)
- [ ] Filters combinable (AND logic)
- [ ] "Clear filters" button resets all
- [ ] Search input: debounced (300ms), filters by title across all columns
- [ ] Active filters show visual indicator (badge/highlight)
- [ ] Filter state stored in URL query params (shareable)
- [ ] Toggle button: "Board" | "Table" (Board is default, Table wired in Epic 5)

**Tasks:**

1. **Frontend — Filter bar component**
   - 1.1 Build reusable FilterBar component with slot for filter controls
   - 1.2 Assignee filter: multi-select dropdown populated from project members + "Unassigned"
   - 1.3 Priority filter: multi-select chips (Low/Medium/High/Critical)
   - 1.4 Epic filter: multi-select dropdown from project epics + "No Epic"
   - 1.5 Status filter: multi-select chips (Todo/In Progress/In Review/Testing/Ready for Prod/Done)

2. **Frontend — Filter logic & URL sync**
   - 2.1 Apply filters client-side on fetched stories (AND logic)
   - 2.2 Sync filter state to URL query params (e.g. `?assignee=1,2&priority=high,critical`)
   - 2.3 On page load: read filters from URL and pre-populate controls
   - 2.4 "Clear filters" button resets all controls and URL params

3. **Frontend — Search input**
   - 3.1 Add search input to filter bar
   - 3.2 Debounced (300ms) — filter stories by title match (case-insensitive) across all columns
   - 3.3 Visual: active search shows clear (X) button in input

4. **Frontend — View toggle**
   - 4.1 Add "Board" | "Table" toggle button in the header
   - 4.2 Board is default; clicking Table navigates to `/projects/:id/issues` (or shows table component)
   - 4.3 Preserve filter + search state across toggle

5. **Unit tests — Filters & search**
   - 5.1 Test filter by single assignee shows correct stories
   - 5.2 Test combined filters (priority + epic) apply AND logic
   - 5.3 Test search filters by title across all columns
   - 5.4 Test clear filters resets all
   - 5.5 Test filter state syncs to/from URL params

---

## Epic 5 — Comments & Table View

> **Goal:** Comment system with image upload, grouped table view with sortable columns, and shared filter state across views.
>
> **Total Points:** 13

---

### US-5.1 — Comments with Image Upload

**Points:** 6 | **Priority:** High | **Day:** 5

**Description:**
As a project member, I want to add, edit, and delete comments (with optional single image attachment) on user stories.

**Acceptance Criteria:**

- [ ] `POST /api/projects/:id/stories/:storyId/comments` — multipart: body (required) + image file (optional, ≤ 5MB, PNG/JPG/GIF/WebP)
- [ ] `GET /api/projects/:id/stories/:storyId/comments` — flat list, oldest first, includes image URLs
- [ ] `PATCH .../comments/:commentId` — author only, update text + optional image replacement
- [ ] `DELETE .../comments/:commentId` — author can delete own, Owner can delete any; deletes stored image too
- [ ] `POST /api/upload/image` — standalone upload endpoint, validates format + size, returns URL
- [ ] Frontend: comment list in story detail, add comment form (textarea + image picker), edit/delete buttons per role
- [ ] Image displayed inline below comment text
- [ ] Edited comments show "(edited)" indicator

**Tasks:**

1. **Backend — Image upload**
   - 1.1 Create `POST /api/upload/image` — accept multipart file
   - 1.2 Validate: file is PNG/JPG/GIF/WebP, size ≤ 5MB
   - 1.3 Store file on disk (or cloud storage) in `/uploads/` directory with unique filename
   - 1.4 Return `{ url: "/uploads/<filename>" }`
   - 1.5 Serve uploaded files via static file middleware

2. **Backend — Comment CRUD**
   - 2.1 Create `POST .../comments` — accept body (required), image_url (optional, from upload)
   - 2.2 Create `GET .../comments` — list non-deleted comments, oldest first, with author name + image URL
   - 2.3 Create `PATCH .../comments/:commentId` — author only (403 otherwise), update body + image_url
   - 2.4 Create `DELETE .../comments/:commentId` — author or Owner; delete stored image file on deletion

3. **Frontend — Comments section**
   - 3.1 Render comment list in story detail drawer: author name, body text, image (if exists, displayed inline), timestamp, "(edited)" if updated_at > created_at
   - 3.2 "Add comment" form at bottom: textarea + image upload button (file picker, preview before submit)
   - 3.3 Submit → upload image first (if selected) → create comment with body + image URL
   - 3.4 "Edit" button (own comments only): inline edit mode with save/cancel
   - 3.5 "Delete" button: own comments + Owner for any; confirmation dialog
   - 3.6 Empty state: "No comments yet"

4. **Unit tests — Comments & upload**
   - 4.1 Test image upload with valid PNG returns URL
   - 4.2 Test image upload rejects file > 5MB (413/422)
   - 4.3 Test image upload rejects invalid format (422)
   - 4.4 Test create comment with body + image_url succeeds
   - 4.5 Test edit comment: author can edit, non-author gets 403
   - 4.6 Test delete comment: author deletes own, Owner deletes any, non-author non-Owner gets 403
   - 4.7 Test list comments returns oldest first with image URLs

5. **Notifications — New comment event**
   - 5.1 Backend: after successfully creating a comment, call `publishEvent('comment.created', { storyId, storyKey, storyTitle, commentAuthorId, commentAuthorName, commentBodyExcerpt (first 200 chars), assigneeId (nullable), assigneeEmail (nullable), reporterId, reporterEmail, projectId, projectName })`
   - 5.2 Notification Service: implement `comment.created` handler — resolve recipients as assignee (if set) + reporter, then exclude the comment author from the list
   - 5.3 Notification Service: send "New comment on {storyKey}: {storyTitle}" email to each resolved recipient; include author name and body excerpt in the email body
   - 5.4 Unit tests: verify event published on comment create with correct payload; verify author excluded from recipients; verify email sent to both assignee and reporter when both differ from author; verify no email sent when the only potential recipients are the comment author

---

### US-5.2 — Table / List View (Grouped Tree)

**Points:** 5 | **Priority:** High | **Day:** 5

**Description:**
As a project member, I want a table view showing stories as primary rows, expandable to reveal tasks and subtasks in a tree layout.

**Acceptance Criteria:**

- [ ] Table at `/projects/:id/issues` (or toggled from board)
- [ ] Columns: title, status/is_done, priority, story points, assignee, epic, due date, created at
- [ ] Story rows as primary; click expand → child tasks indented; expand task → subtasks indented further
- [ ] Sortable columns (click header: asc → desc → default) — applies to story-level rows
- [ ] Sort indicator (arrow icon) on active column
- [ ] Overdue stories/tasks highlighted (due date past + not Done)
- [ ] Click story row → open detail side drawer
- [ ] Same filter bar + search as Kanban board (shared state via URL params)
- [ ] Empty state: "No issues found" with Create button

**Tasks:**

1. **Frontend — Table layout**
   - 1.1 Create table component with columns: title, status/is_done, priority (badge), story points, assignee, epic, due date, created at
   - 1.2 Render story-level rows as primary rows
   - 1.3 Expand arrow on story rows → reveal child task rows (indented)
   - 1.4 Expand arrow on task rows → reveal subtask rows (further indented)
   - 1.5 Status column: shows status badge for stories, checkbox for tasks/subtasks

2. **Frontend — Sorting**
   - 2.1 Click column header → sort ascending by that column
   - 2.2 Click again → descending
   - 2.3 Click third time → reset to default (priority desc)
   - 2.4 Show arrow up/down icon on sorted column
   - 2.5 Sort applies to story-level rows only (child rows follow parent)

3. **Frontend — Shared filters & visual polish**
   - 3.1 Reuse same FilterBar component from board
   - 3.2 Filter state read from URL query params (shared with board)
   - 3.3 Highlight overdue rows (due date < today AND status != Done/is_done != true)
   - 3.4 Click story row → open detail side drawer
   - 3.5 Empty state with "Create" button

4. **Unit tests — Table view**
   - 4.1 Test stories render as primary rows with correct columns
   - 4.2 Test expand story reveals child tasks
   - 4.3 Test expand task reveals subtasks
   - 4.4 Test sorting: click column sorts ascending, again descending, again resets
   - 4.5 Test overdue rows are highlighted
   - 4.6 Test filters applied correctly in table view

---

### US-5.3 — Shared Filter State & View Toggle

**Points:** 2 | **Priority:** Medium | **Day:** 5

**Description:**
As a project member, I want filter state preserved when toggling between Kanban board and table view so I don't lose my context.

**Acceptance Criteria:**

- [ ] Same filter bar component used on both Board and Table pages
- [ ] Filter + search state stored in URL query params
- [ ] Toggling Board ↔ Table preserves all active filters and search query
- [ ] No duplicate API calls on toggle (shared data source)
- [ ] "Clear filters" works identically on both views

**Tasks:**

1. **Frontend — Filter state management**
   - 1.1 Extract filter state into a shared hook/store that reads from URL params
   - 1.2 Filter bar component consumes shared state
   - 1.3 Board and Table both use the same data-fetching hook (pass filters as params)

2. **Frontend — View toggle**
   - 2.1 Toggle button switches between `/board` and `/issues` routes (or a view param)
   - 2.2 On toggle: carry all URL query params to the new route
   - 2.3 Ensure no full page reload — smooth transition

3. **Unit tests — Filter sharing**
   - 3.1 Test filter state persists when switching from Board to Table
   - 3.2 Test URL params round-trip correctly
   - 3.3 Test clear filters works on both views

---

## Backlog Summary

| Epic | Name                              | Stories | Total Points |
| ---- | --------------------------------- | ------- | ------------ |
| 1    | Setup & Authentication            | 4       | 23           |
| 2    | Projects, Members & Epics         | 4       | 22           |
| 3    | Work Items & Backlog              | 4       | 25           |
| 4    | Kanban Board & Issue Detail       | 4       | 24           |
| 5    | Comments & Table View             | 3       | 13           |
| **Total** |                              | **19**  | **107**      |

---

## Priority Legend

| Priority | Meaning                                    |
| -------- | ------------------------------------------ |
| Critical | Must be done — blocks other work           |
| High     | Must be done — core feature                |
| Medium   | Should be done — important but not blocking |

---

## Dependencies Graph

```
Epic 1 (Setup & Auth)
  ├── US-1.1 (Scaffold + Schema) ◄── BLOCKER: must complete first
  │     ├── US-1.2 (Registration) ──┐
  │     ├── US-1.3 (Login) ─────────┤  ← these 3 can run in parallel after US-1.1
  │     └── US-1.4 (Refresh + Route Protection)
  │                       │
  └───────────────────────┘
                          │
Epic 2 (Projects + Epics) ◄──── needs auth
  ├── US-2.1 (Create & List Projects)
  │     └── US-2.2 (Members)
  │           ├── US-2.3 (Transfer + Delete)
  │           └── US-2.4 (Epics CRUD)
  │                 │
Epic 3 (Work Items + Backlog) ◄──── needs projects + epics
  ├── US-3.1 (User Story CRUD)
  │     ├── US-3.2 (Task + Subtask CRUD)
  │     ├── US-3.3 (Backlog Page)
  │     └── US-3.4 (Create Dialog)
  │           │
Epic 4 (Board + Detail) ◄──── needs stories + tasks
  ├── US-4.1 (Board Layout)
  │     └── US-4.2 (Drag & Drop)
  ├── US-4.3 (Story Detail Drawer)
  └── US-4.4 (Filters + Search)
              │
Epic 5 (Comments + Table) ◄──── needs board + detail
  ├── US-5.1 (Comments + Image Upload)
  ├── US-5.2 (Table View)
  └── US-5.3 (Shared Filters)
```
