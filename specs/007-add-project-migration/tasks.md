---
description: "Task list for Add Project Infrastructure and Migration feature implementation"
---

# Tasks: Add Project Infrastructure and Migration

**Input**: Design documents from `/specs/007-add-project-migration/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Tests are OPTIONAL - only include them if explicitly requested in the feature specification.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4, US5)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/` at repository root
- Paths below follow plan.md structure: `app/` at repository root

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [ ] T001 Verify project structure per implementation plan in plan.md (app/api/routes/, app/services/, app/schemas/, app/models/ all exist)

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**CRITICAL**: No user story work can begin until this phase is complete

- [ ] T002 Create Project Pydantic schemas in app/schemas/project.py (fields: name: str min_length=1 max_length=255; description: str | None max_length=500; quote constraints verbatim from contracts/projects-api.md)
- [ ] T003 Create Project Service in app/services/project_service.py (CRUD operations; follow existing UserService pattern; manage session internally; project_id auto-default to project_ubv on user creation)
- [ ] T004 Create Project router in app/api/routes/projects.py (router = APIRouter(prefix="/projects", tags=["projects"]); POST/GET endpoints using Project schemas; route handler delegates to ProjectService)
- [ ] T005 Update app/main.py (import projects_router from app.api.routes.projects; app.include_router(projects_router))

**Checkpoint**: Foundation ready - user story implementation can now begin

## Phase 3: User Story 1 - Endpoints should not require db_session dependency (Priority: P1) 🏆 MVP

**Goal**: API endpoints no longer have db_session parameter in handler signature; session management handled by service layer.

**Independent Test**: Remove db_session from an endpoint handler and verify it still works via service dependency injection.

### Implementation for User Story 1

- [ ] T006 [US1] Remove db_session parameter from route handlers in app/api/routes/*.py (users.py, roles.py, permissions.py, documents.py, chat.py) - verify all handlers use AuthService/UserService/etc. instantiated within handler, not as parameter
- [ ] T007 [US1] Verify service layer manages session internally (app/services/*.py instantiate their own SessionLocal; check existing UserService, RoleService patterns)
- [ ] T008 [US1] Test new endpoint signatures via Python inspect (T007 test command); assert no db_session parameter in any handler

**Checkpoint**: At this point, User Story 1 should be fully functional - no endpoint handler accepts db_session; all data access goes through service layer.

## Phase 4: User Story 2 - Add projects table with default project project_ubv (Priority: P2)

**Goal**: A projects table is created with id, name (unique), description, created_at columns; default project project_ubv is inserted with all existing data assigned to it.

**Independent Test**: Verify the projects table exists in the database schema and contains at least the default project project_ubv after migration.

### Implementation for User Story 2

- [ ] T009 [US2] Create Alembic migration 0004_add_project_infrastructure.py (add projects table; add project_id FK to users/roles/permissions/documents/chat; populate default project_ubv and assign all existing data; make project_id non-nullable)
- [ ] T010 [US2] Apply migration via alembic upgrade head; verify projects table exists with project_ubv
- [ ] T011 [US2] Verify all tables now have project_id column; verify all existing records have project_id = project_ubv id

**Checkpoint**: At this point, User Story 2 should be fully functional - projects table exists, default project_ubv exists, all existing data assigned to it.

## Phase 5: User Story 3 - All entities belong to a project (Priority: P3)

**Goal**: Users, roles, permissions, documents, and chat records have a project_id foreign key. This enables project-level data isolation and filtering.

**Independent Test**: After migration, verify querying entities by project_id returns the correct filtered set.

### Implementation for User Story 3

- [ ] T012 [US3] Update User model in app/models/user.py (add project_id: Integer, Foreign Key → projects.id, Not Null; default to project_ubv id)
- [ ] T013 [US3] Update Role model in app/models/role.py (add project_id: Integer, Foreign Key → projects.id, Not Null)
- [ ] T014 [US3] Update Permission model in app/models/permission.py (add project_id: Integer, Foreign Key → projects.id, Not Null; add category: String(255), Not Null)
- [ ] T015 [US3] Update Document model in app/models/document.py (add project_id: Integer, Foreign Key → projects.id, Not Null)
- [ ] T016 [US3] Update Chat model in app/models/chat.py (add project_id: Integer, Foreign Key → projects.id, Not Null)

**Checkpoint**: At this point, User Story 3 should be fully functional - all entities have project_id foreign key.

## Phase 6: User Story 4 - Filtering by logged-in user's project (Priority: P4)

**Goal**: API endpoints filter results based on the authenticated user's project affiliation, ensuring data isolation between projects.

**Independent Test**: Login as a user in project A, query an endpoint listing entities, verify only entities from project A are returned; repeat for project B.

### Implementation for User Story 4

- [ ] T017 [US4] Update service methods (UserService, RoleService, PermissionService, DocumentService, ChatService) to accept optional project_id parameter; when provided, add .filter(Model.project_id == project_id) to query
- [ ] T018 [US4] Update existing endpoint list handlers (GET /users/, GET /roles/, GET /permissions/, GET /documents/, GET /chat/) to extract project_id from get_current_user dependency and pass to service; remove any inline SQLAlchemy queries
- [ ] T019 [US4] Test filtered endpoints via curl with valid token; verify only user's project entities returned

**Checkpoint**: At this point, User Story 4 should be fully functional - protected endpoints filter by user's project.

## Phase 7: User Story 5 - Migrate existing data to default project (Priority: P5)

**Goal**: All existing data (users, roles, permissions, documents, chat records) assigned to the default project project_ubv during migration, maintaining data integrity.

**Independent Test**: Run migration re-verify all entities have project_id = project_ubv id.

### Implementation for User Story 5

- [ ] T020 [US5] Verify migration is idempotent (re-run alembic upgrade head produces no errors, no duplicate records)
- [ ] T021 [US5] Verify all existing entities across all tables have project_id referencing project_ubv
- [ ] T022 [US5] Test migration re-run produces same state (idempotent checkpoint)

**Checkpoint**: All user stories should now be independently functional.

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T023 [P] Run quickstart.md validation scenarios to verify end-to-end functionality (project creation, entity assignment, project filtering, migration idempotency)
- [ ] T024 [P] Documentation updates (confirm projects-api.md reflects final implementation)
- [ ] T025 [P] Security hardening (verify SECRET_KEY and environment variables loaded from pydantic_settings per constitution Principle V)

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories (T002-T005 must complete before any US task)
- **User Stories (Phase 3-7)**: All depend on Foundational phase completion
  - User Story 1 (P1) must start after Foundational (Phase 2) — no story dependencies
  - User Story 2 (P2) must complete before User Story 3 (T012-T016 modify models that T012-T016 depend on); but conceptually independent (different files)
  - User Story 3 (P3) depends on Foundational + US2 completing model updates (though can run in parallel with US1 if files differ)
  - User Story 4 (P4) depends on US3 model changes (project_id on models) and US2 (project table exists)
  - User Story 5 (P5) depends on migration (Phase 2) and all model changes (Phase 3)
- **Polish (Final Phase)**: Depends on all user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Foundational completion - creates project table; conceptually independent
- **User Story 3 (P3)**: Depends on Foundational + US2 model updates — adds project_id to User/Role/Permission/Doc/Chat models
- **User Story 4 (P4)**: Depends on Foundational + US3 — services and endpoints use project_id from models
- **User Story 5 (P5)**: Depends on Foundational + migration (Phase 2) + US3 model changes — idempotent migration + data assignment

### Within Each User Story

- Models before services
- Services before endpoints
- Core implementation before integration
- Story complete before moving to next priority

## Parallel Opportunities

- **Setup tasks**: T001 has no dependencies - can start immediately
- **Foundational tasks marked [P]**: None - T002-T005 are sequential (schemas → service → router → registration)
- **User stories**: Mostly independent file modifications; T007 (US1) can run alongside T012-T016 (US3) if different files; T017-T019 (US4) depend on T012-T016
- **Polish tasks marked [P]**: T023 (documentation), T025 (security hardening) can run in parallel with each other
- **Migration**: T009 (US2) must complete before T010 (US2 apply); T020-T022 (US5) depend on migration completion

## Parallel Example: Foundational + US1 (early parallel)

```bash
# Once Foundational is done (T002-T005), developers can start:
# Developer A: US1 tasks (T006-T008 - db_session removal across all routes)
# Developer B: US3 model updates (T012-T016 - project_id on User/Role/Perm/Doc/Chat)
# (These modify different files, can proceed in parallel)
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001)
2. Complete Phase 2: Foundational (T002-T005) - CRITICAL - blocks all stories
3. Complete Phase 3: User Story 1 (T006-T008) - db_session removal
4. **STOP and VALIDATE**: Verify all endpoints have no db_session; test authentication still works
5. Deploy/demo if ready

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)
3. Add User Story 2 → Test independently → Deploy/Demo (projects table + default project)
4. Add User Story 3 → Test independently → Deploy/Demo (all entities have project_id)
5. Add User Story 4 → Test independently → Deploy/Demo (project filtering works)
6. Add User Story 5 → Test independently → Deploy/Demo (migration idempotent, data assigned)
7. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1 (db_session removal)
   - Developer B: User Story 3 (model updates - project_id on all entities)
   - Developer C: User Story 2 (projects table + migration)
3. Stories complete and integrate independently
4. User Story 4 and 5 follow based on dependencies

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable (except US1-US5 have logical dependency chain)
- Constraints quoted verbatim from data-model.md where applicable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence