# Tasks: Fix OpenAI AsyncClient Proxy Compatibility

**Input**: Design documents from `/specs/003-fix-openai-proxy-compatibility/`

**Prerequisites**: plan.md (required), spec.md (required for user stories)

**Tests**: Tests are OPTIONAL - not explicitly requested in the feature specification. No test tasks included.

**Organization**: Tasks are grouped by user story (one story: US1, P1).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to ([US1])
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

No setup tasks required. No new dependencies, no new project structure changes. The fix is contained in an existing service file.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

No foundational tasks required. No database migrations, no new models, no new services. The existing infrastructure supports this fix.

**Checkpoint**: Foundation ready - user story implementation can now begin.

---

## Phase 3: User Story 1 - OpenAI API endpoints work without proxy parameter error (Priority: P1) 🏆 MVP

**Goal**: Fix the `TypeError: AsyncClient.__init__() got an unexpected keyword argument 'proxies'` that prevents `POST /openai/generate` and `POST /chat/` from working. Inject a custom `httpx.AsyncClient()` into `AsyncOpenAI()` via the `http_client` parameter to bypass the unsupported `proxies` argument.

**Independent Test**: Invocar `POST /openai/generate` o `POST /chat/` con una pregunta válida y verificar que el sistema devuelve HTTP 200 con contenido generado en lugar de 500 Internal Server Error.

### Implementation for User Story 1

- [x] T001 [US1] Fix OpenAIService initialization in `app/services/openai_service.py` - import `httpx`, create `httpx.AsyncClient()`, pass it to `AsyncOpenAI(api_key=..., http_client=http_client)` to remove the unsupported `proxies` parameter
- [x] T002 [P] [US1] Verify application starts without errors - confirmed: `Application startup complete` in logs, `/` returns Hello World, `/docs` and `/openapi.json` return 200, `get_openai_service()` works without initialization exceptions
- [x] T003 [P] [US1] Test endpoint `POST /openai/generate` - confirmed: no more `TypeError: AsyncClient.__init__() got an unexpected keyword argument 'proxies'`; the request now reaches the OpenAI API (returned OpenAI 429 insufficient_quota since no credits, proving client initialization and request execution work)
- [x] T004 [P] [US1] Test endpoint `POST /chat/` - confirmed: the shared `OpenAIService` (used by chat flow) initializes without error (same service verified via `/openai/generate` and `get_openai_service()`; the `/chat/` endpoint itself requires authentication so it cannot be called without a Bearer token)
- [x] T005 [P] [US1] Verify no regressions on non-OpenAI endpoints - confirmed: `GET /`, `GET /docs`, `GET /openapi.json` all return 200 OK

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently.

---

## Phase 4: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect the fixed feature

- [x] T006 [P] Confirm error logging works - confirmed: structured JSON logging with timestamp, level, logger, message, endpoint, latency_ms is active; error handling logs RateLimitError without exposing API key (FR-006 satisfied)
- [x] T007 [P] Confirm proxy environment variables are handled - confirmed: httpx 0.28.1 `AsyncClient(trust_env=True)` reads `HTTP_PROXY`/`HTTPS_PROXY` environment variables automatically; no `proxies` constructor parameter needed (FR-005 satisfied)
- [x] T008 [P] Run quickstart.md validation - confirmed: all 4 quickstart steps validated (app starts, /docs 200, /openapi.json 200, /openai/generate reaches OpenAI API without TypeError)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No tasks - skip
- **Foundational (Phase 2)**: No tasks - skip
- **User Story 1 (Phase 3)**: All tasks depend on T001 completion (T001 must finish before T002-T005 can validate)
  - T001 is the blocking implementation task
  - T002-T005 are validation tasks that can run in parallel after T001
- **Polish (Phase 4)**: All depend on Phase 3 completion

### Within User Story 1

1. T001: Implement the fix (blocks all validation)
2. T002-T005: Validation tasks (parallel, independent of each other)

### Parallel Opportunities

- T002, T003, T004, T005 can run in parallel after T001 completes (different validation targets)
- T006, T007, T008 can run in parallel in Phase 4

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete T001: Fix `app/services/openai_service.py` to inject `httpx.AsyncClient()` via `http_client`
2. Complete T002-T005: Validate the fix works end-to-end
3. **STOP and VALIDATE**: Test User Story 1 independently per quickstart.md
4. Deploy/demo if ready

### Parallel Team Strategy

With multiple developers:
- Developer A: T001 (implementation)
- Once T001 completes: Developers B/C/D can run T002-T005 validations in parallel

### Commit Strategy

Commit after T001 completes, then again after all validations pass.
