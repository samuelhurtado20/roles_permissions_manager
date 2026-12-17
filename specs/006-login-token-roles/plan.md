# Implementation Plan: Login Token Functionality

**Branch**: `006-login-token-roles` | **Date**: 2026-12-16 | **Spec**: specs/006-login-token-roles/spec.md

**Input**: Feature specification from `/specs/006-login-token-roles/spec.md`

## Summary

The feature adds login functionality: users authenticate with email/password to obtain a JWT access token that includes their role, project id, permissions, and email. The token is then usable against other protected endpoints for authorization. This builds on the existing default user/roles/permissions management from spec 005, reusing existing accounts, roles, and permissions data. The implementation follows the project's service-layer, Pydantic validation, Alembic migration, and RESTful route conventions.

## Technical Context

**Language/Version**: Python 3.11+

**Primary Dependencies**: FastAPI, python-jose (JWT HS256), passlib[bcrypt], SQLAlchemy 2.x, Alembic, Pydantic v2, pydantic-settings

**Storage**: PostgreSQL via SQLAlchemy 2.x ORM; connection string from `DATABASE_URL` in `.env` (e.g., `postgresql+psycopg2://postgres:postgres@db:5432/fastapi_db`)

**Testing**: pytest (project uses `.pytest_cache`; test files under `tests/`)

**Target Platform**: Docker Compose locally (defined in `docker-compose.yml`); uvicorn for development; gunicorn+uvicorn in production

**Project Type**: web-service / REST API (FastAPI backend with routers in `app/api/routes/`, service layer in `app/services/`, schemas in `app/schemas/`, models in `app/models/`)

**Performance Goals**: Under 2 seconds for authentication endpoint (SC-001); per FastAPI+PostgreSQL expectations

**Constraints**:
- **Service Layer Pattern** (constitution Principle I): Business logic MUST live in service classes under `app/services/` (e.g., `UserService`, `RoleService`, `PermissionService`). API route handlers in `app/api/routes/` MUST delegate all data access and business rules to a service instance and MUST not contain inline SQLAlchemy queries or OpenAI calls.
- **Model-Driven Database** (constitution Principle II): All persistent data MUST be defined as SQLAlchemy declarative models in `app/models/` inheriting from `app.db.session.Base`. Schema changes MUST be applied exclusively through Alembic migration files in `alembic/versions/`; direct `CREATE`/`ALTER` SQL against the running database is prohibited.
- **Schema Validation with Pydantic** (constitution Principle III): Every API request body and response MUST be validated by a Pydantic schema in `app/schemas/`. Route handlers MUST declare `response_model` on each endpoint and MUST not return raw SQLAlchemy model instances.
- **RESTful Route Conventions** (constitution Principle IV): API routers MUST live in `app/api/routes/` with a consistent resource prefix (e.g., `/users`, `/roles`, `/permissions`), standard CRUD operations (`POST`, `GET`, `GET /{id}`, `PUT /{id}`, `DELETE /{id}`), explicit `tags`, and standard HTTP status codes (`201` for create, `204` for delete, `404` for missing resources).
- **Environment-Based Configuration** (constitution Principle V): All runtime configuration MUST be loaded through `pydantic_settings.BaseSettings` in `app/core/config.py`, reading `.env` via `python-dotenv`, with documented defaults in code. Secrets (database credentials, API keys, `SECRET_KEY`) MUST NOT be hardcoded or committed.

**Scale/Scope**: Sample of 100 users for token validation coverage (from SC-002); from existing codebase structure with default admin user seeded at startup via `app/services/default_seed.py`.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Gates determined based on constitution file (v1.0.0, ratified 2026-10-15)**:

| Principle | Compliance Status | Rationale |
|-----------|------------------|-----------|
| I. Service Layer Pattern | ✅ Pass | Feature design delegates authentication/business logic to service pattern; no inline SQLAlchemy queries in route handlers |
| II. Model-Driven Database | ✅ Pass | Uses existing SQLAlchemy models (`app/models/user.py`, `app/models/role.py`, `app/models/permission.py`); schema changes via Alembic |
| III. Schema Validation with Pydantic | ✅ Pass | All request/response validated via existing Pydantic schemas (`app/schemas/user.py`, etc.); `response_model` declared on endpoints |
| IV. RESTful Route Conventions | ✅ Pass | Routes follow `app/api/routes/` convention with resource prefixes (`/users`, `/roles`, `/permissions`), standard CRUD, explicit tags, HTTP status codes |
| V. Environment-Based Configuration | ✅ Pass | Uses `pydantic_settings.BaseSettings` from `.env`; `SECRET_KEY` and `ACCESS_TOKEN_EXPIRE_MINUTES` from environment; no hardcoded secrets |

**No violations detected**; all gates pass. Re-check after Phase 1 design will re-verify compliance.

## Project Structure

### Documentation (this feature)

```text
specs/006-login-token-roles/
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
│   └── __init__.py
├── schemas/
│   ├── user.py
│   ├── role.py
│   ├── permission.py
│   └── __init__.py
├── services/
│   ├── user_service.py
│   ├── role_service.py
│   ├── permission_service.py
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
│       └── 0003_ubv_documents_rag_schema.py
└── tests/
    ├── __init__.py
    # contract/, integration/, unit/ test organization
```

**Structure Decision**: Single project structure (DEFAULT) — the repository is a FastAPI backend with all source under `app/`. No frontend/mobile separation detected.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |

---

**Phase 0: Outline & Research**

1. **Extract unknowns from Technical Context** above:
   - JWT token payload exact structure (fields and format for role, project_id, permissions, email)
   - Login endpoint design (URL path, request/response format)
   - Permissions format and representation in token and authorization
   - How role mapping works from UserService role_id to JWT token role claim

2. **Generate and dispatch research agents**: (handled below in research.md)

3. **Consolidate findings** in `research.md` using format:
   - Decision: [what was chosen]
   - Rationale: [why chosen]
   - Alternatives considered: [what else evaluated]

**Output**: research.md with all NEEDS CLARIFICATION resolved

**Phase 1: Design & Contracts**

**Prerequisites:** research.md complete

1. **Extract entities from feature spec** → `data-model.md`:
   - Entity name, fields, relationships from spec requirements (User: email, name, hashed_password, is_active, project_id, role_id, role; Role: name, description; Permission: name, description)
   - Validation rules from requirements (FR-001..FR-007)
   - State transitions if applicable

2. **Define interface contracts** (if project has external interfaces) → `/contracts/`:
   - The project exposes a REST API via FastAPI routers; the login endpoint and token introspection are the new interfaces
   - Document contract format: POST /login with {email, password} → 200 {access_token, token_type}; GET protected endpoints with Authorization: Bearer <token> → user data
   - Skip if project is purely internal — but this feature adds new endpoints, so contracts are relevant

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

- [x] Plan workflow executed and design artifacts generated
- [x] Extension hooks dispatched or skipped according to the rules in Mandatory Post-Execution Hooks above (.specify/extensions.yml does not exist)
- [x] Completion reported to user with branch, plan path, and generated artifacts