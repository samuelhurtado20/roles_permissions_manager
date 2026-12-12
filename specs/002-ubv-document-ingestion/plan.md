# Implementation Plan: UBV Document Ingestion (RAG)

**Branch**: `002-ubv-document-ingestion` (nota: el repo sigue en la rama `implement`; esta planificación no creó rama — ver Completion Report) | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/002-ubv-document-ingestion/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Agregar al servicio FastAPI existente un pipeline de ingesta por lote para los archivos institucionales UBV depositados en `ubv_docs/raw/`: un Administrador invoca `POST /documents/process` y el sistema deduplica por SHA-256, extrae el texto (`.pdf` con PyMuPDF por páginas; `.md`/`.txt` como texto), fragmenta semánticamente (~800 tokens, solape ~100, respetando `Artículo N`/secciones, con `tiktoken`), infiere metadatos (`doc_type`/`nivel_egreso`/`vigente`, Q1=A), genera embeddings en lote con el `OpenAIClient` existente (circuit breaker, `text-embedding-3-small`, 1536 dims), persiste documento+fragmentos en PostgreSQL/pgvector en una sola transacción (migración `0003`, HNSW cosine + GIN español) y solo entonces mueve cada archivo a `ubv_docs/processed/`. Acompañan `GET /documents/` (ADMIN/AUDITOR, paginado) y `DELETE /documents/{id}` (ADMIN, cascada). Decisiones y alternativas en [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.11+ (Dockerfile actual `python:3.11-slim`; desarrollo probado también en 3.14)

**Primary Dependencies**: FastAPI 0.111, SQLAlchemy ≥2.0.40, Alembic 1.13.1, pgvector ≥0.3.0, OpenAI SDK 1.38.0 (existentes); **nuevas**: `pymupdf` (extracción PDF por página) y `tiktoken` (`cl100k_base` para medir tokens del modelo de embeddings) — decisión y alternativas en research Decisions 1–2

**Storage**: PostgreSQL con extensión `vector` (pgvector); tablas nuevas `ubv_documents` y `ubv_document_chunks` (migración `0003_ubv_documents_rag_schema`, sin tocar `chat_records`); archivos en filesystem compartido host/contenedor (`ubv_docs/raw`, `ubv_docs/processed`)

**Testing**: pytest + pytest-asyncio + httpx (patrón actual: `tests/unit`, `tests/contract`, `tests/integration`); el proveedor de IA se mockea en unit/contract (sin llamadas reales ni costo), y el escenario con PDF real queda para validación manual vía [quickstart.md](quickstart.md)

**Target Platform**: Linux server / Docker Compose local (servicio `app` + `db`); la imagen `db` debe proveer la extensión `vector` → se cambia a `pgvector/pgvector:pg15` (research Decision 9)

**Project Type**: web-service — extensión aditiva del micro-servicio FastAPI existente (nuevo router `/documents`, sin tocar el flujo de chat salvo la compatibilidad de esquema)

**Performance Goals**: lote inicial de ~20 documentos en una sola invocación síncrona (la duración total sigue a la latencia del proveedor de embeddings; sin timeout interno nuevo); cero trabajo repetido para duplicados (cortocircuito por hash antes de extraer/embedder); búsquedas posteriores sobre chunks apoyadas por índice HNSW (vectorial) y GIN `spanish` (texto)

**Constraints**: procesamiento solo-ADMIN (403 resto); atomicidad por documento (documento+chunks en una transacción; el archivo no se mueve si la persistencia falla, y una compensación borra lo persistido si el movimiento falla — Decision 6); un solo lote a la vez por proceso (409 si hay otro en curso — Decision 7); dimensiones de embedding fijadas por la configuración existente (1536); no modificar `chat_records` ni el comportamiento del chat (FR-024); ningún secreto nuevo

**Scale/Scope**: ~20 documentos institucionales iniciales y crecimiento manual por depósito de archivos en `raw/`; decenas de documentos y miles de chunks como techo práctico v1 (HNSW/GIN holgados); sin cola de trabajos, sin subida HTTP de archivos y sin OCR en esta versión

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Service Layer Pattern**: ✅ Toda la lógica (escaneo, hash/deduplicación, extracción, chunking, inferencia de metadatos, embeddings en lote vía `OpenAIClient`, persistencia transaccional y movimiento de archivos con compensación) vivirá en un servicio nuevo `app/services/documents.py` (`DocumentIngestionService`, con funciones puras auxiliares testeables en el mismo módulo). La ruta solo autentica/autoriza, delega y serializa con `response_model`, replicando el patrón de `ChatService`/`UserService`. El lock anti-concurrencia es de módulo (singleton, como `rate_limiter`) porque las rutas instancian el servicio por request. La extracción/chunking se resuelve dentro del servicio y no en helpers de ruta.
- **II. Model-Driven Database with Alembic Migrations**: ✅ Modelos nuevos `UbvDocument`/`UbvDocumentChunk` en `app/models/document.py` heredando `Base`, registrados en `app/models/__init__.py` y en `alembic/env.py`; esquema aplicado exclusivamente por la migración `0003_ubv_documents_rag_schema` (escrita siguiendo el patrón de `0002`, incluidos los índices HNSW/GIN vía `op.execute`, sin crear/borrar la extensión `vector`). Ningún DDL manual fuera de la migración.
- **III. Schema Validation with Pydantic**: ✅ Schemas nuevos en `app/schemas/document.py` (`BatchProcessDetail`, `BatchProcessResponse`, `DocumentOut`, `DocumentListResponse`); cada handler declara `response_model` y nunca devuelve instancias ORM crudas.
- **IV. RESTful Route Conventions**: ✅ Router nuevo `app/api/routes/documents.py` con prefijo `/documents` y tag `documents`, registrado en `app/main.py`: `POST /documents/process` (200 con resumen de lote, según contrato del solicitante), `GET /documents/` (paginado), `DELETE /documents/{document_id}` (204; 404 si no existe), con la matriz 401/403 de la spec y `409`/`503` documentados en [contracts/documents-api.md](contracts/documents-api.md).
- **V. Environment-Based Configuration**: ✅ Nuevas claves en `app/core/config.py` vía `pydantic_settings.BaseSettings` con defaults documentados: `UBV_DOCS_RAW_DIR=ubv_docs/raw`, `UBV_DOCS_PROCESSED_DIR=ubv_docs/processed`, más constantes del pipeline (`CHUNK_SIZE_TOKENS=800`, `CHUNK_OVERLAP_TOKENS=100`, `EMBEDDING_BATCH_SIZE=100`); reflejadas en `.env.example`. Sin secretos nuevos ni hardcodeados.

**Post-design re-check (Phase 1)**: ✅ Sin violaciones. Los desvíos respecto a la lectura ingenua del pedido están justificados en Complexity Tracking y research (semántica de filas `failed`/duplicados, compensación de movimiento, imagen `pgvector`), ninguno contradice principio alguno: se mantiene service-layer, migraciones como única vía de esquema, validación Pydantic, rutas REST y configuración por entorno.

## Project Structure

### Documentation (this feature)

```text
specs/002-ubv-document-ingestion/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/
│   └── documents-api.md # Phase 1 output (/speckit-plan command)
├── checklists/
│   └── requirements.md  # Quality checklist (/speckit-specify output)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
app/
├── api/
│   ├── deps.py                 # sin cambios (get_db ya existe en app/db/session.py)
│   └── routes/
│       ├── documents.py        # NUEVO: POST /documents/process, GET /documents/, DELETE /documents/{id}
│       └── ...                 # chat.py, users.py, roles.py, permissions.py, openai.py intactos
├── core/
│   └── config.py               # + UBV_DOCS_RAW_DIR, UBV_DOCS_PROCESSED_DIR, constantes de chunking/batch
├── db/
│   └── session.py              # sin cambios (get_db reutilizado)
├── main.py                     # + registro del router documents
├── models/
│   ├── document.py             # NUEVO: UbvDocument, UbvDocumentChunk, enums DocType/NivelEgreso/DocumentStatus
│   └── __init__.py             # + exports de los modelos nuevos
├── schemas/
│   └── document.py             # NUEVO: BatchProcessDetail/Response, DocumentOut, DocumentListResponse
├── services/
│   ├── documents.py            # NUEVO: DocumentIngestionService (+ helpers puros: hash, extracción, chunking, inferencia; lock de lote de módulo)
│   ├── openai_client.py        # + generate_embeddings_batch() sobre el circuit breaker existente
│   └── ...                     # resto intacto
└── utils/
    └── auth.py                 # sin cambios (get_current_user + chequeo de rol en ruta, patrón de chat)

alembic/
├── env.py                      # + import de app.models.document
└── versions/
    └── 0003_ubv_documents_rag_schema.py   # NUEVO

tests/
├── unit/
│   └── test_document_service.py        # NUEVO: hash/dedup, chunking, inferencia, aislamiento de fallos (proveedor mockeado)
├── contract/
│   └── test_documents_api.py           # NUEVO: matriz RBAC 401/403, resumen 200, 404, paginación
└── integration/
    └── test_documents_full.py          # NUEVO: flujo completo raw→processed con proveedor mockeado; chat sin regresión

.env.example                    # + UBV_DOCS_RAW_DIR / UBV_DOCS_PROCESSED_DIR
docker-compose.yml              # db: pgvector/pgvector:pg15; + montaje explícito ./ubv_docs:/app/ubv_docs
requirements.txt                # + pymupdf, tiktoken
ubv_docs/
├── raw/                        # entrada (corpus inicial: 20 PDF ya presentes)
└── processed/                  # destino de archivos ingeridos/duplicados
```

**Structure Decision**: Se extiende la estructura single-project existente sin crear paquetes ni servicios nuevos paralelos: un router, un schema, un modelo y un servicio por esta feature, siguiendo la convención de una capacidad = un router + un servicio en `app/services/` (como `chat.py`/`ChatService` para la feature anterior), con la migración Alembic siguiente (`0003`) y tests en las tres capas ya usadas por el proyecto. La única modificación a código existente fuera de registros/configuración es la extensión aditiva `generate_embeddings_batch()` en `OpenAIClient` y el cambio de imagen de base de datos en Compose (Decision 9).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**
> Sin violaciones de la constitution. Se documentan los desvíos respecto a la interpretación literal del pedido y su justificación:

| Deviation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| `skipped_duplicate` no persiste fila; unicidades **parciales** por `status='processed'` (research Decision 5) | Una fila por duplicado duplicaría documentos en el listado y violaría las unicidades de nombre/hash; las unicidades totales impedirían tanto los reintentos tras `failed` como la coexistencia Q2=C | Unicidades simples sobre `filename`/`content_hash`: bloquean reintentos válidos tras un fallo y la carga independiente de una nueva versión con el mismo nombre |
| Compensación (borrar documento+chunks) si falla el movimiento del archivo tras el commit (Decision 6) | No hay transacción conjunta DB+filesystem; sin compensar, un documento figuraría `processed` con el archivo todavía en `raw/` (viola FR-018/SC-002) | Marcar error en el resumen pero dejar el documento procesado: el próximo lote no encuentra el archivo en `raw/` y el error se pierde silenciosamente |
| Imagen `db` cambia a `pgvector/pgvector:pg15` (Decision 9) | `postgres:15-alpine` no incluye la extensión `vector`; sin esto, `docker compose up` en un entorno nuevo no puede aplicar ni `0002` ni `0003` | Mantener la imagen y documentar una instalación manual de la extensión dentro del contenedor: frágil y no reproducible |
| Lock de lote con rechazo `409` en vez de esperar (Decision 7) | Un lote tarda minutos y consume embeddings pagos; esperar en silencio arriesga timeouts del cliente y trabajo duplicado | Cola de trabajos o espera bloqueante: la primera agrega infraestructura fuera de alcance; la segunda esconde la contención |
