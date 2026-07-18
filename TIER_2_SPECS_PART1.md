# TIER 2: Detailed Project Specs (Projects 16–20)
## Large / Startup-Scale Systems — Part 1

> [!IMPORTANT]
> **Tier 2 builds on everything from Tier 1.** Every pattern from Tier 1 (auth, validation, error handling, service layer, etc.) carries forward. These specs only document **new** conventions and infrastructure. Refer to `TIER_1_SPECS.md` for the global conventions (folder structure, code style, DB conventions, response envelope, etc.).

---

## Tier 2 Stack Additions

| New Tool | Introduced In | Purpose |
|---|---|---|
| **Docker + Docker Compose** | Project 16 | Containerize Postgres, Redis, Node. Consistent dev environment |
| **Redis** | Project 16 | Session store, caching, pub/sub |
| **BullMQ** | Project 17 | Background job queues (email, scheduled tasks) |
| **MinIO (S3-compatible)** | Project 18 | File/video storage with pre-signed URLs |
| **Socket.io** | Project 19 | Real-time WebSocket communication |
| **Stripe API** | Project 20 | Payment processing, webhooks, Connect |

## Updated Folder Structure (Tier 2)

Every Tier 2 project extends the Tier 1 structure with:

```
project-name/
├── client/                    # Same as Tier 1
├── server/
│   ├── src/
│   │   ├── config/
│   │   │   ├── database.ts        # Knex connection
│   │   │   ├── redis.ts           # Redis client (ioredis) [NEW]
│   │   │   ├── storage.ts         # MinIO/S3 client [when applicable]
│   │   │   ├── socket.ts          # Socket.io setup [when applicable]
│   │   │   └── env.ts             # Env validation with Zod
│   │   ├── controllers/
│   │   ├── services/
│   │   ├── models/
│   │   ├── middleware/
│   │   │   ├── auth.ts
│   │   │   ├── rbac.ts            # Role/permission checking [NEW]
│   │   │   ├── rateLimiter.ts     # Rate limiting with Redis [NEW]
│   │   │   ├── cache.ts           # Response caching middleware [NEW]
│   │   │   ├── validate.ts
│   │   │   └── errorHandler.ts
│   │   ├── jobs/                  # BullMQ job definitions [NEW]
│   │   │   ├── queues.ts          # Queue definitions
│   │   │   └── workers/           # Job worker functions
│   │   ├── socket/                # Socket.io handlers [when applicable]
│   │   │   ├── index.ts
│   │   │   └── handlers/
│   │   ├── routes/
│   │   ├── utils/
│   │   ├── validators/
│   │   ├── types/
│   │   └── app.ts
│   ├── db/
│   │   ├── migrations/
│   │   └── seeds/
│   ├── knexfile.ts
│   └── package.json
├── docker-compose.yml             # [NEW] Postgres + Redis + MinIO + App
├── Dockerfile                     # [NEW] Node app container
├── .env.example
├── .dockerignore
└── README.md
```

## Docker Compose Template (Used by all Tier 2 projects)

```yaml
# docker-compose.yml
version: '3.8'

services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: ${DB_USER:-devuser}
      POSTGRES_PASSWORD: ${DB_PASSWORD:-devpass}
      POSTGRES_DB: ${DB_NAME:-appdb}
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  # Add MinIO when file storage is needed (Projects 18+)
  # minio:
  #   image: minio/minio
  #   command: server /data --console-address ":9001"
  #   environment:
  #     MINIO_ROOT_USER: minioadmin
  #     MINIO_ROOT_PASSWORD: minioadmin
  #   ports:
  #     - "9000:9000"
  #     - "9001:9001"
  #   volumes:
  #     - minio_data:/data

volumes:
  postgres_data:
  redis_data:
  # minio_data:
```

## Redis Patterns Reference (Used across Tier 2)

```typescript
// config/redis.ts
import Redis from 'ioredis';

export const redis = new Redis({
  host: process.env.REDIS_HOST || 'localhost',
  port: parseInt(process.env.REDIS_PORT || '6379'),
});

// Pattern 1: Cache-aside (read-through)
async function getCached<T>(key: string, ttlSeconds: number, fetcher: () => Promise<T>): Promise<T> {
  const cached = await redis.get(key);
  if (cached) return JSON.parse(cached);
  const data = await fetcher();
  await redis.setex(key, ttlSeconds, JSON.stringify(data));
  return data;
}

// Pattern 2: Cache invalidation
async function invalidateCache(pattern: string): Promise<void> {
  const keys = await redis.keys(pattern);
  if (keys.length > 0) await redis.del(...keys);
}

// Pattern 3: Session store
// Used via express-session + connect-redis

// Pattern 4: Rate limiting (token bucket in Project 24, simple counter here)
async function checkRateLimit(key: string, maxRequests: number, windowSeconds: number): Promise<boolean> {
  const current = await redis.incr(key);
  if (current === 1) await redis.expire(key, windowSeconds);
  return current <= maxRequests;
}
```

---
---

# PROJECT 16: Team Project Management Tool

**Folder**: `16-project-management/`

## Learning Objectives
- **Docker & Docker Compose** — Containerize the full stack (Postgres + Redis + Node)
- **Redis** — Session store, response caching, real-time presence
- **RBAC (Role-Based Access Control)** — Granular permissions per workspace role
- Activity feed pattern (event sourcing lite)
- Gantt chart rendering
- Complex multi-entity relationships (workspace → projects → tasks → subtasks)
- Invitation flow (email invite → accept → join workspace)

## Features

1. **Workspaces** — Create workspaces, invite members via email, set workspace icon/color
2. **Members & Roles** — Owner, Admin, Member, Viewer roles with distinct permissions
3. **Projects** — Multiple projects per workspace, each with status (active/paused/completed/archived)
4. **Tasks** — CRUD tasks within projects. Fields: title, description (markdown), status, priority, assignee, due date, estimated hours, labels, subtasks
5. **Task statuses** — Configurable per project: default set (Backlog, Todo, In Progress, In Review, Done)
6. **Subtasks** — One level of subtasks under tasks, with own status and assignee
7. **Labels** — Workspace-level labels with name + color, assign to tasks
8. **Milestones** — Group tasks under milestones with target dates and progress tracking
9. **Activity feed** — Every action logged: "Alice moved 'Design homepage' to In Progress", "Bob commented on 'Fix login bug'"
10. **Gantt chart** — Visualize tasks on a timeline by their due dates and durations
11. **Dashboard** — Per-workspace: tasks by status, overdue tasks, member workload, milestone progress
12. **Comments** — Comment on tasks (threaded one level deep)
13. **Notifications** — In-app notifications for assignments, mentions, status changes
14. **Search** — Search tasks across projects (title, description)
15. **Caching** — Redis cache for dashboard stats, project lists, member lists (invalidate on change)

## Permission Matrix (RBAC)

| Action | Owner | Admin | Member | Viewer |
|---|---|---|---|---|
| Delete workspace | ✅ | ❌ | ❌ | ❌ |
| Manage members & roles | ✅ | ✅ | ❌ | ❌ |
| Create/delete projects | ✅ | ✅ | ❌ | ❌ |
| Edit project settings | ✅ | ✅ | ❌ | ❌ |
| Create/edit/delete tasks | ✅ | ✅ | ✅ | ❌ |
| Assign tasks | ✅ | ✅ | ✅ | ❌ |
| Comment on tasks | ✅ | ✅ | ✅ | ❌ |
| View everything | ✅ | ✅ | ✅ | ✅ |
| Create milestones | ✅ | ✅ | ❌ | ❌ |
| Edit labels | ✅ | ✅ | ❌ | ❌ |

## Database Schema

### `users`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `username` | `varchar(50)` | NOT NULL, UNIQUE |
| `email` | `varchar(255)` | NOT NULL, UNIQUE |
| `password_hash` | `varchar(255)` | NOT NULL |
| `display_name` | `varchar(100)` | NOT NULL |
| `avatar_url` | `varchar(500)` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `workspaces`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(100)` | NOT NULL |
| `slug` | `varchar(100)` | NOT NULL, UNIQUE |
| `description` | `text` | nullable |
| `icon` | `varchar(10)` | nullable (emoji) |
| `color` | `varchar(7)` | NOT NULL, DEFAULT '#6366f1' |
| `owner_id` | `integer` | NOT NULL, FK → users(id) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `workspace_members`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `workspace_id` | `integer` | NOT NULL, FK → workspaces(id) ON DELETE CASCADE |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `role` | `varchar(20)` | NOT NULL, DEFAULT 'member', CHECK IN ('owner', 'admin', 'member', 'viewer') |
| `joined_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | UNIQUE (workspace_id, user_id) |

### `workspace_invitations`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `workspace_id` | `integer` | NOT NULL, FK → workspaces(id) ON DELETE CASCADE |
| `invited_email` | `varchar(255)` | NOT NULL |
| `invited_by` | `integer` | NOT NULL, FK → users(id) |
| `role` | `varchar(20)` | NOT NULL, DEFAULT 'member' |
| `token` | `varchar(64)` | NOT NULL, UNIQUE |
| `status` | `varchar(20)` | NOT NULL, DEFAULT 'pending', CHECK IN ('pending', 'accepted', 'declined', 'expired') |
| `expires_at` | `timestamp` | NOT NULL |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `projects`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `workspace_id` | `integer` | NOT NULL, FK → workspaces(id) ON DELETE CASCADE |
| `name` | `varchar(100)` | NOT NULL |
| `slug` | `varchar(100)` | NOT NULL |
| `description` | `text` | nullable |
| `status` | `varchar(20)` | NOT NULL, DEFAULT 'active', CHECK IN ('active', 'paused', 'completed', 'archived') |
| `color` | `varchar(7)` | NOT NULL, DEFAULT '#3b82f6' |
| `prefix` | `varchar(10)` | NOT NULL (for task IDs like "PRJ-42") |
| `task_counter` | `integer` | NOT NULL, DEFAULT 0 |
| `start_date` | `date` | nullable |
| `end_date` | `date` | nullable |
| `created_by` | `integer` | NOT NULL, FK → users(id) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | UNIQUE (workspace_id, slug) |
| | | UNIQUE (workspace_id, prefix) |

### `task_statuses`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `project_id` | `integer` | NOT NULL, FK → projects(id) ON DELETE CASCADE |
| `name` | `varchar(50)` | NOT NULL |
| `color` | `varchar(7)` | NOT NULL |
| `sort_order` | `integer` | NOT NULL |
| `is_closed` | `boolean` | NOT NULL, DEFAULT false (marks "done" states) |
| | | UNIQUE (project_id, name) |

### `labels`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `workspace_id` | `integer` | NOT NULL, FK → workspaces(id) ON DELETE CASCADE |
| `name` | `varchar(50)` | NOT NULL |
| `color` | `varchar(7)` | NOT NULL |
| | | UNIQUE (workspace_id, name) |

### `milestones`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `project_id` | `integer` | NOT NULL, FK → projects(id) ON DELETE CASCADE |
| `name` | `varchar(100)` | NOT NULL |
| `description` | `text` | nullable |
| `target_date` | `date` | nullable |
| `status` | `varchar(20)` | NOT NULL, DEFAULT 'open', CHECK IN ('open', 'closed') |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `tasks`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `project_id` | `integer` | NOT NULL, FK → projects(id) ON DELETE CASCADE |
| `task_number` | `integer` | NOT NULL (auto-increment per project, for "PRJ-42") |
| `title` | `varchar(255)` | NOT NULL |
| `description` | `text` | nullable (Markdown) |
| `status_id` | `integer` | NOT NULL, FK → task_statuses(id) |
| `priority` | `varchar(20)` | NOT NULL, DEFAULT 'medium', CHECK IN ('urgent', 'high', 'medium', 'low', 'none') |
| `assignee_id` | `integer` | nullable, FK → users(id) ON DELETE SET NULL |
| `reporter_id` | `integer` | NOT NULL, FK → users(id) |
| `milestone_id` | `integer` | nullable, FK → milestones(id) ON DELETE SET NULL |
| `parent_task_id` | `integer` | nullable, FK → tasks(id) ON DELETE CASCADE (for subtasks) |
| `due_date` | `date` | nullable |
| `start_date` | `date` | nullable |
| `estimated_hours` | `decimal(6,1)` | nullable |
| `actual_hours` | `decimal(6,1)` | nullable |
| `sort_order` | `float` | NOT NULL, DEFAULT 0 |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | UNIQUE (project_id, task_number) |

### `task_labels`
| Column | Type | Constraints |
|---|---|---|
| `task_id` | `integer` | FK → tasks(id) ON DELETE CASCADE |
| `label_id` | `integer` | FK → labels(id) ON DELETE CASCADE |
| | | PRIMARY KEY (task_id, label_id) |

### `task_comments`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `task_id` | `integer` | NOT NULL, FK → tasks(id) ON DELETE CASCADE |
| `user_id` | `integer` | NOT NULL, FK → users(id) |
| `parent_id` | `integer` | nullable, FK → task_comments(id) ON DELETE CASCADE |
| `content` | `text` | NOT NULL |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `activity_log`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `workspace_id` | `integer` | NOT NULL, FK → workspaces(id) ON DELETE CASCADE |
| `project_id` | `integer` | nullable, FK → projects(id) ON DELETE SET NULL |
| `task_id` | `integer` | nullable, FK → tasks(id) ON DELETE SET NULL |
| `user_id` | `integer` | NOT NULL, FK → users(id) |
| `action` | `varchar(50)` | NOT NULL |
| `entity_type` | `varchar(30)` | NOT NULL (e.g., 'task', 'project', 'member', 'milestone') |
| `entity_id` | `integer` | NOT NULL |
| `changes` | `jsonb` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

**`changes` JSONB examples:**
```json
// Task status changed
{ "status": { "from": "Todo", "to": "In Progress" } }

// Task assigned
{ "assignee": { "from": null, "to": { "id": 5, "name": "Alice" } } }

// Task priority changed
{ "priority": { "from": "medium", "to": "high" } }

// Member role changed
{ "role": { "from": "member", "to": "admin" } }
```

### `notifications`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `workspace_id` | `integer` | NOT NULL, FK → workspaces(id) ON DELETE CASCADE |
| `type` | `varchar(30)` | NOT NULL |
| `title` | `varchar(200)` | NOT NULL |
| `body` | `text` | nullable |
| `link` | `varchar(500)` | nullable (relative URL to the relevant page) |
| `is_read` | `boolean` | NOT NULL, DEFAULT false |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

## RBAC Middleware Implementation

```typescript
// middleware/rbac.ts
import { Request, Response, NextFunction } from 'express';
import { workspaceMemberModel } from '../models/workspaceMember';

type Permission =
  | 'workspace:delete'
  | 'workspace:manage_members'
  | 'project:create'
  | 'project:edit'
  | 'project:delete'
  | 'task:create'
  | 'task:edit'
  | 'task:delete'
  | 'task:assign'
  | 'task:comment'
  | 'milestone:create'
  | 'milestone:edit'
  | 'label:manage'
  | 'view:all';

const ROLE_PERMISSIONS: Record<string, Permission[]> = {
  owner: [
    'workspace:delete', 'workspace:manage_members',
    'project:create', 'project:edit', 'project:delete',
    'task:create', 'task:edit', 'task:delete', 'task:assign', 'task:comment',
    'milestone:create', 'milestone:edit', 'label:manage', 'view:all',
  ],
  admin: [
    'workspace:manage_members',
    'project:create', 'project:edit', 'project:delete',
    'task:create', 'task:edit', 'task:delete', 'task:assign', 'task:comment',
    'milestone:create', 'milestone:edit', 'label:manage', 'view:all',
  ],
  member: [
    'task:create', 'task:edit', 'task:delete', 'task:assign', 'task:comment',
    'view:all',
  ],
  viewer: ['view:all'],
};

/**
 * Middleware that checks if the current user has the required permission
 * in the workspace identified by `req.params.workspaceId`.
 *
 * 1. Looks up the user's membership + role in the workspace (cached in Redis for 5 min)
 * 2. Checks if the role grants the required permission
 * 3. Attaches `req.membership` for downstream use
 */
export function requirePermission(permission: Permission) {
  return async (req: Request, res: Response, next: NextFunction) => {
    const { workspaceId } = req.params;
    const userId = req.user!.id;

    // Check Redis cache first
    const cacheKey = `membership:${workspaceId}:${userId}`;
    let membership = await getCachedMembership(cacheKey);

    if (!membership) {
      membership = await workspaceMemberModel.findByUserAndWorkspace(userId, Number(workspaceId));
      if (membership) {
        await cacheMembership(cacheKey, membership, 300); // 5 min TTL
      }
    }

    if (!membership) {
      return res.status(403).json({ success: false, error: { message: 'Not a member of this workspace' } });
    }

    const rolePermissions = ROLE_PERMISSIONS[membership.role] || [];
    if (!rolePermissions.includes(permission)) {
      return res.status(403).json({ success: false, error: { message: 'Insufficient permissions' } });
    }

    req.membership = membership;
    next();
  };
}
```

## Redis Caching Strategy

| Data | Cache Key Pattern | TTL | Invalidation Trigger |
|---|---|---|---|
| Workspace member list | `ws:{id}:members` | 5 min | Member added/removed/role changed |
| Project list | `ws:{id}:projects` | 5 min | Project created/updated/deleted |
| Dashboard stats | `ws:{id}:dashboard` | 2 min | Task status changed, task created/deleted |
| Task counts by status | `proj:{id}:status-counts` | 1 min | Task status changed |
| Membership lookup | `membership:{wsId}:{userId}` | 5 min | Role changed, member removed |
| User notifications count | `user:{id}:unread-notifs` | 30 sec | Notification created, marked read |

## API Endpoints

### Auth (same as Tier 1)
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/auth/register` | Register |
| `POST` | `/api/auth/login` | Login |
| `POST` | `/api/auth/logout` | Logout |
| `POST` | `/api/auth/refresh` | Refresh token |
| `GET` | `/api/auth/me` | Current user |

### Workspaces
| Method | Path | Description | Permission |
|---|---|---|---|
| `GET` | `/api/workspaces` | List user's workspaces | authenticated |
| `POST` | `/api/workspaces` | Create workspace | authenticated |
| `GET` | `/api/workspaces/:workspaceId` | Get workspace details | `view:all` |
| `PUT` | `/api/workspaces/:workspaceId` | Update workspace | `workspace:manage_members` |
| `DELETE` | `/api/workspaces/:workspaceId` | Delete workspace | `workspace:delete` |

### Members & Invitations
| Method | Path | Description | Permission |
|---|---|---|---|
| `GET` | `/api/workspaces/:workspaceId/members` | List members | `view:all` |
| `POST` | `/api/workspaces/:workspaceId/invitations` | Send invitation | `workspace:manage_members` |
| `PUT` | `/api/workspaces/:workspaceId/members/:userId/role` | Change role | `workspace:manage_members` |
| `DELETE` | `/api/workspaces/:workspaceId/members/:userId` | Remove member | `workspace:manage_members` |
| `POST` | `/api/invitations/:token/accept` | Accept invitation | authenticated |
| `POST` | `/api/invitations/:token/decline` | Decline invitation | authenticated |
| `GET` | `/api/my/invitations` | Get pending invitations | authenticated |

### Projects
| Method | Path | Description | Permission |
|---|---|---|---|
| `GET` | `/api/workspaces/:workspaceId/projects` | List projects | `view:all` |
| `POST` | `/api/workspaces/:workspaceId/projects` | Create project | `project:create` |
| `GET` | `/api/projects/:projectId` | Get project detail | `view:all` |
| `PUT` | `/api/projects/:projectId` | Update project | `project:edit` |
| `DELETE` | `/api/projects/:projectId` | Delete project | `project:delete` |
| `GET` | `/api/projects/:projectId/statuses` | Get task statuses | `view:all` |
| `PUT` | `/api/projects/:projectId/statuses` | Update task statuses | `project:edit` |

### Tasks
| Method | Path | Description | Permission |
|---|---|---|---|
| `GET` | `/api/projects/:projectId/tasks` | List tasks | `view:all` |
| `POST` | `/api/projects/:projectId/tasks` | Create task | `task:create` |
| `GET` | `/api/tasks/:taskId` | Get task detail | `view:all` |
| `PUT` | `/api/tasks/:taskId` | Update task | `task:edit` |
| `DELETE` | `/api/tasks/:taskId` | Delete task | `task:delete` |
| `PUT` | `/api/tasks/:taskId/status` | Change status | `task:edit` |
| `PUT` | `/api/tasks/:taskId/assign` | Assign/unassign | `task:assign` |
| `GET` | `/api/tasks/:taskId/subtasks` | List subtasks | `view:all` |
| `POST` | `/api/tasks/:taskId/subtasks` | Create subtask | `task:create` |
| `GET` | `/api/tasks/:taskId/comments` | List comments | `view:all` |
| `POST` | `/api/tasks/:taskId/comments` | Add comment | `task:comment` |
| `PUT` | `/api/comments/:commentId` | Edit comment (own) | `task:comment` |
| `DELETE` | `/api/comments/:commentId` | Delete comment (own or admin) | `task:comment` |
| `GET` | `/api/workspaces/:workspaceId/tasks/search` | Search tasks | `view:all` |

### Labels
| Method | Path | Description | Permission |
|---|---|---|---|
| `GET` | `/api/workspaces/:workspaceId/labels` | List labels | `view:all` |
| `POST` | `/api/workspaces/:workspaceId/labels` | Create label | `label:manage` |
| `PUT` | `/api/labels/:labelId` | Update label | `label:manage` |
| `DELETE` | `/api/labels/:labelId` | Delete label | `label:manage` |
| `POST` | `/api/tasks/:taskId/labels/:labelId` | Assign label | `task:edit` |
| `DELETE` | `/api/tasks/:taskId/labels/:labelId` | Remove label | `task:edit` |

### Milestones
| Method | Path | Description | Permission |
|---|---|---|---|
| `GET` | `/api/projects/:projectId/milestones` | List milestones | `view:all` |
| `POST` | `/api/projects/:projectId/milestones` | Create milestone | `milestone:create` |
| `PUT` | `/api/milestones/:milestoneId` | Update milestone | `milestone:edit` |
| `DELETE` | `/api/milestones/:milestoneId` | Delete milestone | `milestone:edit` |

### Activity, Notifications, Dashboard
| Method | Path | Description | Permission |
|---|---|---|---|
| `GET` | `/api/workspaces/:workspaceId/activity` | Activity feed (paginated) | `view:all` |
| `GET` | `/api/projects/:projectId/activity` | Project activity feed | `view:all` |
| `GET` | `/api/tasks/:taskId/activity` | Task activity feed | `view:all` |
| `GET` | `/api/my/notifications` | User notifications | authenticated |
| `PUT` | `/api/notifications/:id/read` | Mark read | authenticated |
| `PUT` | `/api/my/notifications/read-all` | Mark all read | authenticated |
| `GET` | `/api/workspaces/:workspaceId/dashboard` | Dashboard data | `view:all` |
| `GET` | `/api/projects/:projectId/gantt` | Gantt chart data | `view:all` |

## Activity Logging Service

```typescript
// services/activityService.ts

interface LogActivityParams {
  workspaceId: number;
  projectId?: number;
  taskId?: number;
  userId: number;
  action: string;
  entityType: 'task' | 'project' | 'member' | 'milestone' | 'comment';
  entityId: number;
  changes?: Record<string, { from: any; to: any }>;
}

/**
 * Logs an activity event AND creates notifications for relevant users.
 * 
 * Called from services (not controllers) whenever a meaningful action occurs.
 * Notification recipients are determined by the action type:
 *   - task:status_changed → assignee (if not the actor)
 *   - task:assigned → the new assignee
 *   - task:commented → assignee + reporter (if not the actor)
 *   - member:role_changed → the affected member
 */
export async function logActivity(params: LogActivityParams): Promise<void> {
  // 1. Insert into activity_log
  // 2. Determine notification recipients based on action type
  // 3. Batch insert notifications
  // 4. Invalidate Redis caches (dashboard, activity feed)
  // 5. Update user unread notification count in Redis
}
```

## Frontend Pages & Components

### Pages
- **`WorkspacesPage`** — List of user's workspaces + create new + pending invitations
- **`WorkspaceDashboardPage`** — Dashboard with stats, charts, recent activity
- **`ProjectBoardPage`** — Kanban board view of tasks grouped by status
- **`ProjectListPage`** — Table view of tasks with sort/filter
- **`ProjectGanttPage`** — Gantt chart view
- **`TaskDetailPage`** — Full task detail (modal or page)
- **`MilestonesPage`** — Milestone list with progress bars
- **`MembersPage`** — Member list, invite, role management
- **`ActivityPage`** — Full activity feed for workspace
- **`SettingsPage`** — Workspace settings, project settings, task statuses editor

### Components
```
layouts/
├── WorkspaceLayout.tsx        # Sidebar (workspaces, projects) + top nav + content area
├── WorkspaceSidebar.tsx       # Workspace switcher, project list, nav links
├── TopBar.tsx                 # Search, notifications bell, user menu
features/
├── workspaces/
│   ├── components/
│   │   ├── WorkspaceList.tsx        # Grid of workspace cards
│   │   ├── WorkspaceCard.tsx        # Icon, name, member count
│   │   ├── CreateWorkspaceModal.tsx
│   │   ├── WorkspaceSettings.tsx
│   │   └── InvitationBanner.tsx     # Pending invitation accept/decline
│   └── hooks/
│       └── useWorkspaces.ts
├── projects/
│   ├── components/
│   │   ├── ProjectList.tsx
│   │   ├── ProjectCard.tsx
│   │   ├── ProjectForm.tsx
│   │   ├── ProjectHeader.tsx        # Name, status, tabs (Board, List, Gantt, Activity)
│   │   └── StatusColumnEditor.tsx   # Manage task statuses for project
│   └── hooks/
│       └── useProjects.ts
├── tasks/
│   ├── components/
│   │   ├── TaskBoard.tsx            # Kanban: columns by status, cards draggable
│   │   ├── TaskColumn.tsx           # Status column with task cards
│   │   ├── TaskCard.tsx             # Compact: title, assignee avatar, priority, labels, due date
│   │   ├── TaskTable.tsx            # Table view: sortable columns
│   │   ├── TaskTableRow.tsx
│   │   ├── TaskDetail.tsx           # Full detail (sidebar or modal)
│   │   │   ├── TaskDetailHeader.tsx     # Task ID (PRJ-42), title (editable), status
│   │   │   ├── TaskDescription.tsx      # Markdown editor/viewer toggle
│   │   │   ├── TaskSidebar.tsx          # Assignee, priority, labels, milestone, dates, hours
│   │   │   ├── TaskSubtasks.tsx         # Subtask list with inline add
│   │   │   ├── TaskComments.tsx         # Comment thread
│   │   │   └── TaskActivity.tsx         # Activity log for this task
│   │   ├── TaskForm.tsx             # Create task modal
│   │   ├── TaskFilters.tsx          # Status, assignee, priority, label, milestone, date range
│   │   ├── AssigneePicker.tsx       # Dropdown with workspace member avatars
│   │   ├── PrioritySelect.tsx       # Color-coded priority dropdown
│   │   └── LabelPicker.tsx          # Multi-select labels
│   ├── hooks/
│   │   ├── useTasks.ts
│   │   ├── useTask.ts
│   │   └── useTaskBoard.ts          # Board-specific state + drag handlers
│   └── utils/
│       └── taskId.ts                # Format: `${project.prefix}-${task.task_number}`
├── gantt/
│   ├── components/
│   │   ├── GanttChart.tsx           # Full Gantt view container
│   │   ├── GanttRow.tsx             # Single task bar on timeline
│   │   ├── GanttTimeline.tsx        # Date header (days/weeks/months)
│   │   ├── GanttBar.tsx             # Colored bar (by priority or status)
│   │   └── GanttControls.tsx        # Zoom (day/week/month), scroll to today
│   └── hooks/
│       └── useGantt.ts              # Date calculations, zoom level
├── milestones/
│   ├── components/
│   │   ├── MilestoneList.tsx
│   │   ├── MilestoneCard.tsx        # Name, date, progress bar (X of Y tasks done)
│   │   └── MilestoneForm.tsx
│   └── hooks/
│       └── useMilestones.ts
├── members/
│   ├── components/
│   │   ├── MemberList.tsx           # Table of members with role badges
│   │   ├── MemberRow.tsx            # Avatar, name, email, role dropdown, remove button
│   │   ├── InviteModal.tsx          # Email input + role select
│   │   ├── InvitationList.tsx       # Pending invitations
│   │   └── RoleSelect.tsx           # Role dropdown with descriptions
│   └── hooks/
│       └── useMembers.ts
├── activity/
│   ├── components/
│   │   ├── ActivityFeed.tsx         # Chronological list (infinite scroll)
│   │   ├── ActivityItem.tsx         # Avatar + "Alice moved 'Task' to Done" + timestamp
│   │   └── ActivityFilters.tsx      # Filter by user, action type, project
│   └── hooks/
│       └── useActivity.ts
├── notifications/
│   ├── components/
│   │   ├── NotificationBell.tsx     # Bell icon with unread count badge
│   │   ├── NotificationDropdown.tsx # Dropdown list of notifications
│   │   └── NotificationItem.tsx     # Title, body, time, read/unread dot, link
│   └── hooks/
│       └── useNotifications.ts
├── dashboard/
│   ├── components/
│   │   ├── DashboardStats.tsx       # Total tasks, completed, overdue, in progress
│   │   ├── TasksByStatusChart.tsx   # Donut chart (Recharts)
│   │   ├── MemberWorkload.tsx       # Bar chart: tasks assigned per member
│   │   ├── OverdueTasks.tsx         # List of overdue tasks
│   │   ├── MilestoneProgress.tsx    # Milestone progress bars
│   │   └── RecentActivity.tsx       # Last 10 activity items
│   └── hooks/
│       └── useDashboard.ts
├── search/
│   ├── components/
│   │   ├── GlobalSearch.tsx         # Top bar search with dropdown results
│   │   └── SearchResultItem.tsx     # Task result: ID, title, project, status
│   └── hooks/
│       └── useSearch.ts
```

## Gantt Chart Data Structure

```typescript
// GET /api/projects/:projectId/gantt
// Returns tasks formatted for Gantt rendering

interface GanttTask {
  id: number;
  taskNumber: number;
  title: string;
  startDate: string | null;    // ISO date
  dueDate: string | null;      // ISO date
  status: { name: string; color: string; isClosed: boolean };
  priority: string;
  assignee: { id: number; displayName: string; avatarUrl: string | null } | null;
  progress: number;            // 0–100 (based on subtask completion or status)
  milestoneId: number | null;
}

// Gantt rendering rules:
// - Tasks with both startDate and dueDate: render as bar from start to due
// - Tasks with only dueDate: render as diamond marker on due date
// - Tasks with neither: show in a "No dates" section below the timeline
// - Color bars by priority (urgent=red, high=orange, medium=blue, low=gray)
// - Strikethrough completed tasks
```

## Key Implementation Notes

- **Task numbering**: On task creation, increment `projects.task_counter` and use it as `task_number`. Do this in a Knex transaction to avoid race conditions. Display as `${project.prefix}-${task_number}`.
- **Activity logging**: Every service method that modifies data should call `activityService.logActivity()` before returning. Compute the `changes` diff by comparing old and new values.
- **Redis invalidation**: After every write operation, invalidate relevant cache keys. Use a helper: `await invalidateCache(`ws:${workspaceId}:*`)` for broad invalidation, or specific keys for targeted invalidation.
- **Invitation flow**: Generate a random token, store with expiry (7 days). Send email with link `${FRONTEND_URL}/invitations/${token}`. On accept, create `workspace_member` record.
- **Subtasks**: Subtasks are just tasks with `parent_task_id` set. They appear nested under the parent task. Subtask completion contributes to parent task progress percentage.

## Seed Data
- 5 users
- 2 workspaces with varied membership (different roles)
- 3–4 projects per workspace with different statuses
- Default task statuses per project (Backlog, Todo, In Progress, In Review, Done)
- 8 labels per workspace
- 3 milestones per project
- 50–80 tasks per workspace across projects, with subtasks, labels, assignments
- 100+ activity log entries
- 20 comments across tasks
- 10 notifications per user
- 2 pending invitations

---
---

# PROJECT 17: Customer Support Ticket System

**Folder**: `17-support-tickets/`

## Learning Objectives
- **BullMQ** job queues — Background email sending, scheduled SLA checks
- Email parsing — Accepting incoming support emails (simulated)
- SLA timer logic — Track response/resolution time against policies
- Escalation workflows — Auto-escalate overdue tickets
- Agent workload distribution — Round-robin or least-busy assignment
- Canned response system
- Multi-role system (customer portal vs agent dashboard vs admin)

## Features

1. **Ticket creation** — Customer creates ticket via web form (subject, description, category, priority) or "email intake" (simulated: API endpoint that accepts email-like payloads)
2. **Ticket fields** — Subject, description, category, priority (low/medium/high/urgent), status (open/pending/in_progress/waiting_on_customer/resolved/closed), assigned agent, assigned team
3. **Agent dashboard** — Queue of tickets assigned to agent, unassigned tickets, filters, bulk actions
4. **Ticket detail** — Full conversation thread (customer messages + agent replies + internal notes)
5. **Internal notes** — Agents can add notes visible only to other agents (not to customer)
6. **Canned responses** — Pre-written response templates with variable placeholders (`{{customer_name}}`, `{{ticket_id}}`)
7. **Teams** — Group agents into teams (Billing, Technical, General), assign tickets to teams
8. **SLA policies** — Define response time and resolution time targets per priority level. Track compliance. Show countdown timers on tickets.
9. **Escalation rules** — Auto-escalate: if ticket not responded within SLA → escalate to team lead. If not resolved within SLA → escalate to manager.
10. **Auto-assignment** — When ticket is created, auto-assign to least-busy agent in the appropriate team (or round-robin)
11. **Customer portal** — Customer sees their tickets and can reply or close
12. **Email notifications** — Notify customer on reply, notify agent on new ticket, SLA breach alerts
13. **Dashboard & reporting** — Open tickets by priority, SLA compliance rate, agent performance, average resolution time, ticket volume trends
14. **Tags** — Tag tickets for categorization and filtering
15. **Satisfaction rating** — After ticket is resolved, customer can rate (1–5 stars) + feedback comment

## BullMQ Queue Architecture

```
Queues:
├── email-queue           # Send email notifications
│   ├── ticket-created    # Welcome email to customer + notification to agent
│   ├── ticket-replied    # Notify customer of agent reply
│   ├── ticket-resolved   # Resolution confirmation + satisfaction survey link
│   └── sla-breach        # Alert to team lead / manager
├── sla-check-queue       # Scheduled: check all open tickets for SLA breaches
│   └── Runs every 5 minutes via repeatable job
├── escalation-queue      # Process escalation actions
│   ├── escalate-to-lead  # Reassign to team lead
│   └── escalate-to-manager # Reassign to manager + send alert
└── assignment-queue      # Auto-assign new tickets
    └── auto-assign       # Find least-busy agent and assign
```

```typescript
// jobs/queues.ts
import { Queue } from 'bullmq';
import { redis } from '../config/redis';

export const emailQueue = new Queue('email', { connection: redis });
export const slaCheckQueue = new Queue('sla-check', { connection: redis });
export const escalationQueue = new Queue('escalation', { connection: redis });
export const assignmentQueue = new Queue('assignment', { connection: redis });

// Schedule SLA check to run every 5 minutes
slaCheckQueue.add('check-sla-breaches', {}, {
  repeat: { every: 5 * 60 * 1000 }, // 5 minutes
});
```

```typescript
// jobs/workers/slaCheckWorker.ts
import { Worker } from 'bullmq';

/**
 * SLA Check Worker
 * Runs every 5 minutes. For each open/in_progress ticket:
 * 1. Calculate time elapsed since ticket creation (for first response SLA)
 *    or since last agent reply (for resolution SLA)
 * 2. Compare against the SLA policy for the ticket's priority
 * 3. If breached and not already flagged: set sla_breached_at, add to escalation queue
 */
const slaCheckWorker = new Worker('sla-check', async (job) => {
  // Query: SELECT tickets with open status WHERE sla not yet breached
  // For each, check if current time exceeds SLA threshold
  // If breached: update ticket, queue escalation, queue notification
}, { connection: redis });
```

## Database Schema

### `users`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `email` | `varchar(255)` | NOT NULL, UNIQUE |
| `password_hash` | `varchar(255)` | NOT NULL |
| `display_name` | `varchar(100)` | NOT NULL |
| `avatar_url` | `varchar(500)` | nullable |
| `role` | `varchar(20)` | NOT NULL, DEFAULT 'customer', CHECK IN ('customer', 'agent', 'team_lead', 'manager', 'admin') |
| `is_active` | `boolean` | NOT NULL, DEFAULT true |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `teams`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(100)` | NOT NULL, UNIQUE |
| `description` | `text` | nullable |
| `lead_id` | `integer` | nullable, FK → users(id) ON DELETE SET NULL |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `team_members`
| Column | Type | Constraints |
|---|---|---|
| `team_id` | `integer` | FK → teams(id) ON DELETE CASCADE |
| `user_id` | `integer` | FK → users(id) ON DELETE CASCADE |
| | | PRIMARY KEY (team_id, user_id) |

### `sla_policies`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(100)` | NOT NULL |
| `priority` | `varchar(20)` | NOT NULL, UNIQUE, CHECK IN ('low', 'medium', 'high', 'urgent') |
| `first_response_minutes` | `integer` | NOT NULL |
| `resolution_minutes` | `integer` | NOT NULL |
| `is_active` | `boolean` | NOT NULL, DEFAULT true |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

**Default SLA policies:**
| Priority | First Response | Resolution |
|---|---|---|
| Urgent | 30 min | 4 hours |
| High | 2 hours | 8 hours |
| Medium | 8 hours | 24 hours |
| Low | 24 hours | 72 hours |

### `tickets`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `ticket_number` | `varchar(20)` | NOT NULL, UNIQUE (auto: "TKT-0001") |
| `subject` | `varchar(300)` | NOT NULL |
| `description` | `text` | NOT NULL |
| `status` | `varchar(30)` | NOT NULL, DEFAULT 'open', CHECK IN ('open', 'pending', 'in_progress', 'waiting_on_customer', 'resolved', 'closed') |
| `priority` | `varchar(20)` | NOT NULL, DEFAULT 'medium', CHECK IN ('low', 'medium', 'high', 'urgent') |
| `category` | `varchar(50)` | nullable |
| `source` | `varchar(20)` | NOT NULL, DEFAULT 'web', CHECK IN ('web', 'email', 'api') |
| `customer_id` | `integer` | NOT NULL, FK → users(id) |
| `assigned_agent_id` | `integer` | nullable, FK → users(id) ON DELETE SET NULL |
| `assigned_team_id` | `integer` | nullable, FK → teams(id) ON DELETE SET NULL |
| `sla_policy_id` | `integer` | nullable, FK → sla_policies(id) |
| `first_response_at` | `timestamp` | nullable (when agent first replies) |
| `first_response_due_at` | `timestamp` | nullable (calculated from SLA) |
| `resolution_due_at` | `timestamp` | nullable (calculated from SLA) |
| `resolved_at` | `timestamp` | nullable |
| `closed_at` | `timestamp` | nullable |
| `sla_first_response_breached` | `boolean` | NOT NULL, DEFAULT false |
| `sla_resolution_breached` | `boolean` | NOT NULL, DEFAULT false |
| `escalation_level` | `integer` | NOT NULL, DEFAULT 0 (0=none, 1=team_lead, 2=manager) |
| `satisfaction_rating` | `integer` | nullable, CHECK BETWEEN 1 AND 5 |
| `satisfaction_comment` | `text` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `ticket_messages`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `ticket_id` | `integer` | NOT NULL, FK → tickets(id) ON DELETE CASCADE |
| `user_id` | `integer` | NOT NULL, FK → users(id) |
| `content` | `text` | NOT NULL |
| `message_type` | `varchar(20)` | NOT NULL, DEFAULT 'reply', CHECK IN ('reply', 'internal_note', 'system') |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `canned_responses`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `title` | `varchar(200)` | NOT NULL |
| `content` | `text` | NOT NULL (supports `{{customer_name}}`, `{{ticket_id}}`, `{{agent_name}}`) |
| `category` | `varchar(50)` | nullable |
| `created_by` | `integer` | NOT NULL, FK → users(id) |
| `is_shared` | `boolean` | NOT NULL, DEFAULT true (shared = all agents can use) |
| `use_count` | `integer` | NOT NULL, DEFAULT 0 |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `tags`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(50)` | NOT NULL, UNIQUE |
| `color` | `varchar(7)` | NOT NULL, DEFAULT '#6366f1' |

### `ticket_tags`
| Column | Type | Constraints |
|---|---|---|
| `ticket_id` | `integer` | FK → tickets(id) ON DELETE CASCADE |
| `tag_id` | `integer` | FK → tags(id) ON DELETE CASCADE |
| | | PRIMARY KEY (ticket_id, tag_id) |

### `escalation_rules`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(100)` | NOT NULL |
| `trigger_type` | `varchar(30)` | NOT NULL, CHECK IN ('first_response_breach', 'resolution_breach') |
| `escalation_level` | `integer` | NOT NULL (1=team_lead, 2=manager) |
| `action` | `varchar(30)` | NOT NULL, CHECK IN ('reassign', 'notify', 'both') |
| `target_role` | `varchar(20)` | NOT NULL (role to escalate to) |
| `is_active` | `boolean` | NOT NULL, DEFAULT true |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

## API Endpoints

### Customer-facing
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/customer/tickets` | List my tickets |
| `GET` | `/api/customer/tickets/:id` | Get ticket detail + messages (excludes internal notes) |
| `POST` | `/api/customer/tickets` | Create ticket |
| `POST` | `/api/customer/tickets/:id/reply` | Reply to ticket |
| `PATCH` | `/api/customer/tickets/:id/close` | Close ticket |
| `POST` | `/api/customer/tickets/:id/rate` | Submit satisfaction rating |

### Agent-facing
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/agent/tickets` | List tickets (filter: assigned_to_me, unassigned, team, status, priority, tag) |
| `GET` | `/api/agent/tickets/:id` | Get ticket detail + all messages (including internal notes) |
| `POST` | `/api/agent/tickets/:id/reply` | Reply to customer |
| `POST` | `/api/agent/tickets/:id/note` | Add internal note |
| `PUT` | `/api/agent/tickets/:id` | Update ticket fields (status, priority, category, tags) |
| `PUT` | `/api/agent/tickets/:id/assign` | Assign to agent or team |
| `PATCH` | `/api/agent/tickets/:id/resolve` | Resolve ticket |
| `POST` | `/api/agent/tickets/:id/merge` | Merge with another ticket |
| `GET` | `/api/agent/canned-responses` | List canned responses |
| `POST` | `/api/agent/canned-responses` | Create canned response |
| `PUT` | `/api/agent/canned-responses/:id` | Update canned response |
| `DELETE` | `/api/agent/canned-responses/:id` | Delete canned response |

### Admin
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/admin/teams` | List teams |
| `POST` | `/api/admin/teams` | Create team |
| `PUT` | `/api/admin/teams/:id` | Update team |
| `DELETE` | `/api/admin/teams/:id` | Delete team |
| `POST` | `/api/admin/teams/:id/members` | Add member to team |
| `DELETE` | `/api/admin/teams/:id/members/:userId` | Remove member |
| `GET` | `/api/admin/sla-policies` | List SLA policies |
| `PUT` | `/api/admin/sla-policies/:id` | Update SLA policy |
| `GET` | `/api/admin/escalation-rules` | List escalation rules |
| `POST` | `/api/admin/escalation-rules` | Create rule |
| `PUT` | `/api/admin/escalation-rules/:id` | Update rule |
| `DELETE` | `/api/admin/escalation-rules/:id` | Delete rule |
| `GET` | `/api/admin/agents` | List agents with performance stats |
| `GET` | `/api/admin/tags` | List tags |
| `POST` | `/api/admin/tags` | Create tag |
| `DELETE` | `/api/admin/tags/:id` | Delete tag |

### Email Intake (simulated)
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/intake/email` | Receive "email" payload (from, subject, body) → creates/updates ticket |

### Dashboard & Reports
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/reports/overview` | Open tickets, SLA compliance, avg response time, avg resolution time |
| `GET` | `/api/reports/by-status` | Ticket counts by status |
| `GET` | `/api/reports/by-priority` | Ticket counts by priority |
| `GET` | `/api/reports/agent-performance` | Per-agent: tickets handled, avg response time, SLA compliance, satisfaction avg |
| `GET` | `/api/reports/volume-trend` | Tickets created per day/week over time range |
| `GET` | `/api/reports/satisfaction` | Average rating, distribution, recent feedback |

## SLA Calculation Logic

```typescript
// services/slaService.ts

/**
 * Called when a ticket is created.
 * 1. Look up SLA policy matching ticket priority
 * 2. Calculate due dates:
 *    - first_response_due_at = created_at + first_response_minutes
 *    - resolution_due_at = created_at + resolution_minutes
 *    (In a real system, you'd exclude non-business hours. Keep it simple here: 24/7)
 * 3. Update ticket with SLA fields
 */
export async function applySlaPolicy(ticketId: number, priority: string): Promise<void> { }

/**
 * Called when an agent replies to a ticket for the first time.
 * Sets `first_response_at` and checks if it's within SLA.
 */
export async function recordFirstResponse(ticketId: number): Promise<void> { }

/**
 * SLA breach check (called by BullMQ worker every 5 min).
 * Query all tickets WHERE:
 *   - status NOT IN ('resolved', 'closed')
 *   - first_response_due_at < NOW() AND first_response_at IS NULL AND sla_first_response_breached = false
 *   OR
 *   - resolution_due_at < NOW() AND resolved_at IS NULL AND sla_resolution_breached = false
 * For each breached ticket: flag breach, queue escalation
 */
export async function checkSlaBreaches(): Promise<{ breached: number }> { }
```

## Auto-Assignment Algorithm

```typescript
// services/assignmentService.ts

/**
 * Auto-assign a ticket to the least-busy agent in the appropriate team.
 * 
 * Algorithm:
 * 1. Determine target team based on ticket category mapping
 * 2. Get all agents in that team who are active
 * 3. For each agent, count open tickets assigned to them
 * 4. Assign to the agent with the fewest open tickets
 * 5. On tie, use round-robin (track last assigned agent in Redis)
 *
 * Fallback: If no team matches, assign to the "General" team.
 * If no agents available, leave unassigned (will show in unassigned queue).
 */
export async function autoAssignTicket(ticketId: number, category: string): Promise<void> { }
```

## Frontend Pages & Components

### Customer Portal Pages
- **`CustomerTicketsPage`** — List of customer's tickets
- **`CustomerTicketDetailPage`** — Conversation thread + reply form
- **`CustomerCreateTicketPage`** — Create new ticket form
- **`CustomerRatingPage`** — Rate resolved ticket

### Agent Dashboard Pages
- **`AgentDashboardPage`** — Overview: my tickets, unassigned, SLA warnings
- **`AgentTicketListPage`** — Full ticket list with advanced filters
- **`AgentTicketDetailPage`** — Full ticket view with reply, notes, actions
- **`CannedResponsesPage`** — Manage canned responses

### Admin Pages
- **`AdminDashboardPage`** — Reports and metrics
- **`AdminTeamsPage`** — Team management
- **`AdminSlaPage`** — SLA policy configuration
- **`AdminEscalationPage`** — Escalation rules
- **`AdminAgentsPage`** — Agent list with performance metrics

### Components
```
layouts/
├── CustomerLayout.tsx         # Simple nav for customers
├── AgentLayout.tsx            # Agent sidebar + ticket queue
├── AdminLayout.tsx            # Admin sidebar with reports/settings nav
features/
├── tickets/
│   ├── components/
│   │   ├── TicketList.tsx           # Sortable, filterable ticket table
│   │   ├── TicketRow.tsx            # Ticket number, subject, status, priority, SLA timer, assignee
│   │   ├── TicketDetail.tsx         # Header + conversation + sidebar
│   │   ├── TicketHeader.tsx         # Subject, status badge, priority badge, SLA countdown
│   │   ├── TicketConversation.tsx   # Thread of messages
│   │   ├── TicketMessage.tsx        # Single message (styled differently: customer/agent/note/system)
│   │   ├── TicketReplyForm.tsx      # Reply textarea + canned response picker + internal note toggle
│   │   ├── TicketSidebar.tsx        # Status, priority, assignee, team, SLA info, tags, category
│   │   ├── TicketForm.tsx           # Create ticket form (customer-facing)
│   │   ├── TicketFilters.tsx        # Status, priority, team, agent, SLA status, tags, date range
│   │   ├── TicketBulkActions.tsx    # Assign, change status, change priority for multiple
│   │   ├── SlaTimer.tsx             # Countdown: "2h 15m remaining" (green → yellow → red)
│   │   ├── SlaStatusBadge.tsx       # "Within SLA" / "Breached" / "At Risk" (< 25% remaining)
│   │   ├── PriorityBadge.tsx        # Color-coded priority indicator
│   │   ├── StatusBadge.tsx
│   │   ├── EscalationBadge.tsx      # "⚠ Escalated to Team Lead"
│   │   └── MergeTicketModal.tsx     # Search + select ticket to merge into
│   ├── hooks/
│   │   ├── useTickets.ts
│   │   ├── useTicket.ts
│   │   └── useSlaCountdown.ts       # Live countdown timer hook
│   └── utils/
│       └── slaUtils.ts              # Calculate remaining time, format countdown
├── canned-responses/
│   ├── components/
│   │   ├── CannedResponsePicker.tsx  # Dropdown/modal to select + preview canned response
│   │   ├── CannedResponseList.tsx    # Manage canned responses
│   │   ├── CannedResponseForm.tsx    # Create/edit with variable placeholders
│   │   └── CannedResponsePreview.tsx # Preview with variables replaced
│   └── hooks/
│       └── useCannedResponses.ts
├── teams/
│   ├── components/
│   │   ├── TeamList.tsx
│   │   ├── TeamForm.tsx
│   │   ├── TeamMemberList.tsx
│   │   └── TeamAssignDropdown.tsx    # Assign ticket to team
│   └── hooks/
│       └── useTeams.ts
├── reports/
│   ├── components/
│   │   ├── OverviewDashboard.tsx     # KPI cards: open, avg response, SLA compliance %
│   │   ├── StatusDistribution.tsx    # Donut chart
│   │   ├── PriorityDistribution.tsx  # Bar chart
│   │   ├── AgentPerformanceTable.tsx # Table: agent, tickets handled, avg response, SLA %, satisfaction
│   │   ├── VolumeTrendChart.tsx      # Line chart: tickets per day
│   │   ├── SlaComplianceChart.tsx    # % compliance over time
│   │   └── SatisfactionChart.tsx     # Rating distribution + average
│   └── hooks/
│       └── useReports.ts
├── satisfaction/
│   ├── components/
│   │   ├── SatisfactionForm.tsx      # Star rating + optional comment
│   │   └── SatisfactionBadge.tsx     # Shows rating on ticket
│   └── hooks/
│       └── useSatisfaction.ts
```

## Key Implementation Notes

- **SLA timer UI**: `useSlaCountdown` hook calculates remaining time from `first_response_due_at` or `resolution_due_at`. Updates every second. Color coding: green (>50% remaining), yellow (25–50%), red (<25%), flashing red (breached).
- **Canned response interpolation**: Before inserting, replace `{{customer_name}}` with the actual customer name, `{{ticket_id}}` with ticket number, `{{agent_name}}` with the current agent's name.
- **Internal notes**: When `message_type = 'internal_note'`, the message is styled differently (yellow background, "Internal" badge) and is excluded from the customer-facing API responses.
- **Email intake**: `POST /api/intake/email` receives `{ from, subject, body }`. If `from` matches an existing user's email with an open ticket, add as a reply. Otherwise create new ticket with `source: 'email'`.
- **Merge tickets**: Merging moves all messages from the source ticket to the target ticket, then closes the source with a system note "Merged into TKT-XXXX".

## Seed Data
- 10 users (4 customers, 4 agents, 1 team lead, 1 admin)
- 3 teams: "General Support", "Technical Support", "Billing"
- 4 SLA policies (one per priority)
- 3 escalation rules
- 50 tickets across all statuses, priorities, and teams
- 200+ messages (replies + internal notes + system messages)
- 15 canned responses across categories
- 10 tags
- 15 tickets with satisfaction ratings
- Some tickets with SLA breaches and escalations

---
---

# PROJECT 18: Learning Management System (LMS)

**Folder**: `18-lms/`

## Learning Objectives
- **MinIO (S3-compatible storage)** — File uploads with pre-signed URLs
- Video handling — Upload, storage, streaming basics
- Pre-signed URL pattern — Secure, expiring URLs for private content
- Progress tracking — Granular progress per lesson per student
- Certificate generation — PDF creation with dynamic content
- Course marketplace — Public listing with enrollment flow
- Complex multi-role app (student, instructor, admin)
- Image processing concepts (thumbnail generation)

## Features

1. **Courses** — Title, description, cover image, category, difficulty level, price (free or paid mock), status (draft/published/archived)
2. **Course structure** — Courses contain Modules (chapters), which contain Lessons (ordered)
3. **Lesson types** — Video lesson, text/article lesson, document (PDF) lesson, quiz lesson
4. **Video upload** — Upload videos to MinIO, stream via pre-signed URLs
5. **Document upload** — Upload PDFs/slides to MinIO
6. **Student enrollment** — Enroll in courses (free or mock payment), enrollment dashboard
7. **Progress tracking** — Mark lessons as complete, module progress, course progress percentage, resume where you left off
8. **Quizzes** — Multiple choice quizzes at end of modules, auto-graded, score stored, can retake
9. **Certificates** — Auto-generate PDF certificate when course is 100% complete
10. **Course marketplace** — Browse published courses, filter by category/difficulty/price, search
11. **Instructor dashboard** — Create/manage courses, view enrollment stats, student progress
12. **Admin panel** — Approve/reject courses, manage categories, view platform stats
13. **Reviews** — Students can rate and review courses they've enrolled in
14. **Course preview** — Non-enrolled users can preview first module for free

## MinIO / S3 Integration

```typescript
// config/storage.ts
import { Client as MinioClient } from 'minio';

export const minioClient = new MinioClient({
  endPoint: process.env.MINIO_ENDPOINT || 'localhost',
  port: parseInt(process.env.MINIO_PORT || '9000'),
  useSSL: false,
  accessKey: process.env.MINIO_ACCESS_KEY || 'minioadmin',
  secretKey: process.env.MINIO_SECRET_KEY || 'minioadmin',
});

// Buckets:
// 'course-videos'   — Video files
// 'course-documents' — PDFs, slides
// 'course-images'   — Cover images, thumbnails
// 'certificates'    — Generated certificate PDFs

/**
 * Generate a pre-signed URL for uploading a file.
 * Frontend gets this URL, uploads directly to MinIO (bypasses Node server).
 */
export async function getUploadUrl(
  bucket: string,
  objectName: string,
  contentType: string,
  expirySeconds = 3600
): Promise<string> {
  return minioClient.presignedPutObject(bucket, objectName, expirySeconds);
}

/**
 * Generate a pre-signed URL for downloading/streaming a file.
 * Only accessible for the expiry duration — used for video streaming.
 */
export async function getDownloadUrl(
  bucket: string,
  objectName: string,
  expirySeconds = 3600
): Promise<string> {
  return minioClient.presignedGetObject(bucket, objectName, expirySeconds);
}

/**
 * Delete a file from MinIO.
 */
export async function deleteFile(bucket: string, objectName: string): Promise<void> {
  await minioClient.removeObject(bucket, objectName);
}
```

```yaml
# docker-compose.yml additions
  minio:
    image: minio/minio
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin
    ports:
      - "9000:9000"
      - "9001:9001"
    volumes:
      - minio_data:/data
```

## Database Schema

### `users`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `email` | `varchar(255)` | NOT NULL, UNIQUE |
| `password_hash` | `varchar(255)` | NOT NULL |
| `display_name` | `varchar(100)` | NOT NULL |
| `avatar_url` | `varchar(500)` | nullable |
| `bio` | `text` | nullable |
| `role` | `varchar(20)` | NOT NULL, DEFAULT 'student', CHECK IN ('student', 'instructor', 'admin') |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `categories`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(100)` | NOT NULL, UNIQUE |
| `slug` | `varchar(100)` | NOT NULL, UNIQUE |
| `icon` | `varchar(50)` | nullable |
| `sort_order` | `integer` | NOT NULL, DEFAULT 0 |

### `courses`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `instructor_id` | `integer` | NOT NULL, FK → users(id) |
| `title` | `varchar(255)` | NOT NULL |
| `slug` | `varchar(300)` | NOT NULL, UNIQUE |
| `description` | `text` | nullable |
| `short_description` | `varchar(500)` | nullable |
| `cover_image_key` | `varchar(500)` | nullable (MinIO object key) |
| `category_id` | `integer` | nullable, FK → categories(id) |
| `difficulty` | `varchar(20)` | NOT NULL, DEFAULT 'beginner', CHECK IN ('beginner', 'intermediate', 'advanced') |
| `price` | `decimal(10,2)` | NOT NULL, DEFAULT 0 (0 = free) |
| `status` | `varchar(20)` | NOT NULL, DEFAULT 'draft', CHECK IN ('draft', 'review', 'published', 'archived') |
| `is_featured` | `boolean` | NOT NULL, DEFAULT false |
| `enrollment_count` | `integer` | NOT NULL, DEFAULT 0 |
| `avg_rating` | `decimal(2,1)` | NOT NULL, DEFAULT 0 |
| `review_count` | `integer` | NOT NULL, DEFAULT 0 |
| `total_duration_minutes` | `integer` | NOT NULL, DEFAULT 0 (sum of all video lesson durations) |
| `total_lessons` | `integer` | NOT NULL, DEFAULT 0 |
| `published_at` | `timestamp` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `modules`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `course_id` | `integer` | NOT NULL, FK → courses(id) ON DELETE CASCADE |
| `title` | `varchar(255)` | NOT NULL |
| `description` | `text` | nullable |
| `sort_order` | `integer` | NOT NULL |
| `is_preview` | `boolean` | NOT NULL, DEFAULT false (first module can be free preview) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `lessons`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `module_id` | `integer` | NOT NULL, FK → modules(id) ON DELETE CASCADE |
| `title` | `varchar(255)` | NOT NULL |
| `lesson_type` | `varchar(20)` | NOT NULL, CHECK IN ('video', 'text', 'document', 'quiz') |
| `content` | `text` | nullable (HTML for text lessons) |
| `video_key` | `varchar(500)` | nullable (MinIO object key for videos) |
| `video_duration_seconds` | `integer` | nullable |
| `document_key` | `varchar(500)` | nullable (MinIO object key for documents) |
| `document_name` | `varchar(255)` | nullable (original filename) |
| `sort_order` | `integer` | NOT NULL |
| `is_preview` | `boolean` | NOT NULL, DEFAULT false |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `quizzes`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `lesson_id` | `integer` | NOT NULL, FK → lessons(id) ON DELETE CASCADE, UNIQUE |
| `passing_score` | `integer` | NOT NULL, DEFAULT 70 (percentage) |
| `max_attempts` | `integer` | nullable (null = unlimited) |
| `time_limit_minutes` | `integer` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `quiz_questions`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `quiz_id` | `integer` | NOT NULL, FK → quizzes(id) ON DELETE CASCADE |
| `question_text` | `text` | NOT NULL |
| `question_type` | `varchar(20)` | NOT NULL, DEFAULT 'single_choice', CHECK IN ('single_choice', 'multi_choice', 'true_false') |
| `points` | `integer` | NOT NULL, DEFAULT 1 |
| `sort_order` | `integer` | NOT NULL |
| `explanation` | `text` | nullable (shown after answering) |

### `quiz_options`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `question_id` | `integer` | NOT NULL, FK → quiz_questions(id) ON DELETE CASCADE |
| `option_text` | `varchar(500)` | NOT NULL |
| `is_correct` | `boolean` | NOT NULL, DEFAULT false |
| `sort_order` | `integer` | NOT NULL |

### `enrollments`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `course_id` | `integer` | NOT NULL, FK → courses(id) ON DELETE CASCADE |
| `enrolled_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `completed_at` | `timestamp` | nullable |
| `progress_percent` | `integer` | NOT NULL, DEFAULT 0 |
| `last_accessed_lesson_id` | `integer` | nullable, FK → lessons(id) ON DELETE SET NULL |
| `certificate_key` | `varchar(500)` | nullable (MinIO key for generated certificate PDF) |
| | | UNIQUE (user_id, course_id) |

### `lesson_progress`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `enrollment_id` | `integer` | NOT NULL, FK → enrollments(id) ON DELETE CASCADE |
| `lesson_id` | `integer` | NOT NULL, FK → lessons(id) ON DELETE CASCADE |
| `is_completed` | `boolean` | NOT NULL, DEFAULT false |
| `completed_at` | `timestamp` | nullable |
| `video_progress_seconds` | `integer` | NOT NULL, DEFAULT 0 (for resume) |
| | | UNIQUE (enrollment_id, lesson_id) |

### `quiz_attempts`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `enrollment_id` | `integer` | NOT NULL, FK → enrollments(id) ON DELETE CASCADE |
| `quiz_id` | `integer` | NOT NULL, FK → quizzes(id) ON DELETE CASCADE |
| `score` | `integer` | NOT NULL (percentage 0–100) |
| `passed` | `boolean` | NOT NULL |
| `answers` | `jsonb` | NOT NULL (array of `{ questionId, selectedOptionIds, isCorrect }`) |
| `started_at` | `timestamp` | NOT NULL |
| `completed_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `reviews`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `course_id` | `integer` | NOT NULL, FK → courses(id) ON DELETE CASCADE |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `rating` | `integer` | NOT NULL, CHECK BETWEEN 1 AND 5 |
| `title` | `varchar(200)` | nullable |
| `content` | `text` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | UNIQUE (course_id, user_id) |

## API Endpoints

### Public (Course Marketplace)
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/courses` | List published courses (paginated, filter, sort) |
| `GET` | `/api/courses/:slug` | Course detail (modules + lesson titles, no content) |
| `GET` | `/api/courses/:slug/preview` | Preview content (first module's lessons) |
| `GET` | `/api/courses/:id/reviews` | Course reviews |
| `GET` | `/api/categories` | List categories |
| `GET` | `/api/instructors/:id` | Instructor profile + courses |

### Student (authenticated)
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/courses/:id/enroll` | Enroll in course |
| `GET` | `/api/my/enrollments` | List enrolled courses with progress |
| `GET` | `/api/my/enrollments/:courseId` | Course content (full access) |
| `GET` | `/api/my/enrollments/:courseId/lessons/:lessonId` | Get lesson content + media URLs |
| `POST` | `/api/my/enrollments/:courseId/lessons/:lessonId/complete` | Mark lesson complete |
| `PUT` | `/api/my/enrollments/:courseId/lessons/:lessonId/progress` | Update video progress (seconds) |
| `POST` | `/api/my/enrollments/:courseId/quizzes/:quizId/attempt` | Submit quiz attempt |
| `GET` | `/api/my/enrollments/:courseId/quizzes/:quizId/attempts` | Get past quiz attempts |
| `GET` | `/api/my/enrollments/:courseId/certificate` | Get certificate download URL |
| `POST` | `/api/courses/:id/reviews` | Submit review (must be enrolled) |
| `PUT` | `/api/reviews/:id` | Update own review |
| `DELETE` | `/api/reviews/:id` | Delete own review |

### Instructor (authenticated, role=instructor)
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/instructor/courses` | List own courses (all statuses) |
| `POST` | `/api/instructor/courses` | Create course |
| `PUT` | `/api/instructor/courses/:id` | Update course metadata |
| `DELETE` | `/api/instructor/courses/:id` | Delete course (draft only) |
| `PATCH` | `/api/instructor/courses/:id/submit` | Submit for review (draft → review) |
| `GET` | `/api/instructor/courses/:id/modules` | List modules |
| `POST` | `/api/instructor/courses/:id/modules` | Create module |
| `PUT` | `/api/instructor/modules/:id` | Update module |
| `DELETE` | `/api/instructor/modules/:id` | Delete module |
| `PUT` | `/api/instructor/courses/:id/modules/reorder` | Reorder modules |
| `POST` | `/api/instructor/modules/:id/lessons` | Create lesson |
| `PUT` | `/api/instructor/lessons/:id` | Update lesson |
| `DELETE` | `/api/instructor/lessons/:id` | Delete lesson |
| `PUT` | `/api/instructor/modules/:id/lessons/reorder` | Reorder lessons |
| `POST` | `/api/instructor/upload/presign` | Get pre-signed upload URL |
| `DELETE` | `/api/instructor/upload/:key` | Delete uploaded file |
| `POST` | `/api/instructor/lessons/:id/quiz` | Create/update quiz |
| `GET` | `/api/instructor/courses/:id/stats` | Enrollment count, completion rate, ratings |
| `GET` | `/api/instructor/courses/:id/students` | List enrolled students with progress |
| `GET` | `/api/instructor/dashboard` | Overall instructor stats |

### Admin
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/admin/courses` | All courses (all statuses) |
| `PATCH` | `/api/admin/courses/:id/approve` | Approve course (review → published) |
| `PATCH` | `/api/admin/courses/:id/reject` | Reject course (review → draft, with feedback) |
| `PATCH` | `/api/admin/courses/:id/feature` | Toggle featured |
| `GET` | `/api/admin/categories` | Manage categories |
| `POST` | `/api/admin/categories` | Create category |
| `PUT` | `/api/admin/categories/:id` | Update category |
| `DELETE` | `/api/admin/categories/:id` | Delete category |
| `GET` | `/api/admin/dashboard` | Platform stats (total users, courses, enrollments, revenue) |

## Progress Calculation

```typescript
// services/progressService.ts

/**
 * Recalculate and update enrollment progress after a lesson is completed.
 *
 * progress_percent = (completed_lessons / total_lessons) * 100
 *
 * If progress reaches 100%:
 * 1. Set enrollment.completed_at
 * 2. Generate certificate PDF
 * 3. Upload to MinIO ('certificates' bucket)
 * 4. Store certificate_key in enrollment
 */
export async function updateProgress(enrollmentId: number): Promise<void> {
  const enrollment = await enrollmentModel.findById(enrollmentId);
  const totalLessons = await lessonModel.countByCourse(enrollment.course_id);
  const completedLessons = await lessonProgressModel.countCompleted(enrollmentId);

  const progressPercent = Math.round((completedLessons / totalLessons) * 100);

  await enrollmentModel.update(enrollmentId, { progress_percent: progressPercent });

  if (progressPercent === 100 && !enrollment.completed_at) {
    await enrollmentModel.update(enrollmentId, { completed_at: new Date() });
    await generateCertificate(enrollmentId);
  }
}
```

## Certificate Generation

```typescript
// services/certificateService.ts
import PDFDocument from 'pdfkit';

/**
 * Generate a completion certificate as a PDF.
 * Includes: student name, course title, instructor name, completion date, certificate ID.
 * Upload to MinIO and store the key in the enrollment record.
 */
export async function generateCertificate(enrollmentId: number): Promise<string> {
  // 1. Fetch enrollment + course + student + instructor data
  // 2. Create PDF with pdfkit
  // 3. Upload PDF buffer to MinIO ('certificates' bucket)
  // 4. Update enrollment.certificate_key
  // 5. Return the object key
}
```

## Frontend Pages & Components

### Student Pages
- **`MarketplacePage`** — Browse courses with filters
- **`CoursePreviewPage`** — Course info + curriculum outline + enroll button
- **`MyCoursesPage`** — Enrolled courses with progress bars
- **`CoursePlayerPage`** — Lesson content area + sidebar navigation
- **`QuizPage`** — Take quiz, see results
- **`CertificatePage`** — View/download certificate

### Instructor Pages
- **`InstructorDashboardPage`** — Stats, recent enrollments, course performance
- **`InstructorCoursesPage`** — List of own courses
- **`CourseEditorPage`** — Multi-tab editor (Details, Modules & Lessons, Settings)
- **`LessonEditorPage`** — Edit lesson content, upload files
- **`QuizEditorPage`** — Build quiz questions
- **`CourseStudentsPage`** — Student list with progress

### Admin Pages
- **`AdminDashboardPage`** — Platform metrics
- **`AdminCoursesPage`** — Review/approve courses
- **`AdminCategoriesPage`** — Category management

### Components
```
features/
├── marketplace/
│   ├── components/
│   │   ├── CourseGrid.tsx            # Grid of course cards
│   │   ├── CourseCard.tsx            # Cover image, title, instructor, rating, price, enrollment count
│   │   ├── CourseFilters.tsx         # Category, difficulty, price range, rating, search
│   │   ├── FeaturedCourses.tsx       # Featured carousel at top
│   │   └── CategoryNav.tsx           # Category pills/tabs
│   └── hooks/
│       └── useCourses.ts
├── course-preview/
│   ├── components/
│   │   ├── CourseHeader.tsx          # Cover image, title, short desc, instructor, stats
│   │   ├── CourseCurriculum.tsx      # Accordion: modules → lesson titles (locked/unlocked icons)
│   │   ├── CourseInfo.tsx            # Full description, what you'll learn, requirements
│   │   ├── EnrollButton.tsx          # "Enroll Free" or "Enroll $XX" with mock payment
│   │   ├── InstructorInfo.tsx        # Instructor card (avatar, name, bio, course count)
│   │   ├── CourseReviews.tsx         # Rating summary + review list
│   │   └── CourseStats.tsx           # Duration, lessons, difficulty, students
│   └── hooks/
│       └── useCoursePreview.ts
├── course-player/
│   ├── components/
│   │   ├── PlayerLayout.tsx          # Sidebar (curriculum) + Content area
│   │   ├── CourseSidebar.tsx         # Module/lesson tree with completion checkmarks
│   │   ├── LessonContent.tsx         # Switch on lesson type → appropriate viewer
│   │   ├── VideoPlayer.tsx           # HTML5 video with pre-signed URL, progress tracking
│   │   ├── TextLesson.tsx            # Rendered HTML content
│   │   ├── DocumentViewer.tsx        # PDF embed/download link
│   │   ├── LessonNav.tsx            # Previous / Next lesson + Mark Complete button
│   │   ├── ProgressBar.tsx           # Overall course progress at top
│   │   └── ResumePrompt.tsx          # "Continue where you left off" banner
│   ├── hooks/
│   │   ├── useCoursePlayer.ts        # Full player state management
│   │   ├── useVideoProgress.ts       # Track video playback position
│   │   └── useLessonProgress.ts      # Mark complete, fetch progress
├── quizzes/
│   ├── components/
│   │   ├── QuizPlayer.tsx            # Full quiz taking interface
│   │   ├── QuizQuestion.tsx          # Question with radio/checkbox options
│   │   ├── QuizTimer.tsx             # Countdown if time-limited
│   │   ├── QuizResults.tsx           # Score, pass/fail, question review with explanations
│   │   ├── QuizAttemptHistory.tsx    # Past attempts list
│   │   └── QuizBuilder.tsx           # Instructor: build questions + options
│   └── hooks/
│       └── useQuiz.ts
├── course-editor/
│   ├── components/
│   │   ├── CourseForm.tsx            # Title, description, category, difficulty, price, cover image
│   │   ├── ModuleManager.tsx         # List of modules, drag to reorder, add/edit/delete
│   │   ├── LessonManager.tsx         # List of lessons in a module, reorder, add/edit/delete
│   │   ├── LessonEditor.tsx          # Type selector + content editor + file upload
│   │   ├── VideoUploader.tsx         # Upload with progress bar, uses pre-signed URL
│   │   ├── DocumentUploader.tsx      # Same pattern for PDFs
│   │   ├── ImageUploader.tsx         # Cover image upload
│   │   ├── CourseSettings.tsx        # Status, preview toggle, publish submit
│   │   └── CurriculumPreview.tsx     # Preview as student would see it
│   └── hooks/
│       ├── useCourseEditor.ts
│       └── useFileUpload.ts          # Pre-signed URL upload with progress tracking
├── certificates/
│   ├── components/
│   │   ├── CertificatePreview.tsx    # Visual certificate preview
│   │   └── CertificateDownload.tsx   # Download button (fetches pre-signed URL)
├── instructor-dashboard/
│   ├── components/
│   │   ├── InstructorStats.tsx       # Total students, courses, avg rating, completions
│   │   ├── CoursePerformance.tsx     # Per-course: enrollments, completion %, rating
│   │   ├── RecentEnrollments.tsx     # Latest enrollments
│   │   └── RevenueChart.tsx          # Mock revenue over time
│   └── hooks/
│       └── useInstructorDashboard.ts
```

## Key Implementation Notes

- **Pre-signed upload flow**: Frontend requests a pre-signed PUT URL from the server → server generates it from MinIO → frontend uploads directly to MinIO using `PUT` with the file → frontend notifies server of the upload key → server stores the key in the DB. This avoids streaming large files through the Node server.
- **Video progress tracking**: `useVideoProgress` hook listens to the HTML5 video `timeupdate` event. Every 10 seconds, it sends the current playback position to `PUT /api/my/enrollments/:courseId/lessons/:lessonId/progress`. On resume, seek to `video_progress_seconds`.
- **Quiz grading**: Done server-side. Client submits `{ answers: [{ questionId, selectedOptionIds }] }`. Server looks up correct answers, computes score, returns detailed results with explanations.
- **Certificate PDF**: Use `pdfkit`. Design a clean certificate with: decorative border, "Certificate of Completion" header, student name, course title, completion date, instructor name, unique certificate ID.

## Seed Data
- 8 users (4 students, 3 instructors, 1 admin)
- 8 categories: "Web Development", "Data Science", "Mobile Development", "DevOps", "Design", "Business", "Marketing", "Personal Development"
- 10 courses (7 published, 2 draft, 1 in review) with varied pricing and difficulty
- 3–6 modules per course, 3–5 lessons per module
- Quizzes for some lessons (3–5 questions each)
- 30 enrollments with varied progress (some complete with certificates)
- 15 quiz attempts
- 20 reviews
- MinIO seed: placeholder video/document/image keys (actual files not needed, just the DB records)

---
---

# PROJECT 19: Real-Time Chat Application

**Folder**: `19-realtime-chat/`

## Learning Objectives
- **WebSockets (Socket.io)** — Bidirectional real-time communication
- Socket.io rooms — Mapping conversations to socket rooms
- Socket authentication — JWT-based auth for WebSocket connections
- Connection management — Handling connects, disconnects, reconnections
- Redis pub/sub — Scaling WebSockets across multiple server instances
- Message delivery guarantees — Handling offline messages, message ordering
- Real-time event architecture — Event-driven patterns

## Features

1. **1:1 Direct Messages** — Private conversations between two users
2. **Group chats** — Create groups, add/remove members, group name/avatar, group admin
3. **Real-time messaging** — Messages appear instantly for all participants (via WebSocket)
4. **Typing indicators** — Real-time "Alice is typing..." with 3-second timeout
5. **Read receipts** — "Seen" indicators (double checkmark), show who has read in group chats
6. **Online presence** — Real-time online/offline status (green dot) via socket connection
7. **File/Image sharing** — Upload images and files, show inline image previews
8. **Message editing** — Edit sent messages (show "edited" label)
9. **Message deletion** — Delete messages (show "This message was deleted" placeholder)
10. **Emoji reactions** — React to messages with emoji
11. **Thread replies** — Reply to a specific message (quoted reply)
12. **Unread counts** — Badge counts update in real-time
13. **Message search** — Search within conversations
14. **User profiles** — Display name, avatar, status message
15. **Notification sounds** — Play sound on new message (configurable)

## Socket.io Event Architecture

```typescript
// socket/events.ts — All WebSocket events

// === CLIENT → SERVER ===
interface ClientEvents {
  // Connection
  'authenticate': (token: string) => void;

  // Messages
  'message:send': (data: { conversationId: number; content: string; replyToId?: number }) => void;
  'message:edit': (data: { messageId: number; content: string }) => void;
  'message:delete': (data: { messageId: number }) => void;
  'message:react': (data: { messageId: number; emoji: string }) => void;
  'message:unreact': (data: { messageId: number; emoji: string }) => void;

  // Typing
  'typing:start': (data: { conversationId: number }) => void;
  'typing:stop': (data: { conversationId: number }) => void;

  // Read receipts
  'message:read': (data: { conversationId: number; messageId: number }) => void;

  // Conversations
  'conversation:join': (data: { conversationId: number }) => void;
  'conversation:leave': (data: { conversationId: number }) => void;
}

// === SERVER → CLIENT ===
interface ServerEvents {
  // Connection
  'authenticated': (data: { userId: number }) => void;
  'auth_error': (data: { message: string }) => void;

  // Messages
  'message:new': (data: Message) => void;
  'message:edited': (data: { messageId: number; content: string; updatedAt: string }) => void;
  'message:deleted': (data: { messageId: number }) => void;
  'message:reaction_added': (data: { messageId: number; userId: number; emoji: string }) => void;
  'message:reaction_removed': (data: { messageId: number; userId: number; emoji: string }) => void;

  // Typing
  'typing:update': (data: { conversationId: number; userId: number; isTyping: boolean }) => void;

  // Read receipts
  'message:read_receipt': (data: { conversationId: number; userId: number; messageId: number }) => void;

  // Presence
  'presence:update': (data: { userId: number; status: 'online' | 'offline' }) => void;

  // Conversations
  'conversation:updated': (data: Conversation) => void;
  'conversation:new_member': (data: { conversationId: number; user: User }) => void;
  'conversation:member_removed': (data: { conversationId: number; userId: number }) => void;

  // Unread
  'unread:update': (data: { conversationId: number; count: number }) => void;

  // Errors
  'error': (data: { message: string; code: string }) => void;
}
```

## Socket.io Server Setup

```typescript
// config/socket.ts
import { Server as SocketServer } from 'socket.io';
import { createAdapter } from '@socket.io/redis-adapter';
import { Server as HttpServer } from 'http';
import { redis } from './redis';
import Redis from 'ioredis';

export function setupSocket(httpServer: HttpServer): SocketServer {
  const io = new SocketServer(httpServer, {
    cors: { origin: process.env.CLIENT_URL, credentials: true },
    pingInterval: 25000,      // Heartbeat every 25s
    pingTimeout: 60000,       // Disconnect after 60s without pong
  });

  // Redis adapter for scaling across multiple server instances
  const pubClient = redis.duplicate();
  const subClient = redis.duplicate();
  io.adapter(createAdapter(pubClient, subClient));

  return io;
}

// socket/index.ts
export function initializeSocketHandlers(io: SocketServer) {
  io.use(socketAuthMiddleware);  // Verify JWT from handshake

  io.on('connection', (socket) => {
    const userId = socket.data.userId;

    // Track user presence
    trackOnline(userId);
    broadcastPresence(io, userId, 'online');

    // Join rooms for all user's conversations
    joinUserRooms(socket, userId);

    // Register event handlers
    registerMessageHandlers(socket, io);
    registerTypingHandlers(socket, io);
    registerReadReceiptHandlers(socket, io);

    socket.on('disconnect', () => {
      trackOffline(userId);
      broadcastPresence(io, userId, 'offline');
    });
  });
}
```

## Socket Authentication Middleware

```typescript
// socket/middleware/auth.ts
import jwt from 'jsonwebtoken';
import { Socket } from 'socket.io';

/**
 * Verify JWT token from the socket handshake.
 * Token can be passed in:
 * 1. handshake.auth.token (preferred — Socket.io auth payload)
 * 2. handshake.headers.authorization (Bearer token fallback)
 *
 * On success: attach userId to socket.data
 * On failure: disconnect with auth_error event
 */
export function socketAuthMiddleware(socket: Socket, next: (err?: Error) => void) {
  const token = socket.handshake.auth?.token
    || socket.handshake.headers.authorization?.replace('Bearer ', '');

  if (!token) return next(new Error('Authentication required'));

  try {
    const payload = jwt.verify(token, process.env.JWT_SECRET!) as { id: number };
    socket.data.userId = payload.id;
    next();
  } catch {
    next(new Error('Invalid token'));
  }
}
```

## Database Schema

### `users`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `email` | `varchar(255)` | NOT NULL, UNIQUE |
| `password_hash` | `varchar(255)` | NOT NULL |
| `username` | `varchar(50)` | NOT NULL, UNIQUE |
| `display_name` | `varchar(100)` | NOT NULL |
| `avatar_key` | `varchar(500)` | nullable (MinIO object key) |
| `status_message` | `varchar(200)` | nullable ("In a meeting", "On vacation") |
| `is_online` | `boolean` | NOT NULL, DEFAULT false |
| `last_seen_at` | `timestamp` | nullable |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `conversations`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `type` | `varchar(10)` | NOT NULL, CHECK IN ('direct', 'group') |
| `name` | `varchar(100)` | nullable (groups only) |
| `avatar_key` | `varchar(500)` | nullable (groups only) |
| `created_by` | `integer` | nullable, FK → users(id) |
| `last_message_at` | `timestamp` | nullable |
| `last_message_preview` | `varchar(200)` | nullable (preview text for conversation list) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `conversation_members`
| Column | Type | Constraints |
|---|---|---|
| `conversation_id` | `integer` | FK → conversations(id) ON DELETE CASCADE |
| `user_id` | `integer` | FK → users(id) ON DELETE CASCADE |
| `role` | `varchar(20)` | NOT NULL, DEFAULT 'member', CHECK IN ('admin', 'member') |
| `last_read_message_id` | `integer` | nullable, FK → messages(id) ON DELETE SET NULL |
| `is_muted` | `boolean` | NOT NULL, DEFAULT false |
| `joined_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | PRIMARY KEY (conversation_id, user_id) |

### `messages`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `conversation_id` | `integer` | NOT NULL, FK → conversations(id) ON DELETE CASCADE |
| `user_id` | `integer` | NOT NULL, FK → users(id) |
| `content` | `text` | NOT NULL |
| `message_type` | `varchar(20)` | NOT NULL, DEFAULT 'text', CHECK IN ('text', 'image', 'file', 'system') |
| `reply_to_id` | `integer` | nullable, FK → messages(id) ON DELETE SET NULL |
| `is_edited` | `boolean` | NOT NULL, DEFAULT false |
| `is_deleted` | `boolean` | NOT NULL, DEFAULT false (soft delete — shows "deleted" placeholder) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

**Index**: `(conversation_id, created_at DESC)` for message pagination

### `message_attachments`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `message_id` | `integer` | NOT NULL, FK → messages(id) ON DELETE CASCADE |
| `file_key` | `varchar(500)` | NOT NULL (MinIO object key) |
| `file_name` | `varchar(255)` | NOT NULL |
| `file_size` | `integer` | NOT NULL (bytes) |
| `mime_type` | `varchar(100)` | NOT NULL |
| `width` | `integer` | nullable (for images) |
| `height` | `integer` | nullable (for images) |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `reactions`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `message_id` | `integer` | NOT NULL, FK → messages(id) ON DELETE CASCADE |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `emoji` | `varchar(10)` | NOT NULL |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | UNIQUE (message_id, user_id, emoji) |

## API Endpoints (REST — for non-realtime operations)

### Auth
Standard JWT auth endpoints (same as Tier 1)

### Conversations
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/conversations` | List user's conversations (sorted by last_message_at) |
| `POST` | `/api/conversations/direct` | Start/get DM (body: `{ userId }`) |
| `POST` | `/api/conversations/group` | Create group (body: `{ name, memberIds }`) |
| `GET` | `/api/conversations/:id` | Get conversation details + members |
| `PUT` | `/api/conversations/:id` | Update group (name, avatar) — admin only |
| `POST` | `/api/conversations/:id/members` | Add member — admin only |
| `DELETE` | `/api/conversations/:id/members/:userId` | Remove member — admin only |
| `POST` | `/api/conversations/:id/leave` | Leave group |
| `PATCH` | `/api/conversations/:id/mute` | Toggle mute |

### Messages (REST fallback for history loading)
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/conversations/:id/messages` | Get message history (cursor: `?before=messageId&limit=50`) |
| `GET` | `/api/messages/search` | Search messages (`?q=keyword&conversationId=optional`) |

### Files
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/upload/presign` | Get pre-signed upload URL for file/image |
| `GET` | `/api/files/:key` | Get pre-signed download URL for file/image |

### Users
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/users` | List all users (for starting new conversations) |
| `GET` | `/api/users/:id` | Get user profile |
| `PUT` | `/api/users/me` | Update own profile (display name, avatar, status message) |
| `GET` | `/api/users/online` | Get online status of user's contacts |

## Message Flow (WebSocket)

```
1. User A types message, hits send
2. Client emits 'message:send' with { conversationId, content, replyToId? }
3. Server handler:
   a. Insert message into PostgreSQL
   b. Update conversation.last_message_at and last_message_preview
   c. Emit 'message:new' to all sockets in the conversation room
   d. For offline members: increment their unread count
   e. Emit 'unread:update' to online members not in the active room
4. All connected clients in the room receive 'message:new' and append to UI
5. When User B opens the conversation, emit 'message:read' with the latest messageId
6. Server updates last_read_message_id, emits 'message:read_receipt' to the room
```

## Typing Indicator Flow

```typescript
// socket/handlers/typing.ts

/**
 * Typing indicator with automatic timeout.
 * 
 * Client sends 'typing:start' when user begins typing.
 * Client sends 'typing:stop' when user stops (or input blurs).
 * Server broadcasts to all other users in the conversation room.
 * 
 * Auto-cleanup: If no 'typing:start' received for 3 seconds,
 * server assumes user stopped typing (Redis TTL handles this).
 */

// Track typing in Redis with 3-second TTL
// Key: `typing:${conversationId}:${userId}` = '1', EX 3

// On 'typing:start':
//   SET typing key with 3s TTL
//   Broadcast 'typing:update' { isTyping: true } to room (exclude sender)

// On 'typing:stop' or TTL expiry:
//   DEL typing key
//   Broadcast 'typing:update' { isTyping: false } to room

// Frontend polls typing keys to determine who is typing
// OR use Redis keyspace notifications for TTL expiry (advanced)
// Simpler: client sends 'typing:start' every 2s while typing, server uses 3s TTL
```

## Presence System

```typescript
// services/presenceService.ts

/**
 * Track online presence using Redis sets + socket connection state.
 *
 * When user connects via WebSocket:
 *   - Add userId to Redis set 'online_users'
 *   - Store socket-to-user mapping: SET socket:${socketId} = userId
 *   - Update users.is_online = true, users.last_seen_at = null
 *   - Broadcast 'presence:update' { status: 'online' } to all contacts
 *
 * When user disconnects:
 *   - Check if user has any OTHER active sockets (multi-tab support)
 *   - If no other sockets: remove from 'online_users', set is_online = false, set last_seen_at
 *   - Broadcast 'presence:update' { status: 'offline' }
 *
 * Multi-tab support:
 *   - Redis set 'user_sockets:${userId}' stores all active socket IDs
 *   - On connect: SADD socket ID
 *   - On disconnect: SREM socket ID, check if set is now empty
 */
```

## Frontend Pages & Components

### Layout
- **2-panel layout**: Conversation list sidebar | Chat area (fills remaining space)
- Mobile responsive: sidebar as overlay on small screens

### Components
```
layouts/
├── ChatLayout.tsx             # Sidebar + chat area
features/
├── conversations/
│   ├── components/
│   │   ├── ConversationList.tsx       # Scrollable list sorted by last message
│   │   ├── ConversationItem.tsx       # Avatar(s), name, last msg preview, time, unread badge
│   │   ├── ConversationSearch.tsx     # Filter conversations by name
│   │   ├── NewConversationModal.tsx   # Search users → start DM or create group
│   │   ├── GroupSettingsModal.tsx     # Name, avatar, members, leave group
│   │   ├── MemberList.tsx            # Group member list with role badges
│   │   └── UnreadBadge.tsx           # Animated badge component
│   └── hooks/
│       ├── useConversations.ts        # List + real-time updates
│       └── useConversation.ts         # Single conversation state
├── messages/
│   ├── components/
│   │   ├── MessageArea.tsx            # Scrollable message container
│   │   ├── MessageBubble.tsx          # Message with avatar, content, time, reactions, reply
│   │   │   ├── MessageContent.tsx     # Text content with link detection
│   │   │   ├── MessageImage.tsx       # Inline image with lightbox
│   │   │   ├── MessageFile.tsx        # File attachment card (icon, name, size, download)
│   │   │   ├── MessageReply.tsx       # Quoted reply preview above message
│   │   │   ├── MessageActions.tsx     # Hover menu: reply, react, edit, delete
│   │   │   └── MessageStatus.tsx      # Sent ✓, Delivered ✓✓, Read ✓✓ (blue)
│   │   ├── MessageInput.tsx           # Multi-line input + file attach + emoji + send
│   │   │   ├── EmojiPicker.tsx        # Emoji grid overlay
│   │   │   ├── FileUploadButton.tsx   # File/image upload with preview
│   │   │   └── ReplyPreview.tsx       # Shows quoted message when replying
│   │   ├── TypingIndicator.tsx        # "Alice is typing..." with animated dots
│   │   ├── DateDivider.tsx            # "Today", "Yesterday", "January 15"
│   │   ├── SystemMessage.tsx          # "Alice added Bob to the group"
│   │   ├── ReactionBar.tsx            # Emoji reactions below message (grouped by emoji)
│   │   ├── ReactionPicker.tsx         # Quick reaction emoji picker
│   │   ├── NewMessagesBanner.tsx      # "↓ New messages" scroll-to-bottom button
│   │   ├── MessageSearch.tsx          # Search within conversation
│   │   └── ScrollToBottom.tsx         # Floating button when scrolled up
│   ├── hooks/
│   │   ├── useMessages.ts            # Fetch history + listen for new messages
│   │   ├── useMessageSend.ts         # Send message via socket
│   │   ├── useInfiniteScroll.ts      # Load older messages on scroll up
│   │   └── useMessageActions.ts      # Edit, delete, react
├── typing/
│   ├── hooks/
│   │   ├── useTypingEmit.ts          # Emit typing events on input change (debounced)
│   │   └── useTypingSubscribe.ts     # Listen for typing events in current conversation
├── presence/
│   ├── components/
│   │   ├── OnlineIndicator.tsx       # Green/gray dot (component)
│   │   └── LastSeen.tsx              # "Last seen 2 hours ago"
│   └── hooks/
│       └── usePresence.ts            # Listen for presence updates
├── files/
│   ├── components/
│   │   ├── FilePreview.tsx           # Preview before sending
│   │   ├── ImageLightbox.tsx         # Full-screen image viewer
│   │   └── UploadProgress.tsx        # Upload progress bar
│   └── hooks/
│       └── useFileUpload.ts          # Pre-signed URL upload with progress
├── users/
│   ├── components/
│   │   ├── UserAvatar.tsx            # Avatar with online indicator dot
│   │   ├── UserProfile.tsx           # Profile view (click on avatar)
│   │   ├── UserSearch.tsx            # Search users for new conversations
│   │   └── ProfileEditor.tsx         # Edit own profile
│   └── hooks/
│       └── useUsers.ts
├── notifications/
│   └── hooks/
│       └── useNotificationSound.ts   # Play sound on new message
├── socket/
│   ├── SocketProvider.tsx            # React context: manages Socket.io connection
│   ├── useSocket.ts                  # Hook to access socket instance
│   └── useSocketEvent.ts            # Hook to subscribe to a socket event
```

## Socket.io Client Setup (React)

```typescript
// socket/SocketProvider.tsx
import { createContext, useContext, useEffect, useRef, useState } from 'react';
import { io, Socket } from 'socket.io-client';
import { useAuth } from '../features/auth/hooks/useAuth';

const SocketContext = createContext<Socket | null>(null);

export function SocketProvider({ children }: { children: React.ReactNode }) {
  const { token } = useAuth();
  const [socket, setSocket] = useState<Socket | null>(null);

  useEffect(() => {
    if (!token) return;

    const newSocket = io(import.meta.env.VITE_API_URL, {
      auth: { token },
      reconnection: true,
      reconnectionAttempts: 10,
      reconnectionDelay: 1000,
      reconnectionDelayMax: 5000,
    });

    newSocket.on('connect', () => console.log('Socket connected'));
    newSocket.on('disconnect', (reason) => console.log('Socket disconnected:', reason));
    newSocket.on('connect_error', (err) => console.error('Socket auth error:', err.message));

    setSocket(newSocket);

    return () => { newSocket.disconnect(); };
  }, [token]);

  return (
    <SocketContext.Provider value={socket}>
      {children}
    </SocketContext.Provider>
  );
}

export function useSocket() {
  return useContext(SocketContext);
}

// socket/useSocketEvent.ts
export function useSocketEvent<T>(event: string, handler: (data: T) => void) {
  const socket = useSocket();
  useEffect(() => {
    if (!socket) return;
    socket.on(event, handler);
    return () => { socket.off(event, handler); };
  }, [socket, event, handler]);
}
```

## Key Implementation Notes

- **Room management**: Each conversation maps to a Socket.io room named `conversation:${id}`. When a user opens the app, they join all their conversation rooms. When a user opens a specific conversation, the client also emits `conversation:join` to mark it as "active" (for read receipt purposes).
- **Redis pub/sub adapter**: Essential for horizontal scaling. Without it, messages only reach sockets connected to the same Node instance. With it, Redis fans out events to all instances.
- **Unread count calculation**: Stored in Redis hash `unread:${userId}` with field `${conversationId}`. Incremented on new message (if user not in active room). Reset to 0 when user reads the conversation. Faster than querying the DB every time.
- **Message ordering**: Messages are ordered by `created_at DESC`. Use `id` as cursor for pagination (since IDs are sequential). Handle clock skew by using server timestamp, not client.
- **Multi-tab**: A user can have multiple browser tabs open. Track all socket IDs per user in Redis. Only emit "offline" when ALL sockets disconnect.
- **Soft delete**: Deleted messages show "This message was deleted" in place. The `content` field is cleared server-side, `is_deleted` is set to true. Original content is not recoverable.

## Docker Compose Additions

```yaml
  minio:
    image: minio/minio
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin
    ports:
      - "9000:9000"
      - "9001:9001"
    volumes:
      - minio_data:/data
```

## Seed Data
- 8 users with varied profiles and status messages
- 5 direct conversations with 30–100 messages each
- 3 group chats with 4–6 members, 50–150 messages each
- Messages with varied types: text, images (placeholder keys), files, system messages
- Reactions on ~20% of messages
- 10 threaded replies
- Some edited and deleted messages
- Read receipts at various points in conversations

---
---

# PROJECT 20: Multi-Vendor E-Commerce Marketplace

**Folder**: `20-marketplace/`

## Learning Objectives
- **Stripe integration** — Checkout sessions, webhooks, payment intents
- **Stripe Connect** — Onboarding vendors, split payments
- Product variant modeling (size/color combinations)
- Complex order lifecycle (placed → paid → shipped → delivered)
- Webhook handling — Verifying Stripe signatures, idempotent processing
- Multi-role marketplace (buyer, vendor, admin)
- Shopping cart with variant selection
- Review moderation

## Features

1. **Vendor onboarding** — Register as vendor, store profile (name, description, logo, banner), Stripe Connect onboarding
2. **Vendor storefront** — Each vendor has a public store page with their products
3. **Product management** — Vendors create products with title, description, images, category, base price
4. **Product variants** — Variants by attributes (Size, Color, Material). Each variant has its own SKU, price override, stock quantity, image
5. **Product images** — Multiple images per product, set primary image, upload to MinIO
6. **Shopping cart** — Add products (with specific variant), adjust quantities, persistent cart
7. **Checkout** — Stripe Checkout Session: customer pays, platform takes commission, vendor receives remainder
8. **Order management** — Orders split by vendor. Each vendor fulfills their portion. Tracking numbers.
9. **Order lifecycle** — Placed → Paid (webhook) → Processing → Shipped (vendor adds tracking) → Delivered
10. **Reviews & ratings** — Customers review products (verified purchase only), vendors can respond
11. **Admin panel** — Approve vendors, moderate reviews, platform-wide dashboard, commission settings
12. **Category system** — Hierarchical categories managed by admin
13. **Search & filtering** — Full-text search, filter by category, price range, rating, vendor
14. **Wishlist** — Save products to wishlist
15. **Vendor dashboard** — Sales, revenue, orders, product performance, payout history

## Stripe Integration Architecture

```typescript
// services/stripeService.ts
import Stripe from 'stripe';

const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!);

/**
 * Stripe Connect flow (for vendor onboarding):
 * 1. Vendor clicks "Connect with Stripe"
 * 2. Server creates a Stripe Connect account (Standard or Express)
 * 3. Server generates an account link (onboarding URL)
 * 4. Vendor completes Stripe's onboarding flow
 * 5. Stripe redirects back to our app
 * 6. We verify the account is active via webhook or API check
 */

export async function createConnectAccount(vendorId: number, email: string): Promise<string> {
  const account = await stripe.accounts.create({
    type: 'express',
    email,
    capabilities: { card_payments: { requested: true }, transfers: { requested: true } },
  });

  // Store account.id in vendors table
  // Return the onboarding URL
  const accountLink = await stripe.accountLinks.create({
    account: account.id,
    refresh_url: `${process.env.FRONTEND_URL}/vendor/stripe/refresh`,
    return_url: `${process.env.FRONTEND_URL}/vendor/stripe/complete`,
    type: 'account_onboarding',
  });

  return accountLink.url;
}

/**
 * Checkout flow:
 * 1. Customer clicks "Checkout"
 * 2. Server creates a Stripe Checkout Session with line items
 * 3. Each line item linked to the vendor's Connect account via `transfer_data`
 * 4. Platform commission taken via `application_fee_amount`
 * 5. Customer redirected to Stripe's hosted checkout page
 * 6. On success: Stripe sends 'checkout.session.completed' webhook
 * 7. Server creates order records, deducts stock, clears cart
 */

export async function createCheckoutSession(
  cartItems: CartItemWithProduct[],
  customerId: number,
  shippingAddress: Address,
): Promise<string> {
  // Group cart items by vendor
  const itemsByVendor = groupBy(cartItems, item => item.product.vendor_id);

  // For simplicity with multiple vendors, use a single checkout session
  // with `payment_intent_data.transfer_group` for grouped transfers
  const lineItems = cartItems.map(item => ({
    price_data: {
      currency: 'usd',
      product_data: { name: item.product.name },
      unit_amount: Math.round(item.unit_price * 100), // cents
    },
    quantity: item.quantity,
  }));

  const session = await stripe.checkout.sessions.create({
    mode: 'payment',
    line_items: lineItems,
    payment_intent_data: {
      transfer_group: `order_${Date.now()}`, // Group transfers together
    },
    success_url: `${process.env.FRONTEND_URL}/checkout/success?session_id={CHECKOUT_SESSION_ID}`,
    cancel_url: `${process.env.FRONTEND_URL}/cart`,
    metadata: { customerId: String(customerId) },
  });

  return session.url!;
}

/**
 * After successful payment, create transfers to each vendor:
 * For each vendor's portion of the order:
 *   Transfer (vendor_total - platform_commission) to vendor's Connect account
 */
export async function createTransfers(
  paymentIntentId: string,
  vendorAmounts: { vendorStripeAccountId: string; amount: number }[],
  transferGroup: string,
): Promise<void> {
  const PLATFORM_COMMISSION_PERCENT = 10; // 10% platform fee

  for (const { vendorStripeAccountId, amount } of vendorAmounts) {
    const commission = Math.round(amount * PLATFORM_COMMISSION_PERCENT / 100);
    const vendorPayout = amount - commission;

    await stripe.transfers.create({
      amount: vendorPayout,
      currency: 'usd',
      destination: vendorStripeAccountId,
      transfer_group: transferGroup,
    });
  }
}
```

## Webhook Handler

```typescript
// routes/webhooks.ts
import express from 'express';
import Stripe from 'stripe';

const router = express.Router();

/**
 * Stripe webhook endpoint.
 * IMPORTANT: This route uses express.raw() middleware, NOT express.json()
 * because Stripe signature verification requires the raw body.
 *
 * Events handled:
 * - checkout.session.completed → Create order, deduct stock, clear cart, start transfers
 * - account.updated → Update vendor Stripe account status
 * - transfer.created → Log payout to vendor
 * - payment_intent.payment_failed → Mark order as payment_failed
 */
router.post('/stripe',
  express.raw({ type: 'application/json' }),
  async (req, res) => {
    const sig = req.headers['stripe-signature']!;
    let event: Stripe.Event;

    try {
      event = stripe.webhooks.constructEvent(req.body, sig, process.env.STRIPE_WEBHOOK_SECRET!);
    } catch (err) {
      return res.status(400).send(`Webhook signature verification failed`);
    }

    // Idempotency: Check if this event.id has already been processed
    const alreadyProcessed = await webhookEventModel.exists(event.id);
    if (alreadyProcessed) return res.json({ received: true });

    // Process the event
    switch (event.type) {
      case 'checkout.session.completed':
        await handleCheckoutCompleted(event.data.object as Stripe.Checkout.Session);
        break;
      case 'account.updated':
        await handleAccountUpdated(event.data.object as Stripe.Account);
        break;
      // ... other events
    }

    // Record event as processed (idempotency)
    await webhookEventModel.create({ event_id: event.id, type: event.type });

    res.json({ received: true });
  }
);
```

## Database Schema

### `users`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `email` | `varchar(255)` | NOT NULL, UNIQUE |
| `password_hash` | `varchar(255)` | NOT NULL |
| `display_name` | `varchar(100)` | NOT NULL |
| `avatar_url` | `varchar(500)` | nullable |
| `role` | `varchar(20)` | NOT NULL, DEFAULT 'buyer', CHECK IN ('buyer', 'vendor', 'admin') |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `vendors`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE, UNIQUE |
| `store_name` | `varchar(200)` | NOT NULL |
| `store_slug` | `varchar(200)` | NOT NULL, UNIQUE |
| `store_description` | `text` | nullable |
| `logo_key` | `varchar(500)` | nullable (MinIO) |
| `banner_key` | `varchar(500)` | nullable (MinIO) |
| `stripe_account_id` | `varchar(100)` | nullable |
| `stripe_onboarding_complete` | `boolean` | NOT NULL, DEFAULT false |
| `is_approved` | `boolean` | NOT NULL, DEFAULT false |
| `commission_rate` | `decimal(4,2)` | NOT NULL, DEFAULT 10.00 (percentage) |
| `total_sales` | `decimal(12,2)` | NOT NULL, DEFAULT 0 |
| `total_products` | `integer` | NOT NULL, DEFAULT 0 |
| `avg_rating` | `decimal(2,1)` | NOT NULL, DEFAULT 0 |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `categories`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(100)` | NOT NULL |
| `slug` | `varchar(100)` | NOT NULL, UNIQUE |
| `parent_id` | `integer` | nullable, FK → categories(id) ON DELETE CASCADE |
| `image_key` | `varchar(500)` | nullable |
| `sort_order` | `integer` | NOT NULL, DEFAULT 0 |

### `products`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `vendor_id` | `integer` | NOT NULL, FK → vendors(id) ON DELETE CASCADE |
| `category_id` | `integer` | nullable, FK → categories(id) ON DELETE SET NULL |
| `name` | `varchar(255)` | NOT NULL |
| `slug` | `varchar(300)` | NOT NULL, UNIQUE |
| `description` | `text` | nullable |
| `short_description` | `varchar(500)` | nullable |
| `base_price` | `decimal(10,2)` | NOT NULL |
| `compare_at_price` | `decimal(10,2)` | nullable (for "was $X, now $Y") |
| `has_variants` | `boolean` | NOT NULL, DEFAULT false |
| `total_stock` | `integer` | NOT NULL, DEFAULT 0 (sum of all variant stocks, or direct if no variants) |
| `is_active` | `boolean` | NOT NULL, DEFAULT true |
| `is_featured` | `boolean` | NOT NULL, DEFAULT false |
| `avg_rating` | `decimal(2,1)` | NOT NULL, DEFAULT 0 |
| `review_count` | `integer` | NOT NULL, DEFAULT 0 |
| `sales_count` | `integer` | NOT NULL, DEFAULT 0 |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `product_images`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `product_id` | `integer` | NOT NULL, FK → products(id) ON DELETE CASCADE |
| `image_key` | `varchar(500)` | NOT NULL (MinIO) |
| `alt_text` | `varchar(200)` | nullable |
| `sort_order` | `integer` | NOT NULL, DEFAULT 0 |
| `is_primary` | `boolean` | NOT NULL, DEFAULT false |

### `product_attributes`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `product_id` | `integer` | NOT NULL, FK → products(id) ON DELETE CASCADE |
| `name` | `varchar(50)` | NOT NULL (e.g., "Size", "Color") |
| `values` | `text[]` | NOT NULL (PostgreSQL array: e.g., `{'S','M','L','XL'}`) |
| `sort_order` | `integer` | NOT NULL, DEFAULT 0 |
| | | UNIQUE (product_id, name) |

### `product_variants`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `product_id` | `integer` | NOT NULL, FK → products(id) ON DELETE CASCADE |
| `sku` | `varchar(50)` | NOT NULL, UNIQUE |
| `attribute_values` | `jsonb` | NOT NULL (e.g., `{ "Size": "M", "Color": "Blue" }`) |
| `price` | `decimal(10,2)` | nullable (null = use base_price) |
| `stock_quantity` | `integer` | NOT NULL, DEFAULT 0 |
| `image_key` | `varchar(500)` | nullable (variant-specific image) |
| `is_active` | `boolean` | NOT NULL, DEFAULT true |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `carts`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | nullable, FK → users(id) ON DELETE CASCADE, UNIQUE |
| `session_id` | `varchar(100)` | nullable, UNIQUE |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `cart_items`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `cart_id` | `integer` | NOT NULL, FK → carts(id) ON DELETE CASCADE |
| `product_id` | `integer` | NOT NULL, FK → products(id) |
| `variant_id` | `integer` | nullable, FK → product_variants(id) |
| `quantity` | `integer` | NOT NULL, CHECK > 0 |
| `unit_price` | `decimal(10,2)` | NOT NULL |
| | | UNIQUE (cart_id, product_id, variant_id) |

### `orders`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `order_number` | `varchar(20)` | NOT NULL, UNIQUE |
| `buyer_id` | `integer` | NOT NULL, FK → users(id) |
| `stripe_session_id` | `varchar(200)` | nullable |
| `stripe_payment_intent_id` | `varchar(200)` | nullable |
| `transfer_group` | `varchar(100)` | nullable |
| `subtotal` | `decimal(10,2)` | NOT NULL |
| `shipping_total` | `decimal(10,2)` | NOT NULL, DEFAULT 0 |
| `platform_fee_total` | `decimal(10,2)` | NOT NULL, DEFAULT 0 |
| `total` | `decimal(10,2)` | NOT NULL |
| `shipping_address` | `jsonb` | NOT NULL |
| `payment_status` | `varchar(20)` | NOT NULL, DEFAULT 'pending', CHECK IN ('pending', 'paid', 'failed', 'refunded') |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `order_vendors` (per-vendor portion of order)
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `order_id` | `integer` | NOT NULL, FK → orders(id) ON DELETE CASCADE |
| `vendor_id` | `integer` | NOT NULL, FK → vendors(id) |
| `status` | `varchar(20)` | NOT NULL, DEFAULT 'pending', CHECK IN ('pending', 'processing', 'shipped', 'delivered', 'cancelled') |
| `subtotal` | `decimal(10,2)` | NOT NULL |
| `platform_fee` | `decimal(10,2)` | NOT NULL |
| `vendor_payout` | `decimal(10,2)` | NOT NULL |
| `tracking_number` | `varchar(100)` | nullable |
| `tracking_url` | `varchar(500)` | nullable |
| `shipped_at` | `timestamp` | nullable |
| `delivered_at` | `timestamp` | nullable |
| `notes` | `text` | nullable |
| | | UNIQUE (order_id, vendor_id) |

### `order_items`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `order_id` | `integer` | NOT NULL, FK → orders(id) ON DELETE CASCADE |
| `order_vendor_id` | `integer` | NOT NULL, FK → order_vendors(id) ON DELETE CASCADE |
| `product_id` | `integer` | NOT NULL, FK → products(id) |
| `variant_id` | `integer` | nullable, FK → product_variants(id) |
| `product_name` | `varchar(255)` | NOT NULL (snapshot) |
| `variant_label` | `varchar(200)` | nullable (e.g., "Size: M, Color: Blue") |
| `quantity` | `integer` | NOT NULL |
| `unit_price` | `decimal(10,2)` | NOT NULL |
| `line_total` | `decimal(10,2)` | NOT NULL |

### `reviews`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `product_id` | `integer` | NOT NULL, FK → products(id) ON DELETE CASCADE |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `order_item_id` | `integer` | nullable, FK → order_items(id) (verified purchase) |
| `rating` | `integer` | NOT NULL, CHECK BETWEEN 1 AND 5 |
| `title` | `varchar(200)` | nullable |
| `content` | `text` | nullable |
| `vendor_reply` | `text` | nullable |
| `vendor_replied_at` | `timestamp` | nullable |
| `is_verified_purchase` | `boolean` | NOT NULL, DEFAULT false |
| `is_approved` | `boolean` | NOT NULL, DEFAULT true |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| `updated_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | UNIQUE (product_id, user_id) |

### `wishlists`
| Column | Type | Constraints |
|---|---|---|
| `user_id` | `integer` | FK → users(id) ON DELETE CASCADE |
| `product_id` | `integer` | FK → products(id) ON DELETE CASCADE |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |
| | | PRIMARY KEY (user_id, product_id) |

### `addresses`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `user_id` | `integer` | NOT NULL, FK → users(id) ON DELETE CASCADE |
| `label` | `varchar(50)` | nullable |
| `full_name` | `varchar(200)` | NOT NULL |
| `street_line_1` | `varchar(255)` | NOT NULL |
| `street_line_2` | `varchar(255)` | nullable |
| `city` | `varchar(100)` | NOT NULL |
| `state` | `varchar(100)` | NOT NULL |
| `zip_code` | `varchar(20)` | NOT NULL |
| `country` | `varchar(100)` | NOT NULL, DEFAULT 'US' |
| `phone` | `varchar(30)` | nullable |
| `is_default` | `boolean` | NOT NULL, DEFAULT false |
| `created_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

### `shipping_methods`
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `name` | `varchar(100)` | NOT NULL |
| `description` | `varchar(255)` | nullable |
| `price` | `decimal(10,2)` | NOT NULL |
| `estimated_days_min` | `integer` | NOT NULL |
| `estimated_days_max` | `integer` | NOT NULL |
| `is_active` | `boolean` | NOT NULL, DEFAULT true |

### `webhook_events` (idempotency tracking)
| Column | Type | Constraints |
|---|---|---|
| `id` | `serial` | PRIMARY KEY |
| `event_id` | `varchar(200)` | NOT NULL, UNIQUE (Stripe event ID) |
| `type` | `varchar(100)` | NOT NULL |
| `processed_at` | `timestamp` | NOT NULL, DEFAULT NOW() |

## API Endpoints

### Public (Marketplace)
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/products` | Browse products (paginated, filter, search, sort) |
| `GET` | `/api/products/:slug` | Product detail with variants, images, reviews |
| `GET` | `/api/products/:id/reviews` | Product reviews |
| `GET` | `/api/categories` | Category tree |
| `GET` | `/api/categories/:slug/products` | Products by category |
| `GET` | `/api/vendors/:slug` | Vendor store page + products |
| `GET` | `/api/vendors` | Browse vendors |

### Buyer (authenticated)
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/cart` | Get cart with items |
| `POST` | `/api/cart/items` | Add item (body: `{ productId, variantId?, quantity }`) |
| `PUT` | `/api/cart/items/:id` | Update quantity |
| `DELETE` | `/api/cart/items/:id` | Remove item |
| `POST` | `/api/checkout` | Create Stripe Checkout Session → returns URL |
| `GET` | `/api/checkout/success` | Verify session on return from Stripe |
| `GET` | `/api/orders` | Order history |
| `GET` | `/api/orders/:id` | Order detail (with vendor portions) |
| `POST` | `/api/products/:id/reviews` | Submit review (verified purchase) |
| `PUT` | `/api/reviews/:id` | Update review |
| `DELETE` | `/api/reviews/:id` | Delete review |
| `GET` | `/api/wishlist` | Get wishlist |
| `POST` | `/api/wishlist/:productId` | Add to wishlist |
| `DELETE` | `/api/wishlist/:productId` | Remove from wishlist |
| `GET` | `/api/addresses` | List addresses |
| `POST` | `/api/addresses` | Create address |
| `PUT` | `/api/addresses/:id` | Update address |
| `DELETE` | `/api/addresses/:id` | Delete address |

### Vendor (authenticated, role=vendor)
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/vendor/profile` | Get own vendor profile |
| `PUT` | `/api/vendor/profile` | Update profile |
| `POST` | `/api/vendor/stripe/onboard` | Start Stripe Connect onboarding → returns URL |
| `GET` | `/api/vendor/stripe/status` | Check Stripe account status |
| `GET` | `/api/vendor/products` | List own products |
| `POST` | `/api/vendor/products` | Create product (with variants, images) |
| `PUT` | `/api/vendor/products/:id` | Update product |
| `DELETE` | `/api/vendor/products/:id` | Deactivate product |
| `POST` | `/api/vendor/products/:id/variants` | Add variant |
| `PUT` | `/api/vendor/variants/:id` | Update variant |
| `DELETE` | `/api/vendor/variants/:id` | Delete variant |
| `POST` | `/api/vendor/upload/presign` | Pre-signed upload URL |
| `GET` | `/api/vendor/orders` | Orders containing vendor's products |
| `GET` | `/api/vendor/orders/:orderVendorId` | Order detail for vendor's portion |
| `PUT` | `/api/vendor/orders/:orderVendorId/ship` | Mark shipped (add tracking) |
| `PUT` | `/api/vendor/orders/:orderVendorId/deliver` | Mark delivered |
| `POST` | `/api/vendor/reviews/:id/reply` | Reply to a review |
| `GET` | `/api/vendor/dashboard` | Sales stats, revenue, top products |
| `GET` | `/api/vendor/payouts` | Payout history (from Stripe) |

### Admin
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/admin/vendors` | List all vendors (pending, approved) |
| `PATCH` | `/api/admin/vendors/:id/approve` | Approve vendor |
| `PATCH` | `/api/admin/vendors/:id/reject` | Reject vendor |
| `PUT` | `/api/admin/vendors/:id/commission` | Set commission rate |
| `GET` | `/api/admin/orders` | All orders |
| `GET` | `/api/admin/products` | All products |
| `GET` | `/api/admin/reviews` | Moderate reviews |
| `PATCH` | `/api/admin/reviews/:id/approve` | Approve review |
| `PATCH` | `/api/admin/reviews/:id/reject` | Reject review |
| `GET` | `/api/admin/categories` | Manage categories |
| `POST` | `/api/admin/categories` | Create category |
| `PUT` | `/api/admin/categories/:id` | Update category |
| `DELETE` | `/api/admin/categories/:id` | Delete category |
| `GET` | `/api/admin/dashboard` | Platform stats (GMV, orders, commission revenue, user growth) |

### Webhooks
| Method | Path | Description |
|---|---|---|
| `POST` | `/api/webhooks/stripe` | Stripe webhook handler (raw body) |

## Product Variant Data Model

```typescript
// Example: A T-shirt with Size and Color variants

// product_attributes rows:
// { product_id: 1, name: "Size", values: ["S", "M", "L", "XL"] }
// { product_id: 1, name: "Color", values: ["Black", "White", "Navy"] }

// product_variants rows (one per combination):
// { product_id: 1, sku: "TSHIRT-BLK-S",  attribute_values: { Size: "S", Color: "Black" },  price: null,  stock: 10 }
// { product_id: 1, sku: "TSHIRT-BLK-M",  attribute_values: { Size: "M", Color: "Black" },  price: null,  stock: 15 }
// { product_id: 1, sku: "TSHIRT-WHT-S",  attribute_values: { Size: "S", Color: "White" },  price: 24.99, stock: 8 }
// ... etc.

// Frontend variant selector:
// 1. Show attribute dropdowns (Size: [S, M, L, XL], Color: [Black, White, Navy])
// 2. On selection, find matching variant by attribute_values
// 3. Display variant price (or base_price if null), stock, variant image
// 4. Gray out combinations that are out of stock
```

## Frontend Pages & Components

### Buyer Pages
- **`HomePage`** — Featured products, categories, top vendors
- **`ProductListPage`** — Grid + filters sidebar
- **`ProductDetailPage`** — Images, description, variant selector, reviews, add to cart
- **`VendorStorePage`** — Vendor profile + their products
- **`CartPage`** — Cart contents + checkout button
- **`CheckoutPage`** — Address selection + shipping + redirect to Stripe
- **`CheckoutSuccessPage`** — Order confirmation
- **`OrdersPage`** — Order history
- **`OrderDetailPage`** — Order detail with vendor-specific statuses
- **`WishlistPage`** — Saved products

### Vendor Pages
- **`VendorDashboardPage`** — Sales overview, charts
- **`VendorProductsPage`** — Product list + CRUD
- **`VendorProductEditorPage`** — Create/edit product + variants + images
- **`VendorOrdersPage`** — Orders to fulfill
- **`VendorOrderDetailPage`** — Order items + add tracking
- **`VendorSettingsPage`** — Store profile + Stripe connect status
- **`VendorPayoutsPage`** — Payout history

### Admin Pages
- **`AdminDashboardPage`** — Platform metrics
- **`AdminVendorsPage`** — Vendor approval
- **`AdminOrdersPage`** — All orders
- **`AdminReviewsPage`** — Review moderation
- **`AdminCategoriesPage`** — Category management

### Components
```
features/
├── products/
│   ├── components/
│   │   ├── ProductGrid.tsx           # Grid of ProductCards
│   │   ├── ProductCard.tsx           # Image, name, price, vendor, rating, wishlist btn
│   │   ├── ProductDetail.tsx         # Full product page layout
│   │   ├── ImageGallery.tsx          # Main image + thumbnails, zoom on hover
│   │   ├── VariantSelector.tsx       # Attribute dropdowns, price/stock update, gray out OOS
│   │   ├── ProductFilters.tsx        # Category tree, price slider, rating, vendor
│   │   ├── ProductSearch.tsx         # Search bar with auto-suggest
│   │   ├── PriceDisplay.tsx          # Current price + compare-at (strikethrough) + "X% off" badge
│   │   ├── StockBadge.tsx            # "In Stock" / "Low Stock" / "Out of Stock"
│   │   └── AddToCartButton.tsx       # Quantity + add (with variant validation)
│   └── hooks/
│       ├── useProducts.ts
│       └── useProduct.ts
├── cart/
│   ├── components/
│   │   ├── CartPage.tsx
│   │   ├── CartItem.tsx              # Image, name, variant label, price, quantity, remove
│   │   ├── CartSummary.tsx           # Subtotal, shipping estimate, total, checkout button
│   │   ├── QuantitySelector.tsx      # -/+ buttons with stock limit
│   │   └── EmptyCart.tsx
│   └── hooks/
│       └── useCart.ts
├── checkout/
│   ├── components/
│   │   ├── CheckoutForm.tsx          # Address selector, shipping method, proceed button
│   │   ├── AddressSelector.tsx       # Pick from saved addresses or add new
│   │   ├── ShippingMethodSelector.tsx
│   │   ├── OrderSummary.tsx          # Items grouped by vendor + totals
│   │   └── CheckoutSuccess.tsx       # Confirmation with order number
│   └── hooks/
│       └── useCheckout.ts
├── orders/
│   ├── components/
│   │   ├── OrderList.tsx
│   │   ├── OrderCard.tsx             # Order number, date, total, overall status
│   │   ├── OrderDetail.tsx           # Items grouped by vendor + per-vendor status + tracking
│   │   ├── VendorOrderSection.tsx    # Single vendor's portion: items, status, tracking link
│   │   ├── OrderStatusBadge.tsx
│   │   └── TrackingInfo.tsx          # Tracking number + carrier link
│   └── hooks/
│       └── useOrders.ts
├── reviews/
│   ├── components/
│   │   ├── ReviewList.tsx
│   │   ├── ReviewItem.tsx            # Rating, title, content, verified badge, vendor reply
│   │   ├── ReviewForm.tsx            # Star rating + title + content
│   │   ├── RatingSummary.tsx         # Average + distribution bars (5★: ████ 60%)
│   │   └── VendorReplyForm.tsx       # Vendor inline reply
│   └── hooks/
│       └── useReviews.ts
├── vendors/
│   ├── components/
│   │   ├── VendorCard.tsx            # Logo, name, product count, rating
│   │   ├── VendorStorefront.tsx      # Banner, logo, description, products
│   │   └── VendorBadge.tsx           # Inline vendor name link
│   └── hooks/
│       └── useVendor.ts
├── vendor-dashboard/
│   ├── components/
│   │   ├── VendorStats.tsx           # Total sales, orders, products, avg rating
│   │   ├── RevenueChart.tsx          # Revenue over time (Recharts)
│   │   ├── TopProductsTable.tsx      # Best sellers
│   │   ├── RecentOrders.tsx
│   │   ├── PayoutHistory.tsx         # Table: date, amount, status
│   │   └── StripeConnectStatus.tsx   # Onboarding status + link
│   └── hooks/
│       └── useVendorDashboard.ts
├── vendor-products/
│   ├── components/
│   │   ├── VendorProductTable.tsx    # Product list with stock, status
│   │   ├── ProductEditor.tsx         # Full product form
│   │   ├── VariantManager.tsx        # Define attributes → auto-generate variant combos
│   │   ├── VariantTable.tsx          # Table of variants: SKU, price, stock, image, active
│   │   ├── AttributeEditor.tsx      # Add/remove attributes, add/remove values
│   │   ├── ImageManager.tsx          # Upload, reorder, set primary, delete images
│   │   └── ProductStatusToggle.tsx   # Active/inactive
│   └── hooks/
│       ├── useVendorProducts.ts
│       └── useVariantManager.ts      # Generate variant combos from attributes
├── vendor-orders/
│   ├── components/
│   │   ├── VendorOrderList.tsx
│   │   ├── VendorOrderDetail.tsx     # Items + ship action
│   │   ├── ShipOrderModal.tsx        # Enter tracking number + carrier
│   │   └── OrderFulfillmentBadge.tsx
├── wishlist/
│   ├── components/
│   │   ├── WishlistGrid.tsx
│   │   ├── WishlistButton.tsx        # Heart icon (filled/outline)
│   └── hooks/
│       └── useWishlist.ts
├── admin/
│   ├── VendorApprovalTable.tsx
│   ├── ReviewModerationTable.tsx
│   ├── PlatformDashboard.tsx         # GMV, commission revenue, user/vendor growth
│   └── CategoryManager.tsx           # Tree editor for categories
```

## Key Implementation Notes

- **Stripe test mode**: Use `STRIPE_SECRET_KEY` starting with `sk_test_`. The Stripe CLI can be used to forward webhooks to localhost: `stripe listen --forward-to localhost:3001/api/webhooks/stripe`.
- **Order creation on webhook**: The order is NOT created when the customer clicks checkout. It's created in the `checkout.session.completed` webhook handler. This ensures we only create orders for successful payments. Use a Knex transaction: create order → create order_vendors → create order_items → deduct variant stock → clear cart → create transfers.
- **Variant stock deduction**: Must check stock availability BEFORE creating the Stripe session (return error if OOS). Then deduct again atomically in the webhook handler (double-check). Use `FOR UPDATE` row lock in the transaction.
- **Commission**: `platform_fee = vendor_subtotal * (vendor.commission_rate / 100)`. `vendor_payout = vendor_subtotal - platform_fee`. Stored on each `order_vendor` row.
- **Image upload**: Same pre-signed URL pattern as Project 18. Images uploaded to MinIO `product-images` bucket. On product save, store the object keys.

## Seed Data
- 10 users (5 buyers, 4 vendors, 1 admin)
- 4 approved vendors with store profiles
- 12 categories (3 levels: Electronics > Phones > Accessories)
- 40 products across vendors (15 with variants, 25 without)
- 100+ variant combinations
- Product images (placeholder MinIO keys)
- 20 orders in various statuses with order_vendor portions
- 30 reviews with some vendor replies
- Wishlists for buyers
- 3 shipping methods
- Mock Stripe IDs (placeholder strings)

---
---

# Appendix: NPM Dependencies Summary (Tier 2, Projects 16–20)

| Dependency | Project Introduced | Purpose |
|---|---|---|
| `ioredis` | 16 | Redis client |
| `connect-redis` | 16 | Redis session store for Express |
| `express-session` | 16 | Session management |
| `bullmq` | 17 | Job queues |
| `nodemailer` | 17 | Email sending |
| `minio` | 18 | S3-compatible storage client |
| `pdfkit` | 18 | PDF generation (certificates) |
| `socket.io` | 19 | WebSocket server |
| `socket.io-client` | 19 | WebSocket client (React) |
| `@socket.io/redis-adapter` | 19 | Redis adapter for Socket.io scaling |
| `stripe` | 20 | Stripe API (server) |
| `@stripe/stripe-js` | 20 | Stripe.js (client, for redirect) |
| `sharp` | 18+ | Image processing (thumbnails) — optional |
| `uuid` | 16+ | Generate unique IDs for file names, tokens |
