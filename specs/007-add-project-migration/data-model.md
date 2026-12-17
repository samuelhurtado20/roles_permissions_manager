# Data Model: Add Project Infrastructure and Migration

**Feature**: Add Project Infrastructure and Migration (spec 007)  
**Related Spec**: specs/007-add-project-migration/spec.md  
**Generated**: 2026-12-16  
**Purpose**: Document the data entities, fields, relationships, and validation rules used by the project infrastructure and migration feature. Builds on existing data model from codebase and spec 005.

---

## Entity: Project

Represents an organizational unit that groups users, roles, permissions, documents, and chat records.

**Fields**:
| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | Integer | Primary Key, Auto-increment | Unique identifier |
| name | String(255) | Unique, Not Null, Index | Project name (e.g., "project_ubv") |
| description | Text | Nullable | Human-readable description |
| created_at | DateTime(timezone=True) | Server default: now() | Creation timestamp |

**Validation Rules** (from requirements FR-002):
- Name must be unique across all projects
- Name max 255 characters
- Automatically created at timestamp

---

## Entity: User

Represents an authenticated account in the system. **Extended from existing User model** (spec 005) to include project affiliation.

**Fields** (existing fields preserved, new field added):
| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | Integer | Primary Key, Auto-increment | Unique identifier |
| email | String(255) | Unique, Not Null, Email format | Authentication identifier |
| name | String(255) | Not Null | Display name |
| hashed_password | String(255) | Not Null | Bcrypt-hashed password |
| is_active | Boolean | Default: True | Account active status |
| **project_id** | **Integer** | **Foreign Key → projects.id, Not Null** | **Assigned project** |
| role_id | Integer | Foreign Key → roles.id, Nullable | Assigned role |
| created_at | DateTime(timezone=True) | Server default: now() | Creation timestamp |

**Relationships**:
- `role`: Many-to-One → Role (via `role_id`)
- `project`: Many-to-One → Project (via `project_id`)
- `chat_records`: One-to-Many → ChatRecord

**Validation Rules** (from requirements FR-003, FR-005):
- project_id must reference an existing project
- On user creation, project_id defaults to project_ubv id
- User must have is_active = True to be authenticated
- Role must exist; if null, user has no role assignment

---

## Entity: Role

Represents an access level with associated permissions. **Extended from existing Role model** (spec 005) to include project affiliation.

**Fields** (existing fields preserved, new field added):
| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | Integer | Primary Key, Auto-increment | Unique identifier |
| name | String(255) | Unique, Not Null | Role name (e.g., "admin", "student", "reader") |
| description | Text | Nullable | Human-readable description |
| **project_id** | **Integer** | **Foreign Key → projects.id, Not Null** | **Assigned project** |
| is_active | Boolean | Default: True | Role active status |
| created_at | DateTime(timezone=True) | Server default: now() | Creation timestamp |

**Relationships**:
- `users`: One-to-Many → User (via `project_id` and `role_id`)
- `permissions`: Many-to-Many → Permission (via association table `role_permissions`)

**Validation Rules** (from requirements FR-003):
- Role name must be one of the system-defined roles
- project_id must reference an existing project
- Default roles seeded: "admin", "student", "reader" — all assigned to project_ubv

---

## Entity: Permission

Represents a specific access right within the system. **Extended from existing Permission model** (codebase) to include project affiliation.

**Fields** (existing fields preserved, new field added):
| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | Integer | Primary Key, Auto-increment | Unique identifier |
| name | String(255) | Unique, Not Null | Permission identifier (e.g., "users:read") |
| description | Text | Nullable | Human-readable description |
| **project_id** | **Integer** | **Foreign Key → projects.id, Not Null** | **Assigned project** |
| category | String(255) | Not Null (index) | Permission category (e.g., "users", "documents", "chat") |
| is_active | Boolean | Default: True | Permission active status |
| created_at | DateTime(timezone=True) | Server default: now() | Creation timestamp |

**Relationships**:
- `roles`: Many-to-Many → Role (via association table `role_permissions`)

**Validation Rules** (from requirements FR-003, FR-005):
- Permission name must be unique across all permissions
- project_id must reference an existing project
- Permission names follow pattern: `<action>:<resource>` (e.g., "users:read", "documents:create")
- Category follows format: `<resource>` (e.g., "users", "documents", "chat", "admin", "chat")

---

## Entity: Document

Represents a RAG document in the system. **Extended from existing Document model** (codebase) to include project affiliation.

**Fields** (existing fields preserved, new field added):
| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | Integer | Primary Key, Auto-increment | Unique identifier |
| name | String(255) | Not Null | Document display name |
| path | String(1024) | Not Null | File system path or S3 URI |
| **project_id** | **Integer** | **Foreign Key → projects.id, Not Null** | **Assigned project** |
| user_id | Integer | Foreign Key → users.id, Nullable | Owner/creator user |
| **is_processed** | **Boolean** | **Default: False** | **Ingestion status** |
| created_at | DateTime(timezone=True) | Server default: now() | Creation timestamp |
| updated_at | DateTime(timezone=True) | Server default: now(), onupdate | Last update |

**Relationships**:
- `user`: Many-to-One → User (via `user_id`)
- `project`: Many-to-One → Project (via `project_id`)

**Validation Rules** (from requirements FR-003, FR-005):
- Document must have a non-null project_id
- Documents without project assignment are rejected at creation
- `is_processed` tracks whether RAG ingestion pipeline has processed the document

---

## Entity: Chat

Represents a chat record/message in the system. **Extended from existing Chat model** (codebase) to include project affiliation.

**Fields** (existing fields preserved, new field added):
| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | Integer | Primary Key, Auto-increment | Unique identifier |
| content | Text | Not Null | Chat message content |
| user_id | Integer | Foreign Key → users.id, Nullable | Author user |
| **project_id** | **Integer** | **Foreign Key → projects.id, Not Null** | **Assigned project** |
| **role_name** | **String(100)** | **Nullable** | **Speaker role** (e.g., "user", "assistant", "system") |
| created_at | DateTime(timezone=True) | Server default: now() | Creation timestamp |

**Relationships**:
- `user`: Many-to-One → User (via `user_id`)
- `project`: Many-to-One → Project (via `project_id`)

**Validation Rules** (from requirements FR-003, FR-005):
- Chat must have a non-null project_id
- Chat records without project assignment are rejected at creation
- `role_name` indicates speaker identity for multi-user chat scenarios

---

## Entity Relationships Summary

```
Project (1) ──< (N) User (N) >── (1) Role (N) >< (M) Permission
                     │
                     └── (N) Document (N)
                     └── (N) Chat
```

- A Project contains many Users, Roles, Permissions, Documents, and Chat records
- A User belongs to one Project and one Role (nullable)
- A Role belongs to one Project and has many Permissions (many-to-many)
- A Permission belongs to many Roles (many-to-many)
- A Document belongs to one Project and one User (nullable)
- A Chat record belongs to one Project and one User (nullable)

---

## Entity Changes Summary (from existing codebase)

### Project (NEW table)
- Entirely new entity for this feature
- Core of the project infrastructure

### User (MODIFIED)
- **Added**: `project_id` → Integer, Foreign Key → projects.id, Not Null
- **Change**: Every user must belong to a project

### Role (MODIFIED)
- **Added**: `project_id` → Integer, Foreign Key → projects.id, Not Null
- **Change**: Every role belongs to a project

### Permission (MODIFIED)
- **Added**: `project_id` → Integer, Foreign Key → projects.id, Not Null
- **Added**: `category` → String(255), Not Null, Index
- **Change**: Every permission belongs to a project with categorization

### Document (MODIFIED)
- **Added**: `project_id` → Integer, Foreign Key → projects.id, Not Null
- **Added**: `is_processed` → Boolean, Default: False
- **Change**: Every document belongs to a project; tracks ingestion status

### Chat (MODIFIED)
- **Added**: `project_id` → Integer, Foreign Key → projects.id, Not Null
- **Added**: `role_name` → String(100), Nullable
- **Change**: Every chat record belongs to a project; role tracking enabled

---

## Token Payload Extensions (JWT)

The JWT access token from spec 006 (login feature) will include additional claims reflecting project context:

| Claim | Source | Type | Required | Description |
|-------|--------|------|----------|-------------|
| `project_id` | User.project_id | Integer | Yes | User's assigned project ID |
| `project_name` | Project.name | String | Yes | Project name (e.g., "project_ubv") |
| `project_role` | User.role.name + Role.project_id | String | Yes | Role name scoped to project |

**Rationale**:
- Extends JWT token from spec 006 to include project context
- Enables downstream protected endpoints to know which project the user belongs to without additional DB queries
- Consistent with FR-005 (filter by authenticated user's project_id)
- Claims format consistent with existing token structure in `app/utils/auth.py`

---

## Migration State Transitions

### Pre-Migration State
- Tables: users, roles, permissions, documents, chat_records (no project_id columns)
- No projects table
- No project-level data isolation

### Post-Migration State (Phase 1-3 complete)
- New table: `projects`
- Modified tables: users, roles, permissions, documents, chat_records (all have `project_id` FK → projects.id)
- Default project `project_ubv` inserted with all existing data assigned to it
- All queries filter by user's project_id

### Idempotent Re-run State
- Migration checks: if `projects` table exists and has `project_ubv`, skip; if columns exist, skip; if data already assigned, skip
- Migration is truly idempotent: re-running produces same state

---

## Validation Rules Summary

| Requirement | Validation |
|-------------|-----------|
| FR-001 | No `db_session` parameter in endpoint handlers |
| FR-002 | Projects table: id, name (unique), description, created_at |
| FR-003 | project_id FK on users/roles/permissions/documents/chat; Not Null |
| FR-004 | Default project project_ubv exists and has all existing data |
| FR-005 | All entity queries filtered by user's project_id |
| FR-006 | Migration idempotent — re-run safe |
| FR-007 | Backward compatibility maintained during transition |

---

**Related Artifacts**:
- Plan: `plan.md` — implementation plan, technical context, constitution check
- Research: `research.md` — design decisions and rationale
- Contracts: `contracts/` — API contracts and validation scenarios
- Quickstart: `quickstart.md` — runnable validation scenarios and test commands
- Tasks: `tasks.md` — phase-by-phase task breakdown with file paths