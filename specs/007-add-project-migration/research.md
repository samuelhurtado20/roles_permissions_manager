# Research: Add Project Infrastructure and Migration Design Decisions

**Feature**: Add Project Infrastructure and Migration (spec 007)  
**Related Spec**: specs/007-add-project-migration/spec.md  
**Generated**: 2026-12-16  
**Purpose**: Resolve all NEEDS CLARIFICATION items from the Technical Context in plan.md

---

## 1. Migration Strategy for project_id Column

**Decision**: Three-phase migration approach:
1. **Phase 1**: Add `project_id` column as nullable Integer with FK to `projects.id`
2. **Phase 2**: Create default project `project_ubv`, populate all existing records' `project_id` with its id
3. **Phase 3**: Alter `project_id` to non-nullable

**Rationale**:
- Cannot add non-nullable column to existing tables with data without providing a default value; phased approach avoids data loss
- Allows idempotent re-runs: Phase 1 skipped if column exists; Phase 2 skipped if records already have project_id; Phase 3 skipped if already non-nullable
- Matches FR-006 (migration idempotent) and FR-004 (all existing data assigned to project_ubv)

**Alternatives considered**:
- **Option A (chosen)**: Nullable → populate → non-nullable in phases. ✅ Selected for safety and idempotency.
- **Option B**: Add non-nullable column with default value in single migration. Rejected: some SQLAlchemy versions/databases may not support adding NOT NULL column with existing data; less explicit about data assignment step.
- **Option C**: Add nullable column only, leave as nullable permanently. Rejected: violates FR-003 (non-null project_id).

---

## 2. Role and Permission Project Scoping

**Decision**: Add `project_id` foreign key to both `roles` and `permissions` tables. Both `roles` and `permissions` belong to exactly one project. Users inherit project context through their role; documents and chat through their direct project_id.

**Rationale**:
- Matches FR-003: add project_id to users, roles, permissions, documents, and chat tables
- Consistent project scoping across all entities — every entity belongs to exactly one project
- Enables project-level isolation: a role "admin" in Project A is different from "admin" in Project B
- Permissions similarly project-scoped so different projects can have different permission sets

**Alternatives considered**:
- **Option A (chosen)**: project_id on roles and permissions tables. ✅ Selected for consistent project scoping.
- **Option B**: project_id only on users/documents/chat, leave roles/permissions unscoped. Rejected: inconsistent; roles/permissions in one project would leak to all projects; violates FR-003 which explicitly includes roles and permissions.
- **Option C**: Roles/permissions global (no project_id), filter by user's project only. Rejected: same inconsistency issues as Option B.

---

## 3. ProjectService Implementation Pattern

**Decision**: Create `ProjectService` in `app/services/project_service.py` following existing `UserService`/`RoleService` patterns:
- `__init__` creates `self.db: Session = SessionLocal()`
- `__del__` closes session
- `create()`, `get()`, `list()`, `update()`, `delete()` methods
- `get_by_name()` for looking up project_ubv by name

**Rationale**:
- Follows existing service-layer patterns already established in the codebase
- Consistent with Constitution Principle I (Service Layer Pattern)
- Service methods are independently testable without starting HTTP server

**Alternatives considered**:
- **Option A (chosen)**: Follow existing service patterns exactly. ✅ Selected for codebase consistency.
- **Option B**: Generic CRUD base class. Rejected: adds abstraction complexity not justified by single service; existing codebase doesn't use generic CRUD.
- **Option C**: Inline SQLAlchemy queries in route handlers. Rejected: violates Constitution Principle I.

---

## 4. Project Router Design

**Decision**: Create `app/api/routes/projects.py` with RESTful CRUD:
- `router = APIRouter(prefix="/projects", tags=["projects"])`
- `POST /` → create project (201)
- `GET /` → list projects
- `GET /{project_id}` → get project by id
- `PUT /{project_id}` → update project
- `DELETE /{project_id}` → delete project (204)

All endpoints depend on service layer, no `db_session` parameter.

**Rationale**:
- Matches Constitution Principle IV (RESTful Route Conventions): resource prefix `/projects`, standard CRUD, explicit tags, standard HTTP status codes
- Consistent with existing routers (`/users`, `/roles`, `/permissions`, etc.)

**Alternatives considered**:
- **Option A (chosen)**: Dedicated `/projects` router with full CRUD. ✅ Selected for RESTful conventions and consistency.
- **Option B**: Add project CRUD to existing `users.py` router. Rejected: violates single responsibility; projects are a distinct resource.
- **Option C**: No project router, manage projects only via migration/seed. Rejected: users need to manage projects through the API.

---

## 5. Project-Based Query Filtering Pattern

**Decision**: All GET list endpoints filter results by `user.project_id` extracted from `get_current_user` dependency. Pattern:
```python
service = UserService()
targets = service.list(skip=skip, limit=limit, project_id=current_user.project_id)
```

Service methods accept optional `project_id` parameter; when provided, add `.filter(Model.project_id == project_id)` to query.

**Rationale**:
- Matches FR-005: filter all entity queries by authenticated user's project_id
- Leverages existing `get_current_user` dependency from `app/utils/auth.py`
- Centralized in service layer per Constitution Principle I

**Alternatives considered**:
- **Option A (chosen)**: Filter in service layer via `project_id` parameter. ✅ Selected for service-layer pattern and testability.
- **Option B**: Filter in route handler inline. Rejected: violates Constitution Principle I (inline SQLAlchemy queries in handlers).
- **Option C**: Filter via database RLS (row-level security). Rejected: adds PostgreSQL complexity; not portable; harder to test.

---

## 6. Default Project_ubv Seeding Location

**Decision**: Default project_ubv created in the **Alembic migration** (via raw SQL insert after table creation), AND `default_seed.py` updated to ensure project_ubv exists on startup (idempotent via `ensure_projects` function). Migration handles schema + initial data; seed.py handles runtime idempotency.

**Rationale**:
- Migration creates the table AND inserts project_ubv so it exists immediately after migration
- `default_seed.py` ensures project_ubv exists on every app startup (idempotent check-then-create)
- Matches FR-004 (default project exists) and FR-006 (idempotent)

**Alternatives considered**:
- **Option A (chosen)**: Migration + seed.py both ensure project_ubv. ✅ Selected for resilience — migration for initial creation, seed.py for runtime safety.
- **Option B**: Only migration inserts project_ubv. Rejected: if migration already ran, seed.py doesn't recreate; runtime restarts won't ensure existence.
- **Option C**: Only seed.py inserts project_ubv. Rejected: schema migration doesn't include project data; migration alone is incomplete.

---

## 7. db_session Removal from Endpoints

**Decision**: Remove `db_session: Session = Depends(get_db)` parameter from ALL endpoint handlers. Routes instantiate service directly (e.g., `service = UserService()`) which manages its own session internally per existing service patterns.

**Rationale**:
- Matches FR-001: no `db_session` parameter in API route handlers
- Complies with Constitution Principle I (Service Layer Pattern)
- Existing services (`UserService`, `RoleService`, etc.) already manage their own sessions via `__init__`

**Alternatives considered**:
- **Option A (chosen)**: Remove db_session; service instantiates own session. ✅ Selected for constitution compliance and existing service pattern.
- **Option B**: Keep db_session but pass to service. Rejected: still violates Principle I (endpoint couples to session).
- **Option C**: Dependency injection via `Depends(get_service)`. Rejected: adds complexity; existing pattern instantiates service directly.

---

## Summary of Research Decisions

| Design Decision | Chosen Option | Key Rationale |
|----------------|---------------|---------------|
| Migration strategy | Nullable → populate → non-nullable | Safe, idempotent, no data loss |
| Role/Permission scoping | project_id on both tables | Consistent project isolation, matches FR-003 |
| ProjectService pattern | Follow existing service patterns | Constitution Principle I, codebase consistency |
| Project router | Dedicated `/projects` RESTful CRUD | Constitution Principle IV |
| Project filtering | Service layer via `project_id` parameter | Constitution Principle I |
| Default project seeding | Migration + default_seed.py | Idempotent and resilient |
| db_session removal | Remove entirely from handlers | FR-001, Constitution Principle I |

**All NEEDS CLARIFICATION items from Technical Context resolved.** No further research required for Phase 0.

---

**Phase 0 Complete**: research.md generated with all design decisions documented and justified. 

**Proceed to Phase 1**: Generate data-model.md, contracts/, quickstart.md.