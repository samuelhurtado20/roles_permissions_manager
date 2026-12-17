# Research: Default User, Roles y Permisos

## Decisions

### Decision 1: Default user initialization via FastAPI lifespan event

**Decision**: Seed default data (admin user + 3 roles + permission assignments) during FastAPI application startup using the lifespan context manager in `app/main.py`.

**Rationale**: 
- The codebase currently has no startup/lifespan events (verified via grep for `startup|on_event|lifespan`).
- FastAPI's lifespan context manager is the standard pattern for initialization logic.
- The initialization must run after database tables are created (via Alembic `upgrade head`) and before requests are served.
- Using lifespan avoids creating a separate CLI command that developers must remember to run.
- The seed logic will be idempotent: check if user/roles already exist before creating, making it safe for restarts and container recreations.

**Alternatives considered**:
- **CLI seed command**: Requires manual execution after `alembic upgrade head`, easy to forget. Less suitable for default data that must exist for immediate testing.
- **Separate init script**: Extra file to maintain, not integrated with application lifecycle.
- **Database migration seeding**: Embedding data in Alembic migrations mixes schema and data changes; harder to reason about and not recommended for application-level defaults.

---

### Decision 2: Permission mapping for each role (based on existing API endpoints)

**Decision**: Assign permissions to roles based on the existing API routes and service-layer patterns:

| Role | Permissions (by category) |
|------|--------------------------|
| `admin` | All CRUD operations on users, roles, permissions, documents, chat | Full access to all endpoints |
| `student` | Create own user profile, read own data, list documents and chat | Read-only system data; no deletion/configuration |
| `reader` | List users, list documents, list chat records | Read-only only; no create/update/delete |

**Rationale**:
- The spec requires roles "determinados basado en funcionalidades existentes" (determined based on existing functionality).
- Existing routes: `/users`, `/roles`, `/permissions`, `/chat`, `/documents` — each supports standard CRUD operations.
- `admin`: Must be able to manage all resources (create users, roles, permissions; ingest/delete documents; full chat).
- `student`: Institutional students need to read course materials and their own chat history, plus basic self-service (create own profile). They should not modify other users or system configuration.
- `reader`: Pure read-only access for auditors or advisors who need to consult data without modifying anything.

**Alternatives considered**:
- **Granular per-endpoint permissions**: Would require new permission names per endpoint (e.g., `users:create`, `users:read`, `documents:delete`). More flexible but adds complexity; existing `Permission` model supports category-based permissions, so we'll start with category-level mapping.
- **Single "all-permissions" vs "no-permissions" roles**: Too coarse-grained; wouldn't support the distinction between `student` and `reader` that the spec explicitly requires.

---

### Decision 3: Environment variable for default admin password

**Decision**: Read the default admin user's password from a new environment variable `DEFAULT_ADMIN_PASSWORD` with a secure default, documented in `.env.example`. Never hardcode the password.

**Rationale**:
- Constitution Principle V: "Secrets (database credentials, API keys, SECRET_KEY) MUST NOT be hardcoded or committed."
- Config pattern: `app/core/config.py` uses `pydantic_settings.BaseSettings` reading `.env` via `python-dotenv`, with documented defaults in code.
- The spec's FR-001 explicitly states: "La contraseña debe ser configurable mediante variable de entorno o archivo de configuración (no hardcodeada)."

**Alternatives considered**:
- **Hardcoded password in code**: Violates constitution Principle V. Rejected.
- **Random password generated on startup**: Would change on every restart, making the default user unusable for persistent testing. Rejected.
- **New config field vs runtime env read**: Adding `DEFAULT_ADMIN_PASSWORD` to `Settings` class follows existing pattern. Alternative would be reading directly from `os.environ` outside the settings class; rejected because it bypasses the documented pydantic-settings pattern.

**Environment variable additions** (to `.env` and `.env.example`):
- `DEFAULT_ADMIN_PASSWORD=Samuel123.` (developer-local default; production must override)
- `DEFAULT_ADMIN_EMAIL=samuelhurtado20@gmail.com` (configurable email)
- `DEFAULT_ADMIN_NAME=samuel hurtado` (configurable name)

---

### Decision 4: Initialization idempotency pattern

**Decision**: The seed function checks for existing roles/users before creating them:

1. Check if each role (`admin`, `student`, `reader`) exists by name → create if missing
2. Check if admin user exists by email → create if missing, assigning `admin` role
3. Check if each permission exists by name → create if missing
4. Assign role↔permission mappings via `role_permissions` association table

**Rationale**:
- Safe for application restarts, container recreations, and multiple deployments.
- Aligns with existing service patterns (each `Service.create` already checks for existing entries before inserting).
- No Alembic migration changes needed since existing tables already support this data.

**Alternatives considered**:
- **Unconditional creation with try/except**: Would produce noise on every restart and require error handling for unique constraint violations. Rejected in favor of explicit existence checks.

---

### Decision 5: Permission category names

**Decision**: Use existing-style permission names based on resource + action pattern:
- `users:create`, `users:read`, `users:update`, `users:delete`
- `roles:create`, `roles:read`, `roles:update`, `roles:delete`
- `permissions:create`, `permissions:read`, `permissions:update`, `permissions:delete`
- `documents:create`, `documents:read`, `documents:update`, `documents:delete`
- `chat:create`, `chat:read`, `chat:update`, `chat:delete`
- `admin:all` (catch-all for admin)

**Rationale**:
- Follows the existing `Permission` model schema which has `name` and `category` fields.
- Categories map to resources: `users`, `roles`, `permissions`, `documents`, `chat`, `admin`.
- Standard RBAC convention (`resource:action`) is widely understood and extensible.

**Alternatives considered**:
- **Category-only permissions** (e.g., `users`, `roles`): Too coarse-grained; couldn't distinguish read vs write within a resource.
- **Full endpoint-level permissions**: Over-engineering for v1; category-level mapping matches existing model structure.

---

## Integration Points

- **`app/main.py`**: Add lifespan event to call seed function after app creation.
- **`app/core/config.py`**: Add `DEFAULT_ADMIN_PASSWORD`, `DEFAULT_ADMIN_EMAIL`, `DEFAULT_ADMIN_NAME` fields to `Settings`.
- **`app/services/`**: Existing `UserService`, `RoleService`, `PermissionService` will be used by the seed logic (no new services needed).
- **`app/api/routes/`**: No new routes; existing routes enforce role-based access via the `role_id` foreign key on users.
- **`.env.example`**: Document new environment variables with placeholder/default values.
