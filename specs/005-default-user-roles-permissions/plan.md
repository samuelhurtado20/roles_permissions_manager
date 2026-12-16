# Implementation Plan: [FEATURE]

**Branch**: `[###-feature-name]` | **Date**: [DATE] | **Spec**: [link]

**Input**: Feature specification from `/specs/[###-feature-name]/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

[Extract from feature spec: primary requirement + technical approach from research]

## Technical Context

**Language/Version**: Python 3.11+ (per constitution technology stack)

**Primary Dependencies**: 
- FastAPI (web framework, per constitution)
- SQLAlchemy 2.x ORM (per constitution, with PostgreSQL + pgvector)
- pgvector extension (for vector embeddings, already in migrations)
- Pydantic v2 + pydantic-settings (validation/serialization, per constitution)
- python-jose (JWT, HS256 authentication, per constitution)
- passlib with bcrypt (password hashing, per constitution)
- OpenAI Python SDK (AI integration, per constitution)

**Storage**: PostgreSQL database with pgvector extension. Data model uses SQLAlchemy declarative models in `app/models/` with Alembic migrations in `alembic/versions/`. New tables/columns for user/role/permission management follow existing migration patterns.

**Testing**: pytest (standard for FastAPI project; existing test structure in repo). Existing tests cover chat, documents, and API endpoints.

**Target Platform**: Linux server / Docker Compose (per constitution). Local development with docker-compose. Containerized deployment with shared `./ubv_docs` mount between container and host.

**Project Type**: web-service (FastAPI backend API). Pure backend service; no frontend mobile components in scope for this feature.

**Performance Goals**: Role-based access control operations (user creation, role assignment, permission checks) should complete in under 200ms p95. Database queries for role/permission lookup should use indexed columns (existing pattern: `unique=True, index=True` on name columns). No performance-critical path beyond standard API latency.

**Constraints** (constitution gates):
- I. Service Layer Pattern: New business logic MUST live in service classes under `app/services/` (e.g., `UserService`, `RoleService`, `PermissionService`). API route handlers MUST delegate to service instances, no inline SQL or OpenAI calls in handlers.
- II. Model-Driven Database: All persistent data MUST be SQLAlchemy models in `app/models/`. Schema changes exclusively through Alembic migrations. No direct DDL SQL.
- III. Schema Validation: All API request/response bodies validated by Pydantic schemas in `app/schemas/`. `response_model` required on each endpoint; no raw SQLAlchemy model instances returned.
- IV. RESTful Routes: Routers in `app/api/routes/` with consistent prefixes (`/users`, `/roles`, `/permissions`). Standard CRUD with explicit tags and HTTP status codes (201 create, 204 delete, 404 missing).
- V. Env-Based Configuration: All runtime config via `pydantic_settings.BaseSettings` reading `.env`. No hardcoded secrets.

**Scale/Scope**: Institutional system with typical admin/student/reader role structure. User/role/permission management for internal system users. Expected volume: moderate (dozens of roles, hundreds of users), not massive concurrent scale. First implementation; can be extended later.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Gate I - Service Layer Pattern**: ✅ PASS. Feature adds default user/role initialization that will use existing service classes (`UserService`, `RoleService`, `PermissionService` in `app/services/`). No new route handlers with inline SQL; existing routes already delegate to services. Any new initialization code will be in a startup event or seed script that imports and uses these services.

**Gate II - Model-Driven Database with Alembic**: ✅ PASS. Existing SQLAlchemy models (`app/models/user.py`, `role.py`, `permission.py`) already have the correct structure (email unique, role_id FK, name unique, is_active, timestamps). No new model definitions needed; the feature adds initialization logic using existing models. Alembic migrations already in place (0001-0003); no new DDL required for this feature.

**Gate III - Schema Validation with Pydantic**: ✅ PASS. Existing Pydantic schemas (`app/schemas/user.py`, `role.py`, `permission.py`) already validate request/response bodies. Endpoints already declare `response_model`. The feature spec's FR-001 requires password hashing via bcrypt (existing pattern in `user_service.py`), which satisfies the "no raw SQLAlchemy model instances" rule.

**Gate IV - RESTful Route Conventions**: ✅ PASS. Feature does not add new API endpoints; it adds default data initialization. Existing routes under `/users`, `/roles`, `/permissions` already follow conventions (consistent prefixes, standard CRUD, explicit tags, HTTP status codes 201/204/404).

**Gate V - Environment-Based Configuration**: ✅ PASS. FR-001 of the spec explicitly requires the default user password to be configurable via environment variable/.env, not hardcoded. This aligns with constitution Principle V (`pydantic_settings.BaseSettings` reading `.env`, no hardcoded secrets`).

**Complexity Tracking**: No violations detected that require justification. All gates pass cleanly.

---

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)
<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., apps/admin, packages/something). The delivered plan must
  not include Option labels.
-->

```text
# [REMOVE IF UNUSED] Option 1: Single project (DEFAULT)
src/
├── models/
├── services/
├── cli/
└── lib/

tests/
├── contract/
├── integration/
└── unit/

# [REMOVE IF UNUSED] Option 2: Web application (when "frontend" + "backend" detected)
backend/
├── src/
│   ├── models/
│   ├── services/
│   └── api/
└── tests/

frontend/
├── src/
│   ├── components/
│   ├── pages/
│   └── services/
└── tests/

# [REMOVE IF UNUSED] Option 3: Mobile + API (when "iOS/Android" detected)
api/
└── [same as backend above]

ios/ or android/
└── [platform-specific structure: feature modules, UI flows, platform tests]
```

**Structure Decision**: [Document the selected structure and reference the real
directories captured above]

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|

No violations detected; all constitution gates pass cleanly.

## Plan Completion

| Phase | Status | Artifacts |
|-------|--------|-----------|
| Phase 0 - Research | Complete | research.md |
| Phase 1 - Design & Contracts | Complete | data-model.md, contracts/auth-rbac.md, quickstart.md |
| Phase 2 - Tasks | Pending | tasks.md (via /speckit-tasks, not created by /speckit-plan) |

All phases through Phase 1 are complete. Ready for /speckit-tasks to generate the implementation task list.
