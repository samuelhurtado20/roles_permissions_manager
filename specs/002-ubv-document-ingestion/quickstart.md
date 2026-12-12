# Quickstart: UBV Document Ingestion (RAG)

Feature: `002-ubv-document-ingestion` · Prerequisites: [data-model.md](data-model.md) · Contrato: [contracts/documents-api.md](contracts/documents-api.md)

Guía de validación end-to-end. No incluye código de implementación: solo preparación, ejecución y resultados esperados de cada escenario.

## Prerequisites

1. Dependencias instaladas (`pip install -r requirements.txt`), incluyendo las nuevas de esta feature: `pymupdf` (extracción PDF) y `tiktoken` (conteo de tokens).
2. PostgreSQL con la extensión `vector` disponible. Con Docker Compose esto exige la imagen `pgvector/pgvector:pg15` para el servicio `db` (research Decision 9); luego `docker compose up -d db`.
3. Migraciones aplicadas hasta head (incluye `0003_ubv_documents_rag_schema` sin tocar `chat_records`):
   ```bash
   alembic upgrade head
   alembic current   # debe mostrar 0003_ubv_documents_rag_schema (head)
   ```
4. `.env` con `OPENAI_API_KEY`, `DATABASE_URL`, `SECRET_KEY` y las carpetas de esta feature (valores por defecto si se omiten):
   ```env
   UBV_DOCS_RAW_DIR=ubv_docs/raw
   UBV_DOCS_PROCESSED_DIR=ubv_docs/processed
   ```
5. Servidor en ejecución: `uvicorn app.main:app --reload` (API en `http://localhost:8000`, docs en `/docs`).
6. Tokens JWT de prueba (firmados con `SECRET_KEY`, mismo mecanismo que usa el chat). Patrón existente del proyecto:
   ```python
   from app.utils.auth import create_access_token
   admin  = create_access_token({"sub": 1, "role": "ADMIN", "name": "Admin", "email": "admin@ubv.test"})
   auditor = create_access_token({"sub": 2, "role": "AUDITOR", "name": "Auditor", "email": "auditor@ubv.test"})
   standard = create_access_token({"sub": 3, "role": "STANDARD", "name": "Std", "email": "std@ubv.test"})
   ```

## Scenario 1 — RBAC: solo ADMIN procesa

- `POST /documents/process` con token STANDARD (y GUEST/AUDITOR) → **403**. Con token ADMIN y carpeta vacía → **200** con resumen en cero. Sin header `Authorization` → **401**.
- Esperado (spec US4): ningún archivo se mueve ni se crea registro en los casos 401/403.

## Scenario 2 — Ingesta de un documento nuevo

1. Crear un archivo de texto pequeño con estructura de reglamento (encabezados `Artículo 1`, `Artículo 2`, …) en `ubv_docs/raw/` (o usar un PDF real del corpus, p. ej. `REGLAMENTO DISCIPLINARIO ESTUDIANTIL.pdf`).
2. `POST /documents/process` con token ADMIN →
   - **200** con `processed: 1` y detalle `status: "processed"`, `chunks_created > 0`, `moved_to` apuntando a `ubv_docs/processed/<archivo>`.
   - El archivo ya no está en `raw/` y sí en `processed/`.
3. `GET /documents/` con token ADMIN o AUDITOR → el documento aparece con `doc_type`, `nivel_egreso`, `vigente`, `total_chunks` coincidente con `chunks_created` y `status: "processed"`.

## Scenario 3 — Deduplicación por contenido (sin consumir IA)

1. Copiar el archivo ya procesado desde `processed/` de vuelta a `raw/` (mismo contenido, cualquier nombre).
2. `POST /documents/process` (ADMIN) → detalle `status: "skipped_duplicate"`, `chunks_created: 0`, archivo movido a `processed/`.
3. Verificar en el listado que **sigue existiendo un solo** documento para ese contenido (sin fila duplicada) — la deduplicación cortocircuita antes de embeddings (FR-008, FR-009).

## Scenario 4 — Fallo aislado: archivo corrupto no detiene el lote

1. Depositar en `raw/` un `.pdf` corrupto (bytes aleatorios con extensión `.pdf`) **y** un `.txt` válido nuevo.
2. `POST /documents/process` (ADMIN) → **200**: el `.txt` figura `processed`; el corrupto figura `failed` con `error` legible y `moved_to: null`.
3. El corrupto **permanece en `raw/`**; el válido está en `processed/`. `GET /documents/` muestra además una fila `failed` para el corrupto con su `error_message`. Corregir/reemplazar el archivo y reprocesar → se procesa con éxito (un `failed` previo nunca bloquea, FR-009).

## Scenario 5 — Proveedor de IA no disponible

1. Reiniciar la API con `OPENAI_API_KEY` inválida (o simular el fallo en pruebas automatizadas) y depositar un documento nuevo en `raw/`.
2. `POST /documents/process` (ADMIN) → el documento figura `failed` con error del proveedor/circuit breaker, **permanece en `raw/`** y no verificas fragmentos parciales suyos en el listado.
3. Restaurar la clave válida y reprocesar → `processed` sin limpieza manual.

## Scenario 6 — Mismo nombre, contenido distinto (Q2=C)

1. Procesar un archivo `reglamento.pdf` (versión 1). Luego depositar en `raw/` otro `reglamento.pdf` con contenido distinto.
2. `POST /documents/process` (ADMIN) → el segundo figura `processed` como documento **independiente**; en el listado coexisten ambos (el nuevo con nombre registrado sufijado `reglamento_<marca-de-tiempo>.pdf`), y el primero conserva sus fragmentos intactos.

## Scenario 7 — Consulta, retiro y errores de gestión (US5)

1. `GET /documents/?limit=5&offset=0` con AUDITOR → **200** paginado (`records/total/page/pages`).
2. `DELETE /documents/{id}` con STANDARD → **403**; con ADMIN → **204**; el documento desaparece del listado y sus fragmentos dejan de ser consultables.
3. Repetir el `DELETE` con el mismo id → **404**.
4. `GET /documents/` con STANDARD → **403**.

## Scenario 8 — Corpus inicial completo

1. Con los 20 PDF reales en `ubv_docs/raw/`, una sola invocación `POST /documents/process` (ADMIN) → resumen con `total_found: 20` y detalle por archivo; los exitosos quedan en `processed/` y los fallidos (p. ej. escaneados sin texto) permanecen en `raw/` identificados con su causa (SC-001/SC-002 de la spec). Los totales concilian: `processed + skipped_duplicate + failed = total_found`.

## Regression check

- El flujo de chat existente sigue operativo tras la migración `0003`: `POST /chat/` con un usuario válido responde igual que antes (caché o generación), sin errores de esquema (SC-008).
- Suite existente: `pytest` — los tests previos de chat/usuarios/roles/permisos siguen verdes; los nuevos de documentos viven en `tests/unit`, `tests/contract` e `tests/integration` siguiendo el patrón actual.
