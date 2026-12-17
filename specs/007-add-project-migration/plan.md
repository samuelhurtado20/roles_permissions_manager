# Implementation Plan: Add Project Infrastructure and Migration

**Branch**: `007-add-project-migration` | **Date**: 2026-12-16 | **Spec**: specs/007-add-project-migration/spec.md

**Input**: Feature specification from `/specs/007-add-project-migration/spec.md`

## Summary

This feature adds multi-project infrastructure to the FastAPI backend: a new projects table, project_id foreign keys on all core entities (users, roles, permissions, documents, chat), a default project_ubv project with all existing data assigned to it, and an Alembic migration to apply these changes. It also removes `db_session` parameters from endpoint handlers to comply with Constitution Principle I (Service Layer Pattern). The implementation uses existing patterns: SQLAlchemy models in `app/models/`, service layer in `app/services/`, Pydantic schemas in `app/schemas/`, RESTful routes in `app/api/routes/`, and Alembic migrations.

## Technical Context

**Language/Version**: Python 3.11+

**Primary Dependencies**: FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2, pydantic-settings, python-jose (JWT HS256), passlib[bcrypt], pgvector, OpenAI Python SDK

**Storage**: PostgreSQL via SQLAlchemy 2.x ORM; connection string from `DATABASE_URL` in `.env` (e.g., `postgresql+psycopg2://postgres:postgres@db:5432/fastapi_db`); pgvector extension for embeddings

**Testing**: pytest (project uses `.pytest_cache`; test files under `tests/`)

**Target Platform**: Docker Compose locally (defined in `docker-compose.yml`); uvicorn for development; gunicorn+uvicorn in production

**Project Type**: web-service / REST API (FastAPI backend with routers in `app/api/routes/`, service layer in `app/services/`, schemas in `app/schemas/`, models in `app/models/`)

**Performance Goals**: Per FastAPI+PostgreSQL expectations; migration should complete in under 30 seconds for typical dataset

**Constraints**:
- **Service Layer Pattern** (constitution Principle I): Business logic MUST live in service classes under `app/services/` (e.g., `UserService`, `RoleService`, `PermissionService`, `ProjectService`). API route handlers in `app/api/routes/` MUST delegate all data access and business rules to a service instance and MUST not contain inline SQLAlchemy queries or OpenAI calls. **Must remove `db_session` parameter from all endpoint handlers.**
- **Model-Driven Database** (constitution Principle II): All persistent data MUST be defined as SQLAlchemy declarative models in `app/models/` inheriting from `app.db.session.Base`. Schema changes MUST be applied exclusively through Alembic migration files in `alembic/versions/`; direct `CREATE`/`ALTER` SQL against the running database is prohibited.
- **Schema Validation with Pydantic** (constitution Principle III): Every API request body and response MUST be validated by a Pydantic schema in `app/schemas/`. Route handlers MUST declare `response_model` on each endpoint and MUST not return raw SQLAlchemy model instances.
- **RESTful Route Conventions** (constitution Principle IV): API routers MUST live in `app/api/routes/` with a consistent resource prefix (e.g., `/users`, `/roles`, `/permissions`, `/projects`, `/documents`, `/chat`), standard CRUD operations (`POST`, `GET`, `GET /{id}`, `PUT /{id}`, `DELETE /{id}`), explicit `tags`, and standard HTTP status codes (`201` for create, `204` for delete, `404` for missing resources).
- **Environment-Based Configuration** (constitution Principle V): All runtime configuration MUST be loaded through `pydantic_settings.BaseSettings` in `app/core/config.py`, reading `.env` via `python-dotenv`, with documented defaults in code. Secrets (database credentials, API keys, `SECRET_KEY`) MUST NOT be hardcoded or committed.

**Scale/Scope**: 
- 6 core entities affected: Project, User, Role, Permission, Document, Chat
- 1 new table: projects
- 5 existing tables modified: users, roles, permissions, documents, chat_records
- 1 default project: project_ubv
- All existing data assigned to project_ubv

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Gates determined based on constitution file (v1.0.0, ratified 2026-10-15)**:

| Principle | Compliance Status | Rationale |
|-----------|------------------|-----------|
| I. Service Layer Pattern | ⚠️ **Violation** | Current endpoints accept `db_session` parameter directly; must refactor to remove and delegate to service layer. This feature explicitly fixes this violation. |
| II. Model-Driven Database | ✅ Pass | Uses SQLAlchemy models in `app/models/`; schema changes via Alembic migration (this feature creates the migration). |
| III. Schema Validation with Pydantic | ✅ Pass | Request/response validated via Pydantic schemas in `app/schemas/`; `response_model` declared on endpoints. |
| IV. RESTful Route Conventions | ✅ Pass | Routes follow `app/api/routes/` convention with resource prefixes, standard CRUD, explicit tags, HTTP status codes. |
| V. Environment-Based Configuration | ✅ Pass | Uses `pydantic_settings.BaseSettings` from `.env`; `SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `DATABASE_URL` from environment. |

**Justification for Principle I violation**: The current codebase has endpoints accepting `db_session: Session = Depends(get_db)` directly in route handlers (violating Principle I). This feature **explicitly addresses and fixes** this violation by removing `db_session` from endpoint signatures and ensuring all data access goes through service layer. No alternative rejected — this is a mandatory compliance fix.

**All gates pass after this feature's implementation** (the violation is the target of this feature's fix).

## Project Structure

### Documentation (this feature)

```text
specs/007-add-project-migration/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
└── tasks.md             # Phase 2 output (/speckit-tasks command)
```

### Source Code (repository root)

```text
# Single project (DEFAULT)
app/
├── api/
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── users.py
│   │   ├── roles.py
│   │   ├── permissions.py
│   │   ├── projects.py
│   │   ├── chat.py
│   │   └── documents.py
│   └── __init__.py
├── core/
│   ├── config.py
│   └── __init__.py
├── db/
│   ├── session.py
│   └── __init__.py
├── models/
│   ├── user.py
│   ├── role.py
│   ├── permission.py
│   ├── project.py
│   ├── document.py
│   ├── chat.py
│   └── __init__.py
├── schemas/
│   ├── user.py
│   ├── role.py
│   ├── permission.py
│   ├── project.py
│   ├── document.py
│   ├── chat.py
│   └── __init__.py
├── services/
│   ├── user_service.py
│   ├── role_service.py
│   ├── permission_service.py
│   ├── project_service.py
│   ├── chat_service.py
│   ├── document_service.py
│   ├── default_seed.py
│   └── __init__.py
├── utils/
│   ├── auth.py
│   ├── errors.py
│   ├── logger.py
│   ├── metrics.py
│   └── __init__.py
├── main.py
├── alembic/
│   ├── env.py
│   └── versions/
│       ├── 0001_initial_schema.py
│       ├── 0002_semantic_cache_chat_schema.py
│       ├── 0003_ubv_documents_rag_schema.py
│       └── 0004_add_project_infrastructure.py  # NEW
└── tests/
    ├── __init__.py
```

**Structure Decision**: Single project structure (DEFAULT) — the repository is a FastAPI backend with all source under `app/`. No frontend/mobile separation detected.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Principle I: Service Layer Pattern | Current endpoints accept `db_session` parameter; must refactor to remove and delegate to service layer | This is a mandatory compliance fix — the violation is the target of this feature. No alternative rejected. |

---

**Phase 0: Outline & Research**

1. **Extract unknowns from Technical Context** above:
   - Migration strategy: add nullable project_id column → populate with default project id → alter to non-nullable
   - How to handle project_id on Role and Permission (currently not project-scoped) — decision: add project_id to both, enforce project-level isolation
   - ProjectService implementation pattern: follow existing service patterns (UserService, RoleService)
   - Project router design: RESTful CRUD at `/projects`
   - How to filter queries by user's project in all endpoints — pattern: use `get_current_user` dependency and filter by `user.project_id`
   - Default project_ubv seeding: should it be in migration or default_seed.py? Decision: migration for schema, default_seed for idempotent creation

2. **Generate and dispatch research agents**: (handled below in research.md)

3. **Consolidate findings** in `research.md` using format:
   - Decision: [what was chosen]
   - Rationale: [why chosen]
   - Alternatives considered: [what else evaluated]

**Output**: research.md with all NEEDS CLARIFICATION resolved

**Phase 1: Design & Contracts**

**Prerequisites:** research.md complete

1. **Extract entities from feature spec** → `data-model.md`:
   - Entity name, fields, relationships from spec requirements (Project, User, Role, Permission, Document, Chat with project_id)
   - Validation rules from requirements (FR-001..FR-007)
   - State transitions if applicable

2. **Define interface contracts** (if project has external interfaces) → `/contracts/`:
   - The project exposes a REST API via FastAPI routers; new interfaces include `/projects` CRUD and project-scoped filtering on all existing endpoints
   - Document contract format: GET /projects/, POST /projects/, GET /projects/{id}, PUT /projects/{id}, DELETE /projects/{id}; all existing list endpoints filtered by project_id
   - Skip if project is purely internal — but this feature adds new endpoints and changes existing behavior, so contracts are relevant

3. **Create quickstart validation guide** → `quickstart.md`:
   - Document runnable validation scenarios that prove the feature works end-to-end
   - Include prerequisites, setup commands, test/run commands, and expected outcomes
   - Use links or references to contracts and data model details instead of duplicating them
   - Keep this artifact as a validation/run guide; implementation details belong in `tasks.md` and the implementation phase

**Output**: data-model.md, /contracts/*, quickstart.md

## Key rules

- Use absolute paths for filesystem operations; use project-relative paths for references in documentation
- ERROR on gate failures or unresolved clarifications

## Done When

- [ ] Plan workflow executed and design artifacts generated
- [ ] Extension hooks dispatched or skipped according to the rules in Mandatory Post-Execution Hooks above
- [ ] Completion reported to user with branch, plan path, and generated artifacts