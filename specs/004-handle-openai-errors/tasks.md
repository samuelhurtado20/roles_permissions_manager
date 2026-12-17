# Tasks: Handle OpenAI API Errors

**Input**: Design documents from `/specs/004-handle-openai-errors/`

**Prerequisites**: plan.md (required), spec.md (required for user stories)

**Tests**: Tests are OPTIONAL - only logging validation (non-unit, manual check). No test tasks included.

**Organization**: Tasks are grouped by user story ([US1], [US2], [US3]) per spec.md priorities (P1, P1, P2).

## Format: `- [ ] T001 [US1] Description with file path`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to ([US1], [US2], [US3])
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [x] T001 [Setup] Add `CIRCUIT_BREAKER_THRESHOLD: int = 5` and `CIRCUIT_BREAKER_TIMEOUT: int = 30` to `app/core/config.py` Settings class (per FR-012)
- [x] T002 [Setup] Document the new environment variables in `.env.example` with descriptions (per FR-012)

**Checkpoint**: Setup complete - config and .env.example updated with circuit breaker thresholds.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

No foundational tasks required beyond Phase 1. The existing `CircuitBreaker` class in `openai_client.py` is reused; `ErrorHandlingMiddleware` already exists. No new database migrations or models needed.

**Checkpoint**: Foundation ready - config updated, circuit breaker infrastructure available.

---

## Phase 3: User Story 1 - OpenAI API rate limit returns proper HTTP error (Priority: P1) 🏆 MVP

**Goal**: Fix `POST /openai/generate` to capture OpenAI exceptions (`RateLimitError`, `APITimeoutError`, `APIError`, `AuthenticationError`) and lanzar `HTTPException` semánticas (429, 504, 502, 401) en lugar de 500 con traceback.

**Independent Test**: Simular `RateLimitError` de OpenAI (mock) e invocar `POST /openai/generate`. Verificar respuesta HTTP 429 con JSON `{ "detail": "OpenAI rate limit exceeded: ..." }` y sin traceback.

- [x] T003 [US1] Modify `app/services/openai_service.py` to import `openai.RateLimitError`, `openai.APITimeoutError`, `openai.APIError`, `openai.AuthenticationError` (per FR-001 to FR-004)
- [x] T004 [US1] Add exception handling block in `OpenAIService.generate()` that captures the 4 OpenAI exception types and raises `HTTPException` with appropriate status codes: RateLimitError→429, APITimeoutError→504, APIError→502, AuthenticationError→401 (per FR-001 to FR-004)
- [x] T005 [P] [US1] Verify `/openai/generate` endpoint returns proper HTTP codes (429, 504, 502, 401) instead of 500 with traceback, per FR-010
- [x] T006 [P] [US1] Verify `/chat/` endpoint propagates error codes semánticamente desde `OpenAIService` vía `ChatService` (per FR-011)

**Checkpoint**: At this point, User Story 1 should capture all OpenAI exceptions and return appropriate HTTP status codes.

---

## Phase 3: User Story 2 - OpenAI errors logged without exposing sensitive data (Priority: P1)

**Goal**: Ensure each OpenAI error captured is logged in structured logs with sufficient context for debugging but without exposing the API key.

**Independent Test**: Provocar un `RateLimitError` y revisar logs estructurados. Verificar presencia de `error_type`, `endpoint`, `latency_ms`, y ausencia de API key completa.

- [x] T007 [US2] Add logging in `OpenAIService.generate()` for captured errors: structured JSON with `level: ERROR`, `logger: openai_service`, `endpoint`, `error_type`, `latency_ms`, descriptive message (per FR-008)
- [x] T008 [P] [US2] Verify structured logs contain error info without API key (per FR-008, manual check of 10 consecutive errors)

**Checkpoint**: At this point, User Story 2 satisfies logging requirements for OpenAI errors.

---

## Phase 3: User Story 3 - Circuit breaker integration for graceful degradation (Priority: P2)

**Goal**: Integrate the existing `CircuitBreaker` from `app/services/openai_client.py` into `OpenAIService`: check circuit before calling OpenAI; if OPEN, reject with 503 immediately without calling API; record failures/success per existing logic.

**Independent Test**: Forzar 5 errores consecutivos y verificar que el circuit breaker se abre. La 6ª petición debe devolver HTTP 503 en <100ms sin llamar a OpenAI.

- [x] T009 [US3] Modify `OpenAIService.__init__` to instantiate `CircuitBreaker` using configurable thresholds from config (per FR-007 and FR-012)
- [x] T010 [US3] Add circuit breaker check before OpenAI API call in `generate()`: if circuit OPEN, raise `HTTPException(503, "AI service temporarily unavailable")` without calling OpenAI (per FR-005)
- [x] T011 [US3] Add `self.circuit_breaker.record_success()` after successful API call (per FR-006)
- [x] T012 [US3] Add `self.circuit_breaker.record_failure()` after captured OpenAI exception (per FR-006)
- [x] T013 [P] [US3] Verify circuit breaker opens after 5 consecutive errors; 6th request returns 503 in <100ms without OpenAI call

**Checkpoint**: At this point, User Story 3 satisfies circuit breaker integration for graceful degradation.

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect the fixed feature

- [x] T014 [P] Run quickstart.md validation - execute all 7 validation steps documented in `specs/004-handle-openai-errors/quickstart.md`
- [x] T015 [P] Confirm `.env.example` docs updated with `CIRCUIT_BREAKER_THRESHOLD` and `CIRCUIT_BREAKER_TIMEOUT` (per FR-012)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion
- **User Stories (Phase 3)**: All depend on Foundational completion
  - User stories can proceed independently (no strict inter-story dependencies)
  - US1 (T003-T006) can run in parallel with US2 (T007-T008) and US3 (T009-T013) when team capacity allows
  - Or sequentially in priority order: US1 → US2 → US3
- **Polish (Phase N)**: Depends on all desired user stories being complete

### Within Each User Story

- US1: T003→T004→T005→T006 (exception handling then validation, sequential due to dependency on same file)
- US2: T007→T008 (logging setup then validation, sequential)
- US3: T009→T010→T011→T012→T013 (circuit breaker init→check→record success→record failure→validation, sequential within same file)

### Parallel Opportunities

- T005 and T006 (both /openai/generate and /chat/ validation after T004) can run in parallel (different endpoints)
- T007 and T008 (logging setup and validation) can run in parallel
- T009, T010, T011, T012, T013 (circuit breaker tasks) can have parallel aspects but within same file are sequential
- All Phase 1 tasks (T001, T002) can run in parallel (different files: config.py and .env.example)

### Implementation Strategy

#### MVP Sequence (3 Stories Combined)

1. Complete Phase 1: Setup (T001, T002)
2. Complete Phase 3 US1: Exception handling in OpenAIService (T003-T006)
3. Complete Phase 3 US2: Logging of errors (T007, T008)
4. Complete Phase 3 US3: Circuit breaker integration (T009-T013)
5. Run Phase N validation (T014, T015)

#### Parallel Team Strategy

With multiple developers:
- Developer A: T003-T004 (exception handling in openai_service.py)
- Developer B: T005-T006 (/openai/generate and /chat/ validation)
- Developer C: T007-T008 (logging setup and validation)
- Developer D: T009-T013 (circuit breaker integration)
- Once Phase 1 completes (T001, T002): All developers can proceed in parallel

### Commit Strategy

Commit after T001-T002 complete, then again after each user story phase completes (after T006, after T008, after T013), and finally after T015.
