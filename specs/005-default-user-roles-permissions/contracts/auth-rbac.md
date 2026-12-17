# API Contract: Auth & RBAC

Feature: `005-default-user-roles-permissions` · Date: 2026-12-16 · Spec: [spec.md](../spec.md) · Data model: [data-model.md](../data-model.md)

This contract documents the authorization matrix for existing API endpoints under the three roles (`admin`, `student`, `reader`) and the initialization behavior for the default admin user.

## Authentication

- Mechanism: JWT (HS256) via Authorization: Bearer <token> header (existing app/utils/auth.py)
- Token creation: app.utils.auth.create_access_token(data: dict) - includes sub (user ID), role (role name), name, email, optional project_id
- Validation: app.utils.auth.get_current_user dependency extracts user from JWT and fetches/constructs a User with attached Role
- Role check: app.utils.auth.check_role(user, allowed_roles) returns True if user's role.name is in allowed_roles

## Roles

| Role | Description | Default Permissions |
|------|-------------|---------------------|
| admin | Administrador completo | All CRUD on all resources + admin:all |
| student | Estudiante con acceso limitado | Self-service user profile + read documents/chat |
| reader | Solo lectura | Read-only on all listable resources |

## Authorization Matrix

Existing endpoints and the required role for each operation:

### /users (tag: users)

| Method | Path | admin | student | reader | No Auth |
|--------|------|-------|--------|--------|---------|
| POST | /users/ | 201 | 403 | 403 | 401 |
| GET | /users/ | 200 | 200 (own) | 200 (list) | 401 |
| GET | /users/{user_id} | 200 | 200 (own) | 403 | 401 |
| PUT | /users/{user_id} | 200 | 200 (own) | 403 | 401 |
| DELETE | /users/{user_id} | 204 | 403 | 403 | 401 |

Note: student can only create/update their own profile. The existing endpoint allows any user to create a user; RBAC enforcement must be added in the service layer (or a dedicated /auth/register endpoint for self-registration). The default implementation will restrict POST /users/ to admin only; student self-service is out of scope for this feature.

### /roles (tag: roles)

| Method | Path | admin | student | reader | No Auth |
|--------|------|-------|--------|--------|---------|
| POST | /roles/ | 201 | 403 | 403 | 401 |
| GET | /roles/ | 200 | 403 | 200 | 401 |
| GET | /roles/{role_id} | 200 | 403 | 200 | 401 |
| GET | /roles/name/{role_name} | 200 | 403 | 200 | 401 |
| PUT | /roles/{role_id} | 200 | 403 | 403 | 401 |
| DELETE | /roles/{role_id} | 204 | 403 | 403 | 401 |

### /permissions (tag: permissions)

| Method | Path | admin | student | reader | No Auth |
|--------|------|-------|--------|--------|---------|
| POST | /permissions/ | 201 | 403 | 403 | 401 |
| GET | /permissions/ | 200 | 403 | 200 | 401 |
| GET | /permissions/{permission_id} | 200 | 403 | 200 | 401 |
| GET | /permissions/name/{permission_name} | 200 | 403 | 200 | 401 |
| PUT | /permissions/{permission_id} | 200 | 403 | 403 | 401 |
| DELETE | /permissions/{permission_id} | 204 | 403 | 403 | 401 |

### /chat (tag: chat)

| Method | Path | admin | student | reader | No Auth |
|--------|------|-------|--------|--------|---------|
| POST | /chat/ | 201 | 201 | 403 | 401 |
| GET | /chat/history | 200 | 200 | 200 | 401 |
| GET | /chat/history/{record_id} | 200 | 200 (own) | 403 | 401 |
| DELETE | /chat/{record_id} | 204 | 403 | 403 | 401 |

Note: student can create chat conversations and read their own history. reader can only read chat history (list).

### /documents (tag: documents)

| Method | Path | admin | student | reader | No Auth |
|--------|------|-------|--------|--------|---------|
| POST | /documents/process | 200 | 403 | 403 | 401 |
| GET | /documents/ | 200 | 200 | 200 | 401 |
| DELETE | /documents/{document_id} | 204 | 403 | 403 | 401 |

Note: student and reader can list documents; only admin can ingest or delete.

### /openai (tag: openai)

| Method | Path | admin | student | reader | No Auth |
|--------|------|-------|--------|--------|---------|
| POST | /openai/ | 200 | 200 | 403 | 401 |

Note: student can use OpenAI completions; reader cannot.

## Default Admin User Initialization

Trigger: FastAPI lifespan startup event (after database is available, before serving requests).

Behavior: Idempotent seed of default data:
1. Ensure roles exist: admin, student, reader (create if missing)
2. Ensure permissions exist (21 permissions listed in data-model.md)
3. Assign role-permission mappings per authorization matrix above
4. Ensure default admin user exists by email (DEFAULT_ADMIN_EMAIL env var)
   - If missing: create user with name (DEFAULT_ADMIN_NAME), bcrypt-hashed password (DEFAULT_ADMIN_PASSWORD), role=admin, is_active=true
   - If exists: do nothing (preserve existing)

Idempotency: Safe to run on every application restart, container recreate, or redeployment. No errors if data already exists.

Environment Variables (added to app/core/config.py and .env.example):
- DEFAULT_ADMIN_EMAIL: Default admin user email
- DEFAULT_ADMIN_NAME: Default admin user name
- DEFAULT_ADMIN_PASSWORD: Default admin password (bcrypt-hashed at startup)

Failure Modes:
- Database not ready: Log error, retry on next request (or fail startup if configured strict)
- Password not set in env: Log warning (production should enforce)
- Role/permission creation fails: Log error, continue (existing data preserved)

## Response Codes

| Code | Condition |
|------|-----------|
| 200 | Successful GET, PUT, POST (non-create) |
| 201 | Successful POST create |
| 204 | Successful DELETE |
| 401 | Missing or invalid JWT token |
| 403 | Valid token but role not authorized for the operation |
| 404 | Resource not found (user, role, permission, document, chat) |
| 500 | Server error (database unavailable, etc.) |

## Schemas (Constitution III)

All existing Pydantic schemas in app/schemas/ are used:
- UserCreate, UserOut
- RoleCreate, RoleOut
- PermissionCreate, PermissionOut

Route handlers declare response_model per endpoint. No raw SQLAlchemy models returned.

## Integration with Existing Code

- Service Layer (Constitution I): Existing UserService, RoleService, PermissionService in app/services/ used by seed logic and route handlers.
- Models (Constitution II): Existing SQLAlchemy models in app/models/ - no new models or migrations needed.
- Routes (Constitution IV): Existing routes in app/api/routes/ - RBAC enforcement added via check_role dependency.
- Config (Constitution V): New env vars added to app/core/config.py with .env documentation.