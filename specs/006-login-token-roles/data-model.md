# Data Model: Login Token Functionality

**Feature**: Login Token Functionality (spec 006)  
**Related Spec**: specs/006-login-token-roles/spec.md  
**Generated**: 2026-12-16  
**Purpose**: Document the data entities, fields, relationships, and validation rules used by the login/token feature. Builds on existing data model from spec 005 (default user, roles, permissions management).

---

## Entities

### User
Represents an authenticated account in the system. Users are created via the default seed process (spec 005) or through the user management API.

**Fields**:
| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | Integer | Primary Key, Auto-increment | Unique identifier |
| email | String(255) | Unique, Not Null, Email format | Authentication identifier |
| name | String(255) | Not Null | Display name |
| hashed_password | String(255) | Not Null | Bcrypt-hashed password |
| is_active | Boolean | Default: True | Account active status |
| project_id | Integer | Foreign Key → projects.id, Nullable | Assigned project |
| role_id | Integer | Foreign Key → roles.id, Nullable | Assigned role |
| created_at | DateTime(timezone=True) | Server default: now() | Creation timestamp |

**Relationships**:
- `role`: Many-to-One → Role (via `role_id`)
- `project`: Many-to-One → Project (via `project_id`)
- `chat_records`: One-to-Many → ChatRecord (not used by this feature)

**Validation Rules** (from requirements FR-001, FR-002):
- Email must be valid format and unique
- Password must be provided at creation (min 8 chars, max 255) and is stored as bcrypt hash
- On authentication: system verifies bcrypt hash matches provided password
- User must have `is_active = True` to authenticate

---

### Role
Represents an access level with associated permissions.

**Fields**:
| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | Integer | Primary Key, Auto-increment | Unique identifier |
| name | String(50) | Unique, Not Null | Role name (e.g., "ADMIN", "student", "READER") |
| description | Text | Nullable | Human-readable description |

**Relationships**:
- `users`: One-to-Many → User (via `role_id`)
- `permissions`: Many-to-Many → Permission (via association table `role_permissions`)

**Validation Rules** (from requirements FR-003):
- Role name must be one of the system-defined roles
- Default roles seeded by spec 005: "ADMIN", "student", "READER"

---

### Permission
Represents a specific access right within the system.

**Fields**:
| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | Integer | Primary Key, Auto-increment | Unique identifier |
| name | String(100) | Unique, Not Null | Permission identifier (e.g., "read:documents", "write:metadata") |
| description | Text | Nullable | Human-readable description |

**Relationships**:
- `roles`: Many-to-Many → Role (via association table `role_permissions`)

**Validation Rules** (from requirements FR-005):
- Permissions are assigned to roles; users inherit permissions via their role
- Permission names follow pattern: `<action>:<resource>` (e.g., "read:documents")

---

### Project
Organizational unit that groups resources and assigns permissions.

**Fields**:
| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | Integer | Primary Key, Auto-increment | Unique identifier |
| name | String(255) | Unique, Not Null | Project name |
| description | Text | Nullable | Human-readable description |
| created_at | DateTime(timezone=True) | Server default: now() | Creation timestamp |

**Relationships**:
- `users`: One-to-Many → User (via `project_id`)

**Validation Rules** (from requirements FR-004):
- Project assignment is pre-existing and associated with each user
- Users without a project assignment have `project_id = NULL` (edge case per spec)

---

## Token Payload (JWT)

The JWT access token is a derived artifact, not a persisted entity. Its claims map to the above entities:

| Claim | Source | Type | Required | Description |
|-------|--------|------|----------|-------------|
| sub | User.id | String | Yes | Subject (user ID) |
| role | Role.name | String | Yes | User's role name |
| project_id | User.project_id | Integer | No | Assigned project ID (nullable) |
| permissions | Role.permissions | String | Yes | Comma-separated permission names |
| email | User.email | String | Yes | User's email address |
| exp | Settings.ACCESS_TOKEN_EXPIRE_MINUTES | Integer | Yes | Expiration timestamp |
| iat | Issued at time | Integer | Yes | Issued-at timestamp |
| jti | UUID | String | Yes | JWT ID for revocation tracking |

---

## Entity Relationships Summary

```
Project (1) ──< (N) User (N) >── (1) Role (N) >< (M) Permission
```

- A Project contains many Users
- A User belongs to one Project (nullable) and one Role (nullable)
- A Role is assigned to many Users
- A Role has many Permissions (many-to-many via role_permissions)
- A Permission can belong to many Roles

---

## State Transitions (Authentication Flow)

```
[Unauthenticated]
      │
      ▼ POST /api/auth/login {email, password}
      │
      ├──► [Invalid Credentials] ──► 401 Unauthorized
      │
      └──► [Valid Credentials] ──► [Token Issued]
                                      │
                                      ▼
                           [Authenticated with Token]
                                      │
                                      ▼
                           [Protected Endpoint Access]
                                      │
                                      ├──► [Valid Token + Authorized] ──► 200 OK + Data
                                      │
                                      └──► [Invalid/Expired Token] ──► 401 Unauthorized
```

**Key States**:
1. **Unauthenticated**: User has not provided credentials
2. **Token Issued**: User authenticated; JWT created with claims
3. **Authenticated with Token**: User presents token in `Authorization: Bearer <token>` header
4. **Protected Endpoint Access**: Token validated; role/permissions checked; data returned or 401

---

## Assumptions (from Spec)

- Users have existing accounts seeded by spec 005 or created via user management API
- Authentication uses email + password credentials
- Project assignments are pre-existing (seeded or assigned)
- Existing user accounts, roles, project assignments, and permissions data are reused
- Token refresh and revocation are out of scope for this feature
- No new database migrations required for this feature (uses existing schema from spec 005)

---

**Related Artifacts**:
- Contracts: `contracts/auth-api.md` — login endpoint and token usage contracts
- Quickstart: `quickstart.md` — validation scenarios and test commands