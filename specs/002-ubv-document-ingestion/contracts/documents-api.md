# API Contract: Documents (UBV Ingestion)

Feature: `002-ubv-document-ingestion` · Date: 2026-12-11 · Spec: [spec.md](../spec.md) · Data model: [data-model.md](../data-model.md)

Router: `app/api/routes/documents.py`, prefijo `/documents`, tag `documents` (Constitution IV). Todos los endpoints exigen `Authorization: Bearer <JWT>` (patrón existente `get_current_user`); sin token válido → `401`.

## Authorization matrix

| Endpoint | ADMIN | AUDITOR | STANDARD | GUEST | Sin auth |
|----------|-------|---------|----------|-------|----------|
| `POST /documents/process` | ✅ | 403 | 403 | 403 | 401 |
| `GET /documents/` | ✅ | ✅ | 403 | 403 | 401 |
| `DELETE /documents/{document_id}` | ✅ | 403 | 403 | 403 | 401 |

El rol se lee del claim del JWT (comportamiento actual de `get_current_user`); el chequeo es `role.name == "ADMIN"` (y `AUDITOR` en el listado), mismo patrón que `DELETE /chat/{record_id}`.

## POST /documents/process

Dispara la ingesta por lote de la carpeta de entrada configurable (`UBV_DOCS_RAW_DIR`, default `ubv_docs/raw`). No recibe cuerpo. Procesa cada archivo encontrado (`.pdf`, `.md`, `.txt`) de forma aislada y siempre responde el resumen completo del lote.

**200 OK** — resumen del lote (los contadores concilian siempre: `total_found = processed + skipped_duplicate + failed`):

```json
{
  "total_found": 10,
  "processed": 7,
  "skipped_duplicate": 2,
  "failed": 1,
  "details": [
    {
      "filename": "reglamento.pdf",
      "status": "processed",
      "chunks_created": 24,
      "moved_to": "ubv_docs/processed/reglamento.pdf",
      "error": null
    },
    {
      "filename": "reglamento (1).pdf",
      "status": "skipped_duplicate",
      "chunks_created": 0,
      "moved_to": "ubv_docs/processed/reglamento (1).pdf",
      "error": null
    },
    {
      "filename": "corrupto.pdf",
      "status": "failed",
      "chunks_created": 0,
      "moved_to": null,
      "error": "No se pudo extraer texto del PDF"
    }
  ]
}
```

Semántica por archivo (`status`):

- `processed`: extraído, fragmentado, embeddings generados, documento+chunks persistidos en una transacción y archivo movido a la carpeta de procesados. `moved_to` es la ruta final real (puede llevar sufijo si el nombre registrado colisionó, Q2=C, o si ya existía un archivo destino con ese nombre: sufijo de marca de tiempo, nunca sobreescritura silenciosa). `chunks_created > 0`.
- `skipped_duplicate`: la huella SHA-256 ya existe como documento `processed`. Sin extracción, sin embeddings, sin fragmentos ni fila nueva; el archivo se mueve a procesados. `chunks_created = 0`.
- `failed`: cualquier fallo (extensión no soportada, archivo vacío/sin texto extraíble, error del proveedor de IA — incluido circuit breaker abierto —, error de base de datos, o fallo al mover tras el commit con compensación aplicada). El archivo **permanece en la carpeta de entrada**, no quedan fragmentos parciales, `error` trae la causa legible y `moved_to` es `null`. No detiene el resto del lote.

Otros códigos:

- `401` — sin autenticación válida. `403` — rol distinto de ADMIN; en ambos casos no se toca ningún archivo ni registro.
- `409 Conflict` — ya hay otro lote en curso en este proceso: `{"detail": "Ya hay un procesamiento de documentos en curso"}` (research Decision 7).
- `503` — la carpeta de entrada no existe o no es legible (error de configuración, sin efectos secundarios). Ojo: carpeta existente pero vacía es `200` con resumen en cero.
- Errores por archivo nunca cambian el 200 del lote; solo un fallo al *abrir el propio lote* (escaneo) produce 503.

## GET /documents/

Listado paginado de documentos registrados (procesados y fallidos persistidos; los duplicados omitidos figuran como su documento canónico `processed`), ordenados por `processed_at` descendente. Roles: ADMIN, AUDITOR.

Query params (misma convención que `GET /chat/history`): `limit` (default 20, máx. 100), `offset` (default 0).

**200 OK**:

```json
{
  "records": [
    {
      "id": "9b1a2c3d-0000-4000-8000-000000000001",
      "filename": "reglamento.pdf",
      "doc_type": "reglamento",
      "nivel_egreso": "General",
      "vigente": true,
      "total_chunks": 24,
      "status": "processed",
      "error_message": null,
      "processed_at": "2026-12-11T15:30:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "pages": 1
}
```

`403` para STANDARD/GUEST; `401` sin autenticación.

## DELETE /documents/{document_id}

Elimina el documento y todos sus fragmentos en cascada (FR-023). Solo ADMIN. No borra el archivo físico en la carpeta de procesados (decisión documentada en Assumptions de la spec).

- **204 No Content** — eliminado.
- `403` — rol no administrador. `404` — `document_id` inexistente. `401` — sin autenticación.

## Schemas (Constitution III)

`app/schemas/document.py`: `BatchProcessDetail`, `BatchProcessResponse` (respuesta de `POST /process`), `DocumentOut`, `DocumentListResponse` (misma forma envolvente `records/total/page/pages` que `ChatHistoryResponse`). Todos los handlers declaran `response_model`. Las rutas no contienen SQLAlchemy ni llamadas al proveedor: delegan en el servicio de documentos (Constitution I).
