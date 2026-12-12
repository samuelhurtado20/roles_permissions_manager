---
description: "Task list template for feature implementation"
---

# Tasks: UBV Document Ingestion (RAG)

**Input**: Design documents from `/specs/002-ubv-document-ingestion/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The plan (`plan.md` → Project Structure) and the existing suite pattern (`tests/unit`, `tests/contract`, `tests/integration`, 28 tests passing for chat) call for tests per story; quickstart scenarios double as the manual validation script. Test tasks are written before their story's implementation and must FAIL first. The OpenAI provider is always mocked in tests (no real calls, no cost).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `app/`, `tests/`, `alembic/` at repository root (existing layout; paths below follow `plan.md`)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Nuevas dependencias, configuración por entorno y despliegue Docker para pgvector

- [ ] T001 Add `pymupdf` and `tiktoken` to `requirements.txt` (new dependencies per research Decisions 1–2; nothing else changes)
- [ ] T002 [P] Add settings to `app/core/config.py`: `UBV_DOCS_RAW_DIR="ubv_docs/raw"`, `UBV_DOCS_PROCESSED_DIR="ubv_docs/processed"`, `CHUNK_SIZE_TOKENS=800`, `CHUNK_OVERLAP_TOKENS=100`, `EMBEDDING_BATCH_SIZE=100` (all via `pydantic_settings.BaseSettings` with documented defaults, Constitution V)
- [ ] T003 [P] Document `UBV_DOCS_RAW_DIR` and `UBV_DOCS_PROCESSED_DIR` in `.env.example`
- [ ] T004 [P] Update `docker-compose.yml`: change `db` image from `postgres:15-alpine` to `pgvector/pgvector:pg15` (the alpine image lacks the `vector` extension; research Decision 9) and add the explicit volume mount `./ubv_docs:/app/ubv_docs` to the `app` service (FR-026)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Modelos, migración, schemas y cliente de embeddings en lote que todas las historias necesitan

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Create models `UbvDocument` and `UbvDocumentChunk` plus enums `DocType`, `NivelEgreso`, `DocumentStatus` in `app/models/document.py`, inheriting `Base` from `app/db/session.py`, with exactly these constraints from `data-model.md`: `ubv_documents.id` UUID PK `server_default gen_random_uuid()`; `filename` String(512) "`UNIQUE (filename) WHERE status = 'processed'`"; `content_hash` String(64) SHA-256 "`UNIQUE (content_hash) WHERE status = 'processed'`" plus a plain index for lookup; `doc_type` enum values `reglamento | rubrica | tramite | guia_pfg | tesis_referencia`; `nivel_egreso` enum `TSU | Licenciado | Ambos | General` with default `General`; `vigente` Boolean default `true`; `total_chunks` Integer `>= 0`; `status` enum persisted values `processed`, `failed`; `error_message` Text nullable; `processed_at` DateTime(tz) `server_default` now; `INDEX (status, processed_at DESC)`. `ubv_document_chunks.id` UUID PK; `document_id` FK → `ubv_documents.id` "`ON DELETE CASCADE`", `nullable=False`, indexed, ORM relationship `cascade="all, delete-orphan"`; `chunk_index` Integer `>= 0`, "`UNIQUE(document_id, chunk_index)`"; `content` Text non-empty; `metadata_json` JSONB with keys `page`, `section`, `articulo`, `filename`, `vigente`, `nivel_egreso`; `embedding` `Vector(1536)`; HNSW index on `embedding` with `vector_cosine_ops` and GIN index on `to_tsvector('spanish', content)` declared so Alembic autogeneration and the hand-written migration agree
- [ ] T006 Register the new models in `app/models/__init__.py` (exports + `__all__`, following the existing `ChatRecord` pattern) and add `from app.models.document import UbvDocument, UbvDocumentChunk  # noqa: F401` to `alembic/env.py`
- [ ] T007 Create migration `alembic/versions/0003_ubv_documents_rag_schema.py` with `revision = '0003_ubv_documents_rag_schema'` and `down_revision = '0002_semantic_cache_chat_schema'`, following the `0002` pattern (`op.create_table` + `op.execute` for indexes): create enum types `ubv_document_doc_type`, `ubv_document_nivel_egreso`, `ubv_document_status`; create `ubv_documents` and `ubv_document_chunks` with every constraint/index from T005 (partial unique indexes via `op.execute("CREATE UNIQUE INDEX ... WHERE status = 'processed'")`, HNSW `USING hnsw (embedding vector_cosine_ops)`, GIN `USING gin (to_tsvector('spanish', content))`); do NOT create or drop the `vector` extension (owned by `0002`); `downgrade()` drops only this feature's indexes, tables and enum types, in reverse order, and must not touch `chat_records`
- [ ] T008 [P] Create Pydantic schemas in `app/schemas/document.py`: `BatchProcessDetail` (`filename: str`, `status:` enum `processed|skipped_duplicate|failed`, `chunks_created: int`, `moved_to: str | None`, `error: str | None`), `BatchProcessResponse` (`total_found`, `processed`, `skipped_duplicate`, `failed`, `details: list[BatchProcessDetail]`), `DocumentOut` (`id: UUID`, `filename`, `doc_type`, `nivel_egreso`, `vigente`, `total_chunks`, `status`, `error_message: str | None`, `processed_at: datetime`, `from_attributes = True`), `DocumentListResponse` (`records`, `total`, `page`, `pages` — same envelope as `ChatHistoryResponse`)
- [ ] T009 Extend `OpenAIClient` in `app/services/openai_client.py` with `generate_embeddings_batch(texts: list[str]) -> list[list[float]]`: check the existing circuit breaker before each batch, send batches of at most `settings.EMBEDDING_BATCH_SIZE` (100) inputs via `client.embeddings.create(model=settings.EMBEDDING_MODEL, ...)`, sort results by the response `index` field, record success/failure on the same circuit breaker, and raise `RuntimeError` on `APITimeoutError`/`RateLimitError`/`APIError` exactly like `generate_embedding` (existing single-text method stays untouched for chat)
- [ ] T010 Create the empty router skeleton in `app/api/routes/documents.py` (`APIRouter(prefix="/documents", tags=["documents"])`, no handlers yet) and register it in `app/main.py` (Constitution IV)

**Checkpoint**: Foundation ready — `alembic upgrade head` applies `0003` on a pgvector-capable PostgreSQL, downgrade+upgrade round-trips cleanly, `chat_records` and the chat flow are untouched, and all user stories can now begin

---

## Phase 3: User Story 1 - Ingesta por lote de documentos nuevos (Priority: P1) 🎯 MVP

**Goal**: Un Administrador procesa en una sola invocación todos los `.pdf`/`.md`/`.txt` nuevos de `ubv_docs/raw/`: se extrae su texto por página, se fragmenta con metadatos, se generan embeddings y se persisten documento+chunks transaccionalmente; cada archivo exitoso se mueve a `ubv_docs/processed/`.

**Independent Test**: Depositar un `.txt` nuevo con `Artículo 1`/`Artículo 2` y un PDF real del corpus en `ubv_docs/raw/`, invocar `POST /documents/process` como ADMIN y verificar resumen `processed` con `chunks_created > 0`, archivos en `processed/` y fuera de `raw/`, fragmentos consultables con orden y metadatos (`page`, `articulo`, `filename`).

### Tests for User Story 1 (write FIRST, must FAIL before implementation) ⚠️

- [ ] T011 [P] [US1] Unit tests in `tests/unit/test_document_service.py` for the pure helpers to be built in T013: SHA-256 stability; chunking never merges across a new `Artículo N`/`Capítulo` boundary; a >800-token article yields overlapping ~800/~100 windows; small same-section segments merge up to 800; `metadata.page`/`section`/`articulo` attribution; metadata inference table from research Decision 10 (normalized case/accents, filename precedence over content: `REGLAMENTO…`→`reglamento`, `REFORMA REGLAMENTO…`→`reglamento`, `FormatoEvaluacionTEG…`→`rubrica` wins over `tesis_referencia`, `tsu`→`TSU`, both→`Ambos`, no match→`tramite`/`General`/`vigente=true`, explicit `derogado`→`vigente=false`); `.txt`/`.md` decoding UTF-8 with Latin-1 fallback
- [ ] T012 [P] [US1] Contract test in `tests/contract/test_documents_api.py` for `POST /documents/process` happy path (provider mocked): one new `.txt` + one new `.pdf` fixture (generated in-test under a tmp `UBV_DOCS_RAW_DIR`) → 200, `total_found = processed + skipped_duplicate + failed`, detail `status="processed"` with `chunks_created > 0` and `moved_to` under the tmp processed dir, source files gone from raw and present in processed, document+chunk rows persisted with 1536-dim embeddings; empty raw dir → 200 with all-zero summary

### Implementation for User Story 1

- [ ] T013 [US1] Implement in `app/services/documents.py` the pure helpers and `DocumentIngestionService.process_batch()` happy path (depends on T005–T009): stream-hash each file (1 MiB blocks) **before** extraction; scan `settings.UBV_DOCS_RAW_DIR` sorted by filename, supported extensions `.pdf`/`.md`/`.txt`; extract per-page text with PyMuPDF (`page.get_text()`, 1-based page numbers) for PDFs and decoded text for `.md`/`.txt`; chunk per research Decision 2 (segment by `Artículo \d+`/`Capítulo`/`Título`/Markdown headings, merge small adjacent segments ≤800 tokens without crossing article/section starts, token-window split with 100 overlap preferring paragraph/sentence boundaries, `tiktoken` `cl100k_base`); infer `doc_type`/`nivel_egreso`/`vigente` per research Decision 10; generate embeddings via `generate_embeddings_batch` and reject any vector whose dimension != `settings.EMBEDDING_DIMENSIONS`; register the filename (suffix `_<YYYYMMDDTHHMMSS>` before the extension when Q2=C collision with a different `processed` hash); persist document+all chunks in ONE SQLAlchemy transaction (`total_chunks` = inserted count) and only after commit move the file to `settings.UBV_DOCS_PROCESSED_DIR` (create dir if missing; timestamp suffix if the destination name already exists; never silent overwrite); build the reconciled batch summary detail per file
- [ ] T014 [US1] Implement `POST /documents/process` in `app/api/routes/documents.py` (depends on T010, T013): require `Depends(get_current_user)`, delegate to `DocumentIngestionService(db).process_batch()`, declare `response_model=BatchProcessResponse`, return 200 with the batch summary; map a missing/unreadable raw directory to 503 with no side effects (authorization roles enforcement lands in US4/T023 — until then this handler follows the same `get_current_user` dependency pattern as `POST /chat/`)

**Checkpoint**: US1 fully functional — quickstart Scenario 2 (new document) and Scenario 8 (initial 20-PDF corpus in one batch) pass; this is the MVP

---

## Phase 4: User Story 2 - Deduplicación idempotente por contenido (Priority: P1)

**Goal**: Reingestar contenido ya procesado no consume embeddings ni crea fragmentos/filas: se detecta por SHA-256, se reporta `skipped_duplicate` y el archivo se mueve a procesados.

**Independent Test**: Procesar un archivo, volver a depositar el mismo contenido en `raw/` (incluso con otro nombre), reprocesar y verificar `skipped_duplicate`, cero llamadas al proveedor para ese archivo, un solo documento en el corpus y el archivo en `processed/`.

### Tests for User Story 2 (write FIRST, must FAIL before implementation) ⚠️

- [ ] T015 [P] [US2] Unit + contract dedup tests appended to `tests/unit/test_document_service.py` and `tests/contract/test_documents_api.py` (depend on T011/T012 files existing): second run over identical content → `skipped_duplicate`, `chunks_created == 0`, provider mock call count unchanged for that file, no new `ubv_documents` row and no new chunks; same content under a different filename in the same batch → first `processed`, second `skipped_duplicate`; duplicate destination name in processed dir → timestamp-suffixed `moved_to`, original file untouched
- [ ] T016 [P] [US2] Integration test `tests/integration/test_documents_full.py`: full dedup round-trip (ingest → copy back from processed to raw → reprocess → listing shows exactly one document for that hash) with the provider mocked, plus a chat regression assertion that `POST /chat/` still behaves as before after ingestion

### Implementation for User Story 2

- [ ] T017 [US2] Implement dedup short-circuit in `DocumentIngestionService.process_batch()` in `app/services/documents.py` (depends on T013): after hashing and **before** extraction/embeddings, look up a `UbvDocument` with that `content_hash` and `status='processed'`; on hit, skip extraction and embedding generation entirely, create NO new row (canonical processed row already exists — research Decision 5), append the `skipped_duplicate` detail, and move the file to processed applying the same destination-collision timestamp suffix rule; on miss, continue the US1 path unchanged. No route change expected: the existing `BatchProcessDetail.status` passthrough in `POST /documents/process` already surfaces it
- [ ] T018 [US2] Pass T015/T016 by adjusting only `app/services/documents.py` if needed (no schema/migration changes); confirm via the integration test that `chat_records` behavior is unregressed

**Checkpoint**: US2 fully functional — quickstart Scenario 3 passes; re-running a batch over an empty raw or over already-processed content costs zero provider calls for duplicates

---

## Phase 5: User Story 3 - Fallo aislado por archivo sin perder el lote (Priority: P1)

**Goal**: Un archivo corrupto, sin texto extraíble, de tipo no soportado, o con el proveedor de IA caído queda `failed`, intacto en `raw/`, sin fragmentos parciales y con su causa en el detalle; el resto del lote continúa y el resumen siempre concilia.

**Independent Test**: Lote con un `.pdf` corrupto + un `.txt` válido nuevo → válido `processed`, corrupto `failed` en `raw/` con error y fila `failed` en el listado; lote con proveedor en `RuntimeError`/circuit breaker abierto → todo `failed`, archivos en `raw/`, cero chunks parciales; dos invocaciones concurrentes → la segunda recibe 409.

### Tests for User Story 3 (write FIRST, must FAIL before implementation) ⚠️

- [ ] T019 [P] [US3] Unit + contract failure-isolation tests appended to `tests/unit/test_document_service.py` and `tests/contract/test_documents_api.py` (depend on T011/T012): corrupt PDF bytes, empty `.txt`, PDF with no extractable text, unsupported extension (e.g. `.docx` → `failed` detail, stays in raw, no DB row), provider raising `RuntimeError`/circuit breaker open (file stays in raw, no partial chunks, `failed` row persisted with `error_message`), simulated DB failure mid-insert (rollback: no document/chunk rows), simulated file-move failure after commit (compensation: no `processed` row remains, file stays in raw, detail `failed`), prior `failed` attempt does not dedup (retry after fixing the cause succeeds), concurrent second `POST /documents/process` while the first holds the batch lock → 409 and no side effects

### Implementation for User Story 3

- [ ] T020 [US3] Implement per-file isolation in `DocumentIngestionService.process_batch()` in `app/services/documents.py` (depends on T013/T017): wrap each file in its own try/except so one failure never stops the batch; on any failure before commit, roll back (no partial document/chunks), keep the file in raw, and persist a best-effort `failed` row (`total_chunks=0`, `error_message` set, original filename) in a SEPARATE transaction for supported types only (unsupported extensions: detail-only `failed`, no row); on move failure after a successful commit, run the compensating transaction (delete document + cascade chunks, then insert the `failed` row) and report `failed` (research Decision 6); always reconcile `total_found = processed + skipped_duplicate + failed` in the returned summary
- [ ] T021 [US3] Implement the module-level batch lock in `app/services/documents.py` (singleton `threading.Lock`, same pattern as `rate_limiter` in `app/utils/rate_limit.py`) with non-blocking acquire around the whole batch in `process_batch()` raising a dedicated `BatchInProgressError`, and map it in `POST /documents/process` in `app/api/routes/documents.py` to `409 Conflict` (`{"detail": "Ya hay un procesamiento de documentos en curso"}`) with no files touched

**Checkpoint**: US3 fully functional — quickstart Scenarios 4 (corrupt file) and 5 (provider down) pass; the batch summary is always returned with 200 whenever the raw dir is readable

---

## Phase 6: User Story 4 - Acceso restringido por rol (Priority: P1)

**Goal**: Solo ADMIN procesa documentos; cualquier otro rol recibe 403 y las invocaciones sin autenticación 401, sin mover archivos ni crear registros. El guard queda establecido una sola vez para que los handlers de US5 nazcan ya protegidos.

**Independent Test**: `POST /documents/process` con tokens STANDARD, GUEST y AUDITOR → 403 c/u y cero efectos (archivos intactos en `raw/`, sin filas nuevas); sin header → 401; con ADMIN → flujo normal.

### Tests for User Story 4 (write FIRST, must FAIL before implementation) ⚠️

- [ ] T022 [US4] Contract RBAC matrix tests appended to `tests/contract/test_documents_api.py` (depends on T012): `POST /documents/process` with STANDARD/GUEST/AUDITOR tokens → 403 and assert raw dir untouched and no `ubv_documents` rows created; no `Authorization` header → 401; ADMIN token → 200 as in T012. (GET/DELETE matrix rows are added with their handlers in T024/US5.)

### Implementation for User Story 4

- [ ] T023 [US4] Enforce authorization in `app/api/routes/documents.py`: add a small module-level guard following the exact `DELETE /chat/{record_id}` pattern (`user.role.name == "ADMIN"`, research Decision 11) applied to `POST /documents/process` so non-admins get 403 **before** any service call (no file moves, no rows, no provider calls); expose the same guard for reuse by the US5 handlers (`GET /documents/` allows `ADMIN`/`AUDITOR`, `DELETE` allows only `ADMIN`) which T027 must apply — do not modify `app/utils/auth.py` or the dispute-free `check_roles` helpers

**Checkpoint**: US4 fully functional for the processing endpoint — quickstart Scenario 1 passes; roles STANDARD/GUEST/AUDITOR can no longer trigger paid ingestion

---

## Phase 7: User Story 5 - Consulta y retiro de documentos del corpus (Priority: P2)

**Goal**: ADMIN/AUDITOR consultan el listado paginado de documentos (tipo, vigencia, nivel, chunks, estado, fecha) y solo ADMIN retira un documento con todos sus fragmentos en cascada.

**Independent Test**: Tras ingerir, `GET /documents/` (AUDITOR) muestra el documento con `total_chunks` coincidente; `DELETE` como STANDARD → 403; como ADMIN → 204 y el documento y sus chunks desaparecen; repetir el DELETE → 404.

### Tests for User Story 5 (write FIRST, must FAIL before implementation) ⚠️

- [ ] T024 [US5] Contract tests appended to `tests/contract/test_documents_api.py` (depends on T012/T022): `GET /documents/?limit=2&offset=0` as AUDITOR and ADMIN → 200 `records/total/page/pages` ordered by `processed_at` DESC with fields `doc_type`, `vigente`, `nivel_egreso`, `total_chunks`, `status`, `error_message`, `processed_at`; as STANDARD/GUEST → 403; no auth → 401. `DELETE /documents/{id}` as STANDARD/AUDITOR → 403 with document intact; as ADMIN → 204 and subsequent GET by id-equivalent listing plus chunk count show the document and all its chunks gone (cascade); unknown UUID as ADMIN → 404

### Implementation for User Story 5

- [ ] T025 [US5] Implement `list_documents(limit, offset)` (paginated, `processed_at` DESC, returns records + total for page/pages computation mirroring `ChatService.get_history`) and `delete_document(document_id) -> bool` (loads the document, deletes it relying on the FK cascade to remove chunks, returns False when absent) in `DocumentIngestionService` in `app/services/documents.py`; the physical file in the processed dir is NOT deleted (spec Assumptions)
- [ ] T026 [US5] Implement `GET /documents/` (guard: ADMIN or AUDITOR from T023, `response_model=DocumentListResponse`, `limit` default 20 max 100 / `offset` default 0 as `Query` params like chat history) and `DELETE /documents/{document_id}` (guard: ADMIN only, 204 on success, 404 when the service returns False) in `app/api/routes/documents.py`, delegating all queries to the service from T025

**Checkpoint**: US5 fully functional — quickstart Scenario 7 passes; all five user stories are independently functional

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Validación integral, documentación y auditoría de seguridad/privacidad transversal

- [ ] T027 Run the full manual validation in `specs/002-ubv-document-ingestion/quickstart.md`: Scenarios 1–8 end-to-end (RBAC matrix, new-document ingestion, dedup with zero provider calls, corrupt-file isolation, provider-down, Q2=C same-name-new-content coexistence, list/delete/404, initial 20-PDF corpus batch) against `docker compose` with the `pgvector/pgvector:pg15` image; fix only defects found, in `app/services/documents.py` / `app/api/routes/documents.py`
- [ ] T028 [P] Update `README.md`: add the Documents endpoints (`POST /documents/process`, `GET /documents/`, `DELETE /documents/{id}`) to the API list and `UBV_DOCS_RAW_DIR`/`UBV_DOCS_PROCESSED_DIR` to the environment-variables table; note the new `pymupdf`/`tiktoken` dependencies and the `pgvector/pgvector:pg15` compose image
- [ ] T029 Run the complete suite `pytest` (existing chat/users/roles/permissions tests still green — no regressions, SC-008 — plus all new document tests) and verify the migration round-trip `alembic downgrade 0002_semantic_cache_chat_schema` → `alembic upgrade head` on the dev database, confirming `chat_records` survives the downgrade untouched
- [ ] T030 [P] Security/privacy audit of `app/services/documents.py`: structured logs record filename/status/chunks/error category per file but NEVER document text or chunk content (FR-021); scanned filenames are used only as path components under the two configured directories (spaces/accents/parentheses in names like `Informática para la Gestión Social(1).pdf` work, no traversal outside raw/processed); error messages returned in details are human-readable causes without stack traces or provider payloads

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories. Within the phase: T005 → T006 (registration needs the models), T007 needs T005, T008/T009 are independent, T010 needs nothing new but should land before US1 route work
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - **US1 (P1)** must be implemented first in practice: US2/US3/US4/US5 all extend the same service (`app/services/documents.py`) and router (`app/api/routes/documents.py`) built there, so their tasks are sequential on those two files even though each story remains independently testable at its checkpoint
  - US2 (P1) after US1; US3 (P1) after US1 (uses US2's outcome vocabulary); US4 (P1) small and anytime after the US1 route exists; US5 (P2) last, reusing US4's guards
- **Polish (Final Phase)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories. MVP.
- **User Story 2 (P1)**: Depends on US1's pipeline (hash → persist → move) being in place; independently testable via its checkpoint.
- **User Story 3 (P1)**: Depends on US1 (per-file loop) and US2 (outcome statuses); independently testable via its checkpoint.
- **User Story 4 (P1)**: Depends on US1's route existing; independently testable via its checkpoint (processing-endpoint matrix). GET/DELETE rows of the matrix are completed by US5's handlers adopting the same guards.
- **User Story 5 (P2)**: Depends on US1 (documents exist) and US4 (guards); independently testable via its checkpoint.

### Within Each User Story

- Tests (if included) MUST be written and FAIL before implementation
- Models before services
- Services before endpoints
- Core implementation before integration
- Story complete before moving to next priority

### Parallel Opportunities

- Phase 1: T002, T003, T004 are independent [P] tasks (different files); T001 first or parallel
- Phase 2: T008 [P] runs parallel to T005/T007; T009 parallel to all model work; T006 after T005, T007 after T005
- Within each user story, the unit-test file task and the contract-test file task are [P] relative to each other (different files), but they append to files created by the immediately preceding story's test tasks — so test tasks of consecutive stories touching the same test file are sequential, not parallel
- US2's service change (T017), US3's service change (T020) and US5's service additions (T025) all edit `app/services/documents.py`, and T014/T021/T023/T026 all edit `app/api/routes/documents.py`: with a team, assign ONE developer per file at a time (service file and route file can progress in parallel once US1 lands); stories are parallelizable as test-writing + review, sequential as same-file edits

---

## Parallel Example: User Story 1

```bash
# Launch both test tasks for User Story 1 together:
Task: "Unit tests for hashing, chunking, metadata inference in tests/unit/test_document_service.py" (T011)
Task: "Contract test for POST /documents/process happy path in tests/contract/test_documents_api.py" (T012)

# Then implement sequentially on the same feature files:
Task: "Helpers + process_batch happy path in app/services/documents.py" (T013)
Task: "POST /documents/process route in app/api/routes/documents.py" (T014)
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test User Story 1 independently (quickstart Scenarios 2 and 8)
5. Deploy/demo if ready — the corpus ingests in one batch; dedup/failure/RBAC hardening follows

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)
3. Add User Story 2 → Test independently → Deploy/Demo
4. Add User Story 3 → Test independently → Deploy/Demo
5. Add User Story 4 → Test independently → Deploy/Demo
6. Add User Story 5 → Test independently → Deploy/Demo
7. Add Polish (quickstart full run, README, migration round-trip, security audit)
8. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1 (creates `app/services/documents.py` + route) — everyone else waits on this file skeleton
   - Developer B: Tests for US2/US3 written against the contracts while A implements US1
   - Developer C: User Story 4 guards (T023) once the route exists, then User Story 5 handlers + service methods queued behind A on the two shared files
3. Stories complete and integrate independently, one owner per shared file at a time

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
- Cross-story file sharing is the known constraint here: `app/services/documents.py`, `app/api/routes/documents.py`, `tests/unit/test_document_service.py` and `tests/contract/test_documents_api.py` are touched by several stories — sequence those edits (see Dependencies), never edit them concurrently
