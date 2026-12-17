---
description: "Task list template for feature implementation"
---

# Tasks: Default User, Roles y Permisos

**Input**: Design documents from `/specs/005-default-user-roles-permissions/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Tests are OPTIONAL - only include them if explicitly requested in the feature specification. No tests were requested for this feature.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, etc.)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/` at repository root
- **Web app**: `backend/src/`, `frontend/src/`
- **Mobile**: `api/src/`, `ios/src/` or `android/src/`
- Paths shown below assume single project - adjust based on plan.md structure

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [X] T001 [P] Update `.env.example` with new env vars (DEFAULT_ADMIN_EMAIL, DEFAULT_ADMIN_NAME, DEFAULT_ADMIN_PASSWORD)
- [X] T002 [P] Add DEFAULT_ADMIN_EMAIL, DEFAULT_ADMIN_NAME, DEFAULT_ADMIN_PASSWORD settings to `app/core/config.py` Settings class

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

⚠️ CRITICAL: No user story work can begin until this phase is complete

- [X] T003 [P] Create seed service `app/services/default_seed.py` with idempotent get-or-create functions for roles, permissions, role-permission mappings, and the default user (fixed RoleCreate/UserCreate Pydantic usage per validation error)
- [X] T004 [P] Implement RBAC enforcement on existing route handlers in `app/api/routes/` (users, roles, permissions, chat, documents, openai) per the authorization matrix in `specs/005-default-user-roles-permissions/contracts/auth-rbac.md`

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Usuario administrador por defecto (Priority: P1) 🚀 MVP

**Goal**: Un usuario administrador por defecto se crea automáticamente con credenciales predeterminadas al inicializar el sistema.

**Independent Test**: Verificar que el usuario `samuelhurtado20@gmail.com` (email de DEFAULT_ADMIN_EMAIL) con nombre `samuel hurtado` (DEFAULT_ADMIN_NAME), rol `admin`, y contraseña hasheada con bcrypt existe tras el arranque del sistema.

### Implementation for User Story 1

- [X] T005 [US1] Create default admin user: email=settings.DEFAULT_ADMIN_EMAIL, name=settings.DEFAULT_ADMIN_NAME, bcrypt-hash settings.DEFAULT_ADMIN_PASSWORD, role_id of admin role, in `app/services/default_seed.py`
- [X] T006 [US1] Ensure default user creation is idempotent (skip if email already exists)

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently

---

## Phase 4: User Story 2 - Roles del sistema (Priority: P1) 🚀 MVP

**Goal**: El sistema define tres roles con permisos diferenciados: admin (administrador completo), student (estudiante con acceso limitado) y reader (lectura sola).

**Independent Test**: Verificar que los tres roles `admin`, `student`, `reader` existen en la tabla roles, cada uno con una descripción distinta y estado activo.

### Implementation for User Story 2

- [X] T007 [US2] Create roles `admin`, `student`, `reader` (with descriptions) in `app/services/default_seed.py` (idempotent)
- [X] T008 [US2] Assign the `admin` role all 21 permissions via `role_permissions` (per data-model.md)

**Checkpoint**: At this point, User Story 2 should be fully functional and testable independently

---

## Phase 5: User Story 3 - Permisos por rol (Priority: P2)

**Goal**: Los permisos específicos se asignan a cada rol basándose en las funcionalidades existentes del sistema.

**Independent Test**: Verificar que cada rol tiene exactamente sus permisos asignados (admin: 21, student: 7, reader: 5); operaciones fuera de los permisos autorizados reciben 403.

### Implementation for User Story 3

- [X] T009 [US3] Create the 21 default permissions in `app/services/default_seed.py`: users:create, users:read, users:update, users:delete, roles:create, roles:read, roles:update, roles:delete, permissions:create, permissions:read, permissions:update, permissions:delete, documents:create, documents:read, documents:update, documents:delete, chat:create, chat:read, chat:update, chat:delete, admin:all
- [X] T010 [US3] Assign student (7 permissions: users:create, users:read, users:update, documents:read, chat:create, chat:read, permissions:read) and reader (5 permissions: users:read, roles:read, permissions:read, documents:read, chat:read) via `role_permissions`

**Checkpoint**: At this point, all user stories should now be independently functional

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [X] T011 [P] Update documentation (README.md, .env.example) with new env vars and seeded data description
- [X] T012 [P] Run quickstart.md validation scenarios to verify all phases work end-to-end

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - User stories can then proceed in parallel (if staffed)
  - Or sequentially in priority order (P1 → P2)
- **Polish (Final Phase)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories (note: requires the admin role to exist, which is created in User Story 2; the seed infrastructure creates roles first)
- **User Story 2 (P1)**: Can start after Foundational (Phase 2) - May integrate with US1 but should be independently testable
- **User Story 3 (P2)**: Can start after Foundational (Phase 2) - May integrate with US1/US2 but should be independently testable

### Within Each User Story

- Models before services
- Services before endpoints
- Core implementation before integration
- Story complete before moving to next priority

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel
- All Foundational tasks marked [P] can run in parallel (within Phase 2)
- Once Foundational phase completes, all user stories can start in parallel (if team capacity allows)
- All tests for a story marked [P] can run in parallel
- Models within a story marked [P] can run in parallel
- Different user stories can be worked on in parallel by different team members

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together (if tests requested):
Task: "Contract test for [endpoint] in tests/contract/test_[name].py"
Task: "Integration test for [user journey] in tests/integration/test_[name].py"

# Launch all models for User Story 1 together:
Task: "Create [Entity1] model in src/models/[entity1].py"
Task: "Create [Entity2] model in src/models/[entity2].py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test User Story 1 independently
5. Deploy/demo if ready

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)
3. Add User Story 2 → Test independently → Deploy/Demo
4. Add User Story 3 → Test independently → Deploy/Demo
5. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational phase completes:
   - Developer A: User Story 1
   - Developer B: User Story 2
   - Developer C: User Story 3
3. Stories complete and integrate independently

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
