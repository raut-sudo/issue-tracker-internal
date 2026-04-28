# Issue Tracker — Requirements

## What We're Building

A minimal, multi-project issue tracker with a Kanban-first UI. Teams create projects, manage work through a hierarchical issue structure (Epics → User Stories → Tasks → Subtasks), and track progress across statuses. Think Jira, stripped to essentials.

---

## Entities

- **User** — registers, logs in, belongs to projects
- **Project** — container for all work items, has an owner and members
- **Epic** — a high-level grouping of user stories; not displayed on the Kanban board
- **User Story** — the primary unit of work; displayed on the Kanban board with 6-status workflow (+ Backlog status for uncommitted work)
- **Task** — a unit of work under a user story; done / not done
- **Subtask** — a unit of work under a task; done / not done
- **Comment** — attached to a user story only; supports a single image attachment

---

## Modules & Requirements

### Auth

- Register with name, email, password
- Password policy: minimum 8 characters, at least 1 number and 1 uppercase letter
- Login / Logout (email + password)
- JWT access token + refresh token
- All routes protected — unauthenticated users cannot access anything

### Projects

- Create a project (name required, description optional)
- Project key: auto-generated from project name (first 3–4 uppercase letters, e.g. "SHOP"), must be unique
- Creator becomes the Owner automatically
- View all projects you own or are a member of
- Delete a project (Owner only, **soft-delete** — cascades to all epics, user stories, tasks, subtasks, and comments, all marked deleted)
- Add members by email (Owner only)
- Remove members (Owner only). Members cannot self-remove
- Ownership transfer: Owner can transfer ownership to any current member. Old owner becomes a Member after transfer

### Roles (per project)

Two roles only — **Owner** and **Member**

| Action                          | Owner | Member |
| ------------------------------- | ----- | ------ |
| Create / delete project         | ✅    | ❌     |
| Add / remove members            | ✅    | ❌     |
| Transfer ownership              | ✅    | ❌     |
| Create & edit epics             | ✅    | ✅     |
| Delete any epic                 | ✅    | ❌     |
| Delete own epic                 | ✅    | ✅     |
| Create & edit user stories      | ✅    | ✅     |
| Delete any user story           | ✅    | ❌     |
| Delete own user story           | ✅    | ✅     |
| Create & edit tasks             | ✅    | ✅     |
| Delete any task                 | ✅    | ❌     |
| Delete own task                 | ✅    | ✅     |
| Create & edit subtasks          | ✅    | ✅     |
| Delete any subtask              | ✅    | ❌     |
| Delete own subtask              | ✅    | ✅     |
| Add comment (on user story)     | ✅    | ✅     |
| Edit own comment                | ✅    | ✅     |
| Delete own comment              | ✅    | ✅     |
| Delete any comment              | ✅    | ❌     |

### Epics

Epics are high-level containers used to group related user stories. They are **not** displayed on the Kanban board.

Fields on every epic:

| Field        | Details                                              |
| ------------ | ---------------------------------------------------- |
| ID           | Auto-increment                                       |
| Name         | Required                                             |
| Description  | Optional, markdown                                   |
| Project      | FK → projects                                        |
| Reporter     | Auto-set to creator, read-only                       |
| Is Deleted   | Soft-delete flag                                     |
| Created At   | Auto-set, read-only                                  |
| Updated At   | Auto-set, read-only                                  |

- Any member can create and edit epics
- Delete rules follow the role table above
- Deletion is **soft delete** — epic is marked deleted, hidden from UI; user stories under it are NOT auto-deleted (they become unlinked)
- Epic list view shows progress: "X / Y user stories done" (stories with status = Done)

### User Stories

User stories are the primary unit of work and the **only** item type displayed on the Kanban board. They follow a 6-status workflow. Stories start in **Backlog** status and must be promoted to **Todo** to appear on the board.

Fields on every user story:

| Field        | Details                                                    |
| ------------ | ---------------------------------------------------------- |
| ID           | Auto, project-scoped — e.g. SHOP-1, SHOP-2 (sequential)   |
| Title        | Required                                                   |
| Description  | Optional, markdown                                         |
| Epic         | Optional FK → epics (nullable)                             |
| Status       | Backlog / Todo / In Progress / In Review / Testing / Ready for Production / Done (fixed enum) |
| Priority     | Low / Medium / High / Critical (fixed enum)                |
| Story Points | Optional. Fibonacci only: 1, 2, 3, 5, 8, 13, 21          |
| Assignee     | Any project member, nullable                               |
| Reporter     | Auto-set to creator, read-only                             |
| Due Date     | Optional, date only (no time)                              |
| Is Deleted   | Soft-delete flag                                           |
| Created At   | Auto-set, read-only                                        |
| Updated At   | Auto-set, read-only                                        |

- Any member can create and edit user stories
- Delete rules follow the role table above
- Deletion is **soft delete** — story is marked deleted, hidden from UI; cascades to tasks and subtasks
- Status defaults to **Backlog** when created from the Backlog page, or **Todo** when created from the Kanban board
- **Status change rule:** If a user story has an assignee, only the **assignee** or the **Owner** can change its status. If the story is unassigned, any member can change its status
- Stories in Backlog status do **not** appear on the Kanban board — only Todo and above appear
- Comments are attached to user stories only

### Tasks

Tasks are units of work that belong to a user story. They have a simple **done / not done** status.

Fields on every task:

| Field        | Details                                                    |
| ------------ | ---------------------------------------------------------- |
| ID           | Auto-increment                                             |
| User Story   | FK → user_stories (required)                               |
| Project      | FK → projects                                              |
| Title        | Required                                                   |
| Description  | Optional, markdown                                         |
| Priority     | Low / Medium / High / Critical (fixed enum)                |
| Assignee     | Any project member, nullable                               |
| Reporter     | Auto-set to creator, read-only                             |
| Due Date     | Optional, date only (no time)                              |
| Is Done      | Boolean, default false                                     |
| Is Deleted   | Soft-delete flag                                           |
| Created At   | Auto-set, read-only                                        |
| Updated At   | Auto-set, read-only                                        |

- Any member can create and edit tasks
- Delete rules follow the role table above
- Deletion is **soft delete** — task is marked deleted, hidden from UI; cascades to subtasks
- Tasks do **not** have story points
- Tasks do **not** appear on the Kanban board
- Tasks are visible within the user story detail view

### Subtasks

Subtasks are the smallest unit of work, belonging to a task. They have a simple **done / not done** status.

Fields on every subtask:

| Field        | Details                                                    |
| ------------ | ---------------------------------------------------------- |
| ID           | Auto-increment                                             |
| Task         | FK → tasks (required)                                      |
| Project      | FK → projects                                              |
| Title        | Required                                                   |
| Description  | Optional, markdown                                         |
| Priority     | Low / Medium / High / Critical (fixed enum)                |
| Assignee     | Any project member, nullable                               |
| Reporter     | Auto-set to creator, read-only                             |
| Due Date     | Optional, date only (no time)                              |
| Is Done      | Boolean, default false                                     |
| Is Deleted   | Soft-delete flag                                           |
| Created At   | Auto-set, read-only                                        |
| Updated At   | Auto-set, read-only                                        |

- Any member can create and edit subtasks
- Delete rules follow the role table above
- Deletion is **soft delete** — subtask is marked deleted, hidden from UI
- Subtasks do **not** have story points
- Subtasks do **not** appear on the Kanban board
- Subtasks are visible within the task detail (expanded from within a user story's detail view)

### Backlog Page

The Backlog page is the primary place to capture and prioritize work before committing it to the Kanban board.

**Layout:**
- Two-section page: **Epics panel** (left or top) and **User Stories list** (main area)
- Epics panel shows all epics with progress indicators ("X / Y stories done")
- User Stories list shows all stories with their status for the selected epic (or all epics)

**Story list behavior:**
- Each story row shows: title, status, priority (color badge), story points, assignee, epic name, due date
- **"Move to Todo" button** on each story row — promotes the story from Backlog → Todo, making it appear on the Kanban board, does not show for stories already in Todo or above
- Sorted by priority (Critical → High → Medium → Low)
- Click a story to open its detail view (side drawer)

**Creating from Backlog:**
- "Create" button on the backlog page opens the same create dialog (toggle tab: Epic | User Story)
- Stories created here default to **Backlog** status

**Filters:**
- Epic (multi-select from project epics)
- Priority (multi-select: Low / Medium / High / Critical)
- Assignee (single or multi-select from project members)

**Search:** Live search by title (debounced)

### Create Dialog

- "Create" button available in **both** the Backlog page and the Kanban board
- Opens a modal with a **toggle tab** at the top: **Epic** | **User Story**
- **Epic tab:** name + description form
- **User Story tab:** title, description, priority, story points, assignee, due date, epic dropdown
  - **When opened from the Backlog page:** status auto-defaults to **Backlog**
  - **When opened from the Kanban board:** status auto-defaults to **Todo**
- Tasks are created from within the user story detail view (not from the main create dialog)
- Subtasks are created from within the task detail view (not from the main create dialog)

### Kanban Board

- 6 fixed columns: **Todo → In Progress → In Review → Testing → Ready for Production → Done**
- Each column shows **user story cards only** for that status (stories in Backlog status are NOT shown — they live on the Backlog page)
- Drag a card across columns to change its status. **Restriction:** if the story has an assignee, only the assignee or the Owner can drag it; other members cannot
- Click a card to open User Story Detail (side drawer)

**User story card shows:** title, priority, assignee, due date, story points, **task progress indicator** (e.g. "3/5 tasks done")

**User story card does NOT show:** story ID, comment count

**Sorting within columns:** Priority (highest first) — Critical → High → Medium → Low

**Filter bar above the board:**
- Assignee (single or multi-select from project members)
- Priority (multi-select: Low / Medium / High / Critical)
- Epic (multi-select from project epics + "No Epic" option)
- Status (multi-select — filters across the 6 board columns)

**Search:** Live search by title across all columns (debounced, no button required)

**Table / List view:**
- Toggle between Kanban board and grouped Table view
- Table view shows user stories as primary rows; each row is expandable to reveal child tasks; each task row is expandable to reveal child subtasks (tree/grouped view)
- Table columns: title, status/is_done, priority, story points (stories only), assignee, epic, due date, created at
- Sortable columns (click column header to sort) — sorting applies to story-level rows
- Same filter bar and search as Kanban view

### User Story Detail

- Opened as a side drawer when clicking a user story card on the board, or as a full page via direct URL
- Editable fields (inline): title, description, status, priority, story points, assignee, due date, epic
- Read-only: reporter, story ID (e.g. SHOP-1), created/updated timestamps
- **Tasks section** below the fields:
  - List of tasks belonging to this story
  - Each task shows: title, assignee, priority, due date, done/not-done toggle (checkbox)
  - "Add Task" button to create a new task inline
  - Click a task to expand it and reveal:
    - Task detail fields (title, description, assignee, priority, due date — editable inline)
    - **Subtasks list** with done/not-done toggles
    - "Add Subtask" button to create a new subtask inline
- **Comments section** at the bottom — flat list, oldest first; each comment may include a single image (comments on user stories only)

### Comments

- Flat list, oldest first
- Attached to **user stories only** (not on tasks or subtasks)
- **Text:** plain text body (required)
- **Image attachment:** optional, **single image per comment**
  - Allowed formats: PNG, JPG, GIF, WebP
  - Max file size: 5 MB
  - Image displayed inline below the comment text
  - Stored on server (or object storage); comment record stores the image URL/path
- Add a comment (with optional image) — any member
- Edit own comment — any member (can update text and/or replace image)
- Delete own comment — any member
- Delete any comment — Owner only

---

### Notifications

Notifications are delivered **by email only** — there are no in-app notification banners or badges in MVP.

**Architecture:** Notifications use an **event-driven architecture**. When a triggering action occurs in the core service, it publishes a domain event to an internal message queue/event bus. A dedicated **Notification Service** consumes those events and is solely responsible for composing and sending emails. The core API service never sends emails directly.

**Notification events and recipients:**

| Event | Trigger | Email recipient |
| ----- | ------- | --------------- |
| `member.added` | User is added to a project | The added user |
| `member.removed` | User is removed from a project | The removed user |
| `ownership.transferred` | Project ownership is transferred | The new owner AND the previous owner |
| `story.assigned` | A user story is assigned to a member | The newly assigned user |
| `story.unassigned` | A user story's assignee is cleared | The previously assigned user |
| `comment.created` | A new comment is posted on a story | The story's assignee (if set) AND the story's reporter, excluding the comment author |

**Email content (per event):**

| Event | Subject | Body must include |
| ----- | ------- | ----------------- |
| `member.added` | You've been added to *{project name}* | Project name, project key, actor (who added them) |
| `member.removed` | You've been removed from *{project name}* | Project name, actor (who removed them) |
| `ownership.transferred` | Ownership of *{project name}* has changed | Project name, new owner name (to old owner); confirmation of new role (to new owner) |
| `story.assigned` | You've been assigned to *{story ID}: {story title}* | Story ID, story title, project name, link to story |
| `story.unassigned` | You've been unassigned from *{story ID}: {story title}* | Story ID, story title, project name |
| `comment.created` | New comment on *{story ID}: {story title}* | Story ID, story title, comment author name, comment text (plain text excerpt), link to story |

**Rules:**
- A user never receives an email for an action they performed themselves (e.g., an owner who transfers ownership does not email themselves)
- Emails are sent to the user's registered email address
- Email delivery is **fire-and-forget** — a failed email does not roll back the original action
- No retry logic required in MVP — if the email send fails, it is silently dropped
- No email preference / unsubscribe settings in MVP

**Event flow:**

```
Core API Service                 Event Bus            Notification Service
       │                             │                         │
       │── publishes domain event ──►│                         │
       │   e.g. member.added         │── delivers event ──────►│
       │                             │                         │── compose email
       │                             │                         │── send via SMTP / email provider
       │                             │                         │── log result (success / fail)
```

**Out of scope for notifications:**
- In-app notification inbox or badge count
- Push notifications
- Email preference centre / unsubscribe
- Notification digests (batched/daily emails)
- Retry / dead-letter queue for failed sends

---

## Pages / Screens

| Route                                | Page                                            |
| ------------------------------------ | ----------------------------------------------- |
| `/login`                             | Login                                           |
| `/register`                          | Register                                        |
| `/projects`                          | My Projects list                                |
| `/projects/new`                      | Create project                                  |
| `/projects/:id/backlog`              | Backlog page (epics + uncommitted stories)       |
| `/projects/:id/board`                | Kanban board ← primary view                     |
| `/projects/:id/issues`              | Table / list view (grouped: stories → tasks → subtasks) |
| `/projects/:id/stories/:storyId`    | User story detail (or side drawer from board)   |
| `/projects/:id/epics`               | Epic list view with progress indicators         |
| `/projects/:id/settings`            | Members + project settings + ownership transfer |

---

## API Endpoints Overview

### Epics
- `POST   /api/projects/:id/epics` — create epic
- `GET    /api/projects/:id/epics` — list epics (with story count & progress)
- `GET    /api/projects/:id/epics/:epicId` — get epic detail
- `PATCH  /api/projects/:id/epics/:epicId` — update epic
- `DELETE /api/projects/:id/epics/:epicId` — soft-delete epic

### User Stories
- `POST   /api/projects/:id/stories` — create user story
- `GET    /api/projects/:id/stories` — list user stories (with filters, search, sort)
- `GET    /api/projects/:id/stories/:storyId` — get story detail (includes tasks summary)
- `PATCH  /api/projects/:id/stories/:storyId` — update story
- `DELETE /api/projects/:id/stories/:storyId` — soft-delete story (cascades to tasks/subtasks)

### Tasks
- `POST   /api/projects/:id/stories/:storyId/tasks` — create task
- `GET    /api/projects/:id/stories/:storyId/tasks` — list tasks for a story
- `PATCH  /api/projects/:id/stories/:storyId/tasks/:taskId` — update task (including is_done toggle)
- `DELETE /api/projects/:id/stories/:storyId/tasks/:taskId` — soft-delete task (cascades to subtasks)

### Subtasks
- `POST   /api/projects/:id/tasks/:taskId/subtasks` — create subtask
- `GET    /api/projects/:id/tasks/:taskId/subtasks` — list subtasks for a task
- `PATCH  /api/projects/:id/tasks/:taskId/subtasks/:subtaskId` — update subtask (including is_done toggle)
- `DELETE /api/projects/:id/tasks/:taskId/subtasks/:subtaskId` — soft-delete subtask

### Comments (on user stories only)
- `POST   /api/projects/:id/stories/:storyId/comments` — add comment (multipart: text body + optional image file)
- `GET    /api/projects/:id/stories/:storyId/comments` — list comments (includes image URLs)
- `PATCH  /api/projects/:id/stories/:storyId/comments/:commentId` — edit own comment (multipart: text + optional image replacement)
- `DELETE /api/projects/:id/stories/:storyId/comments/:commentId` — delete comment (also deletes stored image)

### Image Upload
- `POST   /api/upload/image` — upload a single image file; returns the stored image URL. Validates format (PNG/JPG/GIF/WebP) and size (≤ 5 MB). Used by the comment create/edit flow.

---

## Out of Scope (MVP)

- No OAuth / social login
- No file attachments (except single image per comment)
- No sprints or sprint planning
- No tags / labels
- No issue linking (blocks / blocked by)
- No real-time updates (no WebSockets)
- No activity / audit log
- No time tracking
- No mobile optimization
- No custom statuses
- No bulk operations

---

## Decisions Log

| #  | Decision                                                        | Rationale                                                        |
| -- | --------------------------------------------------------------- | ---------------------------------------------------------------- |
| 1  | Story points on user stories only (Fibonacci)                   | Stories are the estimation unit; tasks/subtasks are implementation detail |
| 2  | User story card hides ID + comment count                        | Cleaner card UI; ID visible in detail view                        |
| 3  | Filter by epic instead of type                                  | Type is now implicit (story/task/subtask by table); epic filter groups related work |
| 4  | Soft delete for stories, tasks, subtasks, epics, projects       | Safer — data can be recovered if needed                           |
| 5  | Ownership transfer allowed                                       | Owner can transfer + old owner becomes member                     |
| 6  | Members cannot self-remove                                       | Only owner manages membership                                     |
| 7  | Comments on user stories only                                    | Keeps discussion centralized at story level; tasks/subtasks are lightweight |
| 8  | Kanban shows only user stories                                   | Stories are the primary tracking unit; tasks/subtasks are drill-down detail |
| 9  | Kanban sorted by priority (highest first)                        | Most urgent items surface to the top                              |
| 10 | Tasks and subtasks use done/not-done (boolean)                   | Simpler than full status workflow; they're small work units       |
| 11 | 3 separate tables (user_stories, tasks, subtasks)                | Different status models (4-status vs boolean) justify separate tables |
| 12 | Create dialog available from both Backlog and Board              | Backlog creates as Backlog status; Board creates as Todo — reduces friction |
| 13 | Table view is grouped/tree (stories → tasks → subtasks)          | Shows full hierarchy; expandable rows for drill-down              |
| 14 | Password: min 8 chars, 1 number + 1 uppercase                   | Basic security without being onerous                              |
| 15 | Project key auto-generated, must be unique                       | Derived from project name (3–4 uppercase letters)                 |
| 16 | Status change restricted to assignee or Owner (when assigned)    | Prevents others from moving stories assigned to someone else      |
| 17 | Deleting an epic does not delete its stories                     | Stories become unlinked; avoids accidental data loss              |
| 18 | 6 Kanban columns: Todo → In Progress → In Review → Testing → Ready for Prod → Done | Full development workflow coverage including QA and release readiness |
| 19 | Backlog page as entry point for uncommitted work                 | Separates idea capture from committed board work; stories promoted to Todo when ready |
| 20 | Backlog sorted by priority, filterable by epic/priority/assignee | Simple ordering without manual drag-to-reorder; keeps it lightweight |
| 21 | Image upload in comments (single image, max 5MB, PNG/JPG/GIF/WebP) | Enables visual context in discussions without full file attachment system |
| 22 | Email-only notifications (no in-app) | Simplest delivery mechanism for MVP; avoids building a notification inbox, read/unread state, and real-time push infrastructure |
| 23 | Event-driven architecture for notifications | Decouples the core API from email sending; a failed email does not fail the originating request; Notification Service can evolve independently |
| 24 | Notification recipient excludes the action's actor | Avoids self-notification noise (e.g., owner who transfers doesn't receive their own transfer email) |
| 25 | comment.created notifies assignee + reporter, not all members | Targeted notification; avoids spamming all project members for every comment |