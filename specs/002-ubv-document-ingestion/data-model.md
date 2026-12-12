# Data Model: UBV Document Ingestion (RAG)

Feature: `002-ubv-document-ingestion` · Date: 2026-12-11 · Spec: [spec.md](spec.md) · Research: [research.md](research.md)

Migración Alembic nueva: **`0003_ubv_documents_rag_schema`** (`down_revision = 0002_semantic_cache_chat_schema`). No altera `chat_records` ni ningún esquema existente (FR-024). Todo cambio de esquema va por esta migración (Constitution II); `alembic/env.py` debe importar el nuevo modelo para autogeneración futura.

## Entities

### UBVDocument (`ubv_documents`)

Documento institucional intentado/ingestido. Una fila por documento canónico procesado y una por intento fallido de archivo soportado (ver research Decision 5); los duplicados omitidos no tienen fila propia.

| Field | Type | Constraints / notes |
|-------|------|---------------------|
| `id` | UUID | PK, `gen_random_uuid()` (mismo patrón que `chat_records.id`) |
| `filename` | String(512) | Nombre **registrado** (único entre procesados, ver índices). En colisión de nombre con contenido distinto lleva sufijo de marca de tiempo (Q2=C). En filas `failed` conserva el nombre original del archivo |
| `content_hash` | String(64) | SHA-256 hex del archivo completo. Único entre procesados (índice parcial); índice normal para lookupFR-007 |
| `doc_type` | Enum `DocType` | `reglamento \| rubrica \| tramite \| guia_pfg \| tesis_referencia`. Inferido (research Decision 10); `failed` por parseo puede llevar el valor inferido del nombre o `tramite` si ni el nombre clasificó |
| `nivel_egreso` | Enum `NivelEgreso` | `TSU \| Licenciado \| Ambos \| General`, default `General` |
| `vigente` | Boolean | Default `true`; `false` solo ante marcador explícito de derogación (Decision 10) |
| `total_chunks` | Integer | `>= 0`; cantidad de fragmentos persistidos (0 en filas `failed`) |
| `status` | Enum `DocumentStatus` | Valores **persistidos**: `processed`, `failed`. (`skipped_duplicate` es solo vocabulario del resumen/log — no se persiste fila; Decision 5) |
| `error_message` | Text, nullable | Causa legible del fallo (parseo, sin texto, proveedor de IA, base de datos, movimiento); `null` cuando `processed` |
| `processed_at` | DateTime(tz) | `server_default now()` — momento del intento/procesamiento |
| `created_at` / `updated_at` | DateTime(tz) | Patrón existente (`func.now()`, `onupdate`) |

**Relationships**: `chunks` 1-N hacia UBVDocumentChunk con `ON DELETE CASCADE` a nivel FK (el borrado de un documento elimina sus fragmentos: FR-023), más `cascade="all, delete-orphan"` en la relación ORM.

**Indexes / uniqueness**:

- `UNIQUE (content_hash) WHERE status = 'processed'` — índice único parcial: una huella solo puede estar procesada una vez; reintentos tras `failed` no colisionan.
- `UNIQUE (filename) WHERE status = 'processed'` — índice único parcial sobre el nombre registrado (el sufijo de Q2=C garantiza que el nombre registrado nunca colisiona entre procesados).
- `INDEX (status, processed_at DESC)` — soporte del listado paginado ordenado por fecha descendente (FR-022).

**State transitions** (persistidas):

```text
(intento nuevo) ──extracción+chunks+embeddings+commit OK──► processed
(intento nuevo) ──cualquier fallo anterior al commit──────► failed   (transacción separada best-effort; error_message poblado)
processed       ──fallo al mover el archivo tras commit───► (compensación) fila borrada + nueva fila failed
processed       ──DELETE /documents/{id} (ADMIN)──────────► (fila y chunks eliminados en cascada)
skipped_duplicate: estado transitorio del resumen — no persiste fila nueva; la fila processed existente es la canónica
```

### UBVDocumentChunk (`ubv_document_chunks`)

Fragmento ordenado y buscable del contenido de un documento.

| Field | Type | Constraints / notes |
|-------|------|---------------------|
| `id` | UUID | PK, `gen_random_uuid()` |
| `document_id` | UUID FK → `ubv_documents.id` | `ON DELETE CASCADE`, `nullable=False`, indexado |
| `chunk_index` | Integer | `>= 0`, orden de aparición dentro del documento; único por documento (`UNIQUE(document_id, chunk_index)`) |
| `content` | Text | Texto del fragmento (no vacío) |
| `metadata_json` | JSONB | Claves (spec FR-012): `page` (int, página inicial 1-based), `section` (string\|null: último `Título`/`Capítulo`/encabezado detectado), `articulo` (string\|null, p. ej. `"Artículo 12"`), `filename` (nombre registrado), `vigente` (bool, copia del documento), `nivel_egreso` (string, copia del documento) |
| `embedding` | `vector(1536)` | Generado con el modelo ya configurado (`text-embedding-3-small`, `EMBEDDING_DIMENSIONS=1536`); validado en el servicio antes de persistir |
| `created_at` / `updated_at` | DateTime(tz) | Patrón existente |

**Indexes**:

- HNSW sobre `embedding` con `vector_cosine_ops` (búsqueda semántica; Decision 8).
- GIN de expresión sobre `to_tsvector('spanish', content)` (búsqueda de texto completo en español; FR-015).
- `UNIQUE(document_id, chunk_index)` e índice sobre `document_id` (vía FK/unique compuesto).

## Validation Rules (service level, Constitution I/III)

- Ningún fragmento se persiste si su embedding tiene dimensión ≠ 1536 (configurada) — el documento completo queda `failed`.
- `total_chunks` persistido debe igualar el número de fragmentos insertados en la misma transacción; si no, rollback.
- Archivo vacío o sin texto extraíble → `failed` sin fragmentos (no es un documento con 0 chunks "procesado").
- El nombre registrado nunca colisiona con un `processed` existente: si el nombre original está ocupado por otro `processed` (distinta huella, pues igual huella ya habría cortocircuitado como duplicado), se registra con sufijo `_<YYYYMMDDTHHMMSS>` antes de la extensión.
- Metadatos inferidos según la tabla de Decision 10 (normalización NFKD sin tildes; precedencia nombre → primeros ~3000 caracteres).

## Migration 0003 outline

`upgrade()`: crear tipos enum (`ubv_document_doc_type`, `ubv_document_nivel_egreso`, `ubv_document_status`), tabla `ubv_documents` (+ índices parciales únicos y de listado), tabla `ubv_document_chunks` (+ unique compuesto, HNSW, GIN). **No** crea ni borra la extensión `vector` (pertenece a `0002`; Decision 8/9).

`downgrade()`: eliminar índices, tablas y tipos enum de esta feature, en ese orden inverso; no toca `chat_records` ni la extensión.

## ORM models (Constitution II)

- `app/models/document.py`: `UbvDocument`, `UbvDocumentChunk`, enums `DocType`, `NivelEgreso`, `DocumentStatus`; `__tablename__` en plural snake_case; registrados en `app/models/__init__.py` y en los imports de `alembic/env.py`.
- Nota de naming: se evita el nombre `Document` a secas para no colisionar conceptualmente con futuros modelos genéricos; el prefijo `Ubv` refleja el dominio y el nombre de tablas pedido por el solicitante.
