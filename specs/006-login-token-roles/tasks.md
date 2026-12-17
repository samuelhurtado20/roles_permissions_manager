---
description: "Task list for Login Token Functionality feature implementation"
---

# Tasks: Login Token Functionality

**Input**: Design documents from `/specs/006-login-token-roles/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: The examples below include test tasks. Tests are OPTIONAL - only include them if explicitly requested in the feature specification. The feature spec does NOT explicitly request tests, so no test tasks are included.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/` at repository root
- Paths below follow plan.md structure: `app/` at repository root

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [x] T001 Verify project structure per implementation plan in plan.md (app/api/routes/, app/services/, app/schemas/, app/models/ all exist)

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**CRITICAL**: No user story work can begin until this phase is complete

- [x] T002 Create LoginRequest Pydantic schema in app/schemas/auth.py (fields: email: EmailStr max_length=255, password: str min_length=8 max_length=255; quote constraints verbatim from contracts/auth-api.md)
- [x] T003 Create TokenResponse Pydantic schema in app/schemas/auth.py (fields: access_token: str, token_type: str default="bearer"; quote constraints verbatim from contracts/auth-api.md)
- [x] T004 Implement AuthService.authenticate() in app/services/auth_service.py (verify bcrypt-hashed password via passlib CryptContext; call create_access_token with claims sub, role, project_id, permissions, email; return token string or None on failure)
- [x] T005 Create auth router in app/api/routes/auth.py (router = APIRouter(prefix="/auth", tags=["auth"]); POST /login endpoint using LoginRequest and TokenResponse schemas; route handler delegates to AuthService)
- [x] T006 Register auth router in app/main.py (import auth_router from app.api.routes.auth; app.include_router(auth_router))

**Checkpoint**: Foundation ready - user story implementation can now begin

## Phase 3: User Story 1 - User can authenticate and receive a token (Priority: P1) 🏆 MVP

**Goal**: A user with existing credentials can authenticate and receive a JWT token for use against other endpoints.

**Independent Test**: Submit valid credentials to POST /auth/login and receive a token with token_type "bearer".

### Implementation for User Story 1

- [x] T007 [US1] Implement POST /auth/login route handler in app/api/routes/auth.py - validate credentials via AuthService.authenticate(email, password); return 200 {access_token, token_type: "bearer"} on success
- [x] T008 [US1] Handle invalid credentials in app/api/routes/auth.py - raise HTTPException 401 Unauthorized with detail "Invalid authentication credentials" and WWW-Authenticate: Bearer header
- [x] T009 [US1] Handle malformed request via Pydantic validation in app/schemas/auth.py - LoginRequest enforces email format and password min 8 chars / max 255 chars; FastAPI returns 422 automatically

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently - a user can authenticate with valid credentials and receive a JWT token.

## Phase 4: User Story 2 - Token carries role, project id, and permissions (Priority: P2)

**Goal**: After authentication, the token contains the user's role, project id, permissions, and email, so that protected endpoints can apply the correct authorization rules.

**Independent Test**: Decode the token after login and verify it contains the user's role, project id, permissions, and email claims.

### Implementation for User Story 2

- [x] T010 [US2] Enhance AuthService.authenticate() in app/services/auth_service.py to include role claim (user.role.name) in token payload; quote constraint: Role.name String(255) Unique Not Null from data-model.md
- [x] T011 [US2] Enhance AuthService.authenticate() in app/services/auth_service.py to include project_id claim (user.project_id) in token payload; quote constraint: User.project_id Integer FK→projects.id Nullable from data-model.md
- [x] T012 [US2] Enhance AuthService.authenticate() in app/services/auth_service.py to include permissions claim (comma-separated permission names from role) in token payload; quote constraint: Permission name pattern "<action>:<resource>" e.g. "read:documents" from data-model.md
- [x] T013 [US2] Enhance AuthService.authenticate() in app/services/auth_service.py to include email claim (user.email) in token payload; quote constraint: User.email String(255) Unique Not Null from data-model.md

**Checkpoint**: At this point, User Story 2 should be fully functional - the JWT token includes role, project_id, permissions, and email claims.

## Phase 5: User Story 3 - User can use the token to access other endpoints (Priority: P3)

**Goal**: A user can present the token to access other endpoints, and those endpoints respond based on the user's role, project id, and permissions.

**Independent Test**: Call a protected endpoint (e.g., GET /users/) with Authorization: Bearer <token> and verify the endpoint returns data appropriate for the user's role and permissions.

### Implementation for User Story 3

- [x] T014 [US3] Verify get_current_user dependency in app/utils/auth.py extracts sub, role, project_id, email from JWT payload and constructs User object with role relationship
- [x] T015 [US3] Verify protected endpoints in app/api/routes/users.py return 401 Unauthorized for missing/invalid/expired tokens (decode_access_token returns None → HTTPException 401)
- [x] T016 [US3] Verify protected endpoints apply role/permissions via check_roles/check_admin utilities in app/utils/auth.py (check_role checks user.role.name in allowed_roles; check_roles checks all required roles; check_admin checks "ADMIN")

**Checkpoint**: At this point, User Story 3 should be fully functional - protected endpoints accept the token and return user-appropriate data based on authorization.

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [x] T017 Run quickstart.md validation scenarios to verify end-to-end functionality (login, token claims, protected endpoint access, edge cases) using the test commands documented in quickstart.md
- [x] T018 [P] Documentation updates (confirm contracts/auth-api.md reflects final implementation)
- [x] T019 [P] Security hardening in app/core/config.py - verify SECRET_KEY and ACCESS_TOKEN_EXPIRE_MINUTES loaded from environment via pydantic_settings per constitution Principle V

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories (T002-T006 must complete before any US task)
- **User Stories (Phase 3-5)**: All depend on Foundational phase completion
  - US1 (P1) must complete before US2 (T010-T013 depend on AuthService.authenticate() existing)
  - US2 (P2) must complete before US3 (US3 relies on token claims being present)
  - User stories proceed sequentially in priority order: P1 → P2 → P3
- **Polish (Final Phase)**: Depends on all user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Depends on US1 completion - builds on AuthService.authenticate() created in US1; enhances token claims
- **User Story 3 (P3)**: Depends on US2 completion - relies on token claims (role, project_id, permissions, email) being present in the token

### Within Each User Story

- Models before services
- Services before endpoints
- Core implementation before integration
- Story complete before moving to next priority

## Parallel Opportunities

- **Setup tasks**: T001 has no dependencies - can start immediately
- **Foundational tasks marked [P]**: None - T002-T006 are sequential (schemas → service → router → registration)
- **User stories**: Cannot run in parallel (sequential dependency: US1 → US2 → US3)
- **US2 tasks T010-T013**: All modify the same AuthService.authenticate() method - must be sequential within the same method
- **Polish tasks marked [P]**: T018 (documentation), T019 (security hardening) can run in parallel with each other

## Parallel Example: US1 Tasks (sequential within story)

```bash
# US1 tasks must run sequentially:
Task: "Implement POST /auth/login route handler in app/api/routes/auth.py" (T007)
Task: "Handle invalid credentials in app/api/routes/auth.py" (T008)  
Task: "Handle malformed request via Pydantic validation" (T009)
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001)
2. Complete Phase 2: Foundational (T002-T006) - CRITICAL - blocks all stories
3. Complete Phase 3: User Story 1 (T007-T009)
4. **STOP and VALIDATE**: Test User Story 1 independently - authenticate and receive token
5. Deploy/demo if ready

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)
3. Add User Story 2 → Test independently → Deploy/Demo (token includes claims)
4. Add User Story 3 → Test independently → Deploy/Demo (protected endpoints use token)
5. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done: developers work sequentially on US1 → US2 → US3 (stories have dependencies)
3. Polish phase tasks T018 and T019 can be split between developers

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable (except US2 depends on US1's AuthService)
- Constraints quoted verbatim from data-model.md where applicable
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence