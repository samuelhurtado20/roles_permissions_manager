# Research: UBV Document Ingestion (RAG)

Feature: `002-ubv-document-ingestion` · Date: 2026-12-11 · Spec: [spec.md](spec.md)

Todas las incógnitas técnicas del plan se resuelven aquí. Base verificada en el repo: FastAPI + SQLAlchemy 2.x + Alembic, `chat_records` con `pgvector` (migración `0002`), `OpenAIClient` con circuit breaker (embeddings de un solo texto), autenticación JWT existente (`get_current_user`), patrón service/schema/route de la constitution, y `ubv_docs/raw/` con el corpus inicial real (20 PDF, nombres con espacios/tildes/paréntesis).

## Decision 1: Extracción de texto de PDF con PyMuPDF, por página

- **Decision**: Nueva dependencia `pymupdf` (PyMuPDF). Extraer texto página por página (`page.get_text()`) conservando el número de página (1-based) de cada bloque de texto; ese número alimenta `metadata_json.page`. `.md`/`.txt` se leen como texto (UTF-8 estricto con fallback a Latin-1, frecuente en documentos institucionales legados).
- **Rationale**: El corpus UBV es mayormente PDF con texto nativo (reglamentos escaneados como imagen quedan como `failed`: sin texto extraíble, OCR fuera de alcance). PyMuPDF es rápido, preserva saltos de línea y orden de lectura razonablemente, expone páginas explícitas y tiene wheels para Python 3.11 (Dockerfile actual). Los encabezados `Artículo N`/`Capítulo` sobreviven como texto, que es lo que necesita el chunker (Decision 2).
- **Alternatives considered**:
  - `pypdf`: puro Python, sin dependencias nativas, pero peor orden de lectura y sin manejo de layout/tablas; rechazado por calidad de extracción en tablas (p. ej. tabla de prelaciones y aranceles del corpus).
  - `pymupdf4llm` (Markdown): mejor conversión de tablas/encabezados a Markdown, pero agrega una capa de conversión cuya salida por página hay que re-mapear a metadatos; costo/complejidad injustificada para reglamentos textuales en v1. Queda como mejora futura si las tablas resultan ilegibles tras la extracción plana.

## Decision 2: Chunking semántico con tiktoken; artículos primero, ventana de tokens después

- **Decision**: Nueva dependencia `tiktoken` (`cl100k_base`, la tokenización de `text-embedding-3-small`). Algoritmo determinista sobre segmentos `(page, text)` extraídos por página:
  1. Segmentar cada página por límites de sección/artículo detectados por regex (`Artículo \d+`, `Capítulo …`, `Título …`, encabezados Markdown `#` en `.md`).
  2. Acumular segmentos pequeños consecutivos hasta ~800 tokens, **sin fusionar** a través de un nuevo `Artículo`/`Capítulo` (la fusión entre artículos destruiría `metadata.articulo`).
  3. Segmentos que superan ~800 tokens: dividir en ventana de tokens con solape de ~100, cortando preferentemente en el límite de párrafo/oración más cercano al objetivo.
  4. Cada chunk resultante conserva: `page` = página inicial, `section` = último encabezado/capítulo/título detectado (o `null`), `articulo` = `Artículo N` inicial si aplica (o `null`), `filename` = nombre registrado, `vigente`, `nivel_egreso`.
- **Rationale**: Los reglamentos se citan por artículo; un chunker ciego por tokens partiría artículos y mezclaría metadatos, degradando las citas RAG. `tiktoken` mide tokens reales del modelo de embeddings (la aproximación "4 caracteres/token" es inexacta en español). El objetivo 800/100 viene de la spec del solicitante.
- **Alternatives considered**:
  - Ventana fija de caracteres: simple pero inconsistente con el límite de tokens del modelo de embeddings.
  - Chunker semántico por similitud de embeddings: requiere embeddings antes de trocear (huevo/gallina) y es no determinista; rechazado para v1.
  - Chunking solo por artículo sin límite de tamaño: artículos muy largos excederían el contexto útil y el límite de entrada de embeddings.

## Decision 3: Embeddings en lote extendiendo el cliente existente (circuit breaker intacto)

- **Decision**: Agregar `OpenAIClient.generate_embeddings_batch(texts)` que: verifica el circuit breaker antes de cada lote, envía lotes de hasta 100 textos por request (muy por debajo del máximo de la API), ordena la respuesta por el campo `index`, registra éxito/fallo en el mismo circuit breaker y propaga `RuntimeError` igual que los métodos actuales. El servicio valida que cada vector tenga 1536 dimensiones (`EMBEDDING_DIMENSIONS`); una dimensión distinta aborta el documento como `failed`.
- **Rationale**: Reutiliza la protección ya probada (FR-014/FR-027) sin duplicar lógica de resiliencia; lotes de 100 acotan el costo de reintento ante un fallo parcial y evitan timeouts de requests gigantes. El método individual existente queda intacto para el chat.
- **Alternatives considered**:
  - Lotes máximos de la API (2048): un timeout a mitad obligaría a regenerar trabajo enorme; rechazado.
  - Llamadas individuales reinyectadas en un loop: 24+ round-trips por documento (redundante con el patrón batch del proveedor).
  - Cliente/embeddings nuevo fuera de `OpenAIClient`: violaría la reutilización exigida por el solicitante y duplicaría el circuit breaker.

## Decision 4: Deduplicación por SHA-256 antes de extraer; lookup solo de procesados

- **Decision**: Calcular SHA-256 leyendo el archivo por streaming (bloques de 1 MiB), **antes** de extraer texto o llamar a embeddings. Si existe un `ubv_documents` con ese `content_hash` y `status='processed'`, el archivo es `skipped_duplicate`: no se extrae, no se embebe, no se crean fragmentos (ni fila nueva), y se mueve a procesados. Intentos previos `failed` nunca bloquean un reintento (FR-009).
- **Rationale**: La huella es lo único que prueba identidad de contenido; dos nombres distintos con igual contenido (presentes en el corpus, p. ej. `Informatica para la Gestion Social.pdf` y `... (1).pdf`) deben deduplicarse por contenido, no por nombre. Hacer el chequeo primero ahorra extracción y tokens.
- **Alternatives considered**: deduplicar por `filename` (frágil: el mismo reglamento renombrado se reprocesaría pagando embeddings) y deduplicar tras extraer (inútil: ya se gastó el trabajo).

## Decision 5: Semántica de persistencia — filas para procesados y fallidos; duplicados solo en resumen/logs

- **Decision**: `ubv_documents` persiste: (a) documentos `processed` (canónicos, con fragmentos); (b) intentos `failed` de archivos soportados (con `error_message`, `total_chunks=0`), insertados en transacción separada *best-effort* tras el rollback del intento. Los `skipped_duplicate` **no** crean fila: el registro canónico ya existe y es el `processed` original. Unicidades parciales solo sobre filas procesadas: `UNIQUE(content_hash) WHERE status='processed'` y `UNIQUE(filename) WHERE status='processed'`.
- **Rationale**: Filas `skipped_duplicate` duplicarían documentos en el listado (un mismo reglamento aparecería dos veces, una inactiva pero confusa) y chocarían con las unicidades. Las filas `failed` sí aportan auditoría (qué se intentó, cuándo y por qué falló) sin bloquear reintentos, porque la unicidad parcial las excluye. Los archivos de extensión no soportada no crean fila: no son documentos intentados, solo hallazgos del escaneo que se informan en el resumen.
- **Alternatives considered**:
  - No persistir fallos: se pierde la trazabilidad que la spec pide mostrar en el listado (`status`, `error_message`); rechazado.
  - Persistir también duplicados con sufijo de nombre: contamina el corpus con documentos-fantasma sin fragmentos; rechazado.

## Decision 6: Atomicidad DB+filesystem — commit primero, mover después, compensar si el movimiento falla

- **Decision**: Por documento nuevo: generar embeddings → insertar documento+chunks en **una** transacción SQLAlchemy y commit → mover el archivo a procesados (creando el directorio si falta; sufijo de marca de tiempo si el destino existe). Si el movimiento falla tras el commit, se ejecuta una transacción compensatoria que borra documento+chunks (cascada) y persiste la fila `failed`; el archivo permanece en `raw/` y el detalle reporta `failed` con el error de movimiento.
- **Rationale**: No existe transacción conjunta base de datos + filesystem. El orden commit→move garantiza que nunca se mueve un archivo sin datos persistidos (FR-016). La compensación restablece el invariante observable de FR-018 (ningún documento figura procesado sin ubicación final informada) usando el mismo mecanismo de cascada del borrado (FR-023).
- **Alternatives considered**:
  - Mover primero y persistir después: una caída entre ambos dejaría el archivo en procesados sin datos y sin rastro en `raw/`; rechazado.
  - Dejar el documento procesado y reportar el error de movimiento como advertencia: el lote siguiente ya no ve el archivo en `raw/`, el error se pierde y el invariante de la spec (SC-002) se rompe; rechazado.

## Decision 7: Concurrencia del lote — lock de proceso con rechazo 409, más unicidades parciales como respaldo

- **Decision**: Un `threading.Lock` a nivel de módulo en el servicio de documentos (mismo patrón *singleton* que el `rate_limiter` existente) serializa la invocación completa del lote. Si otro lote está en curso, la segunda invocación responde **409 Conflict** ("ya hay un procesamiento en curso") sin tocar archivos ni datos. Como respaldo, las unicidades parciales de Decision 5 impiden duplicados aun ante un segundo proceso (p. ej. dos workers) — en ese caso el perdedor recibe `failed` por violación de unicidad y su archivo permanece en `raw/`.
- **Rationale**: Un lote consume minutos y tokens pagos; encolar una segunda invocación idéntica es trabajo duplicado. 409 es observable y accionable por el Administrador a diferencia de una espera silenciosa que puede agotar timeouts del cliente. El despliegue actual es un único proceso Uvicorn, donde el lock de proceso basta; las unicidades parciales cubren el caso multi-proceso sin complejidad adicional.
- **Alternatives considered**:
  - `asyncio.Lock` por instancia de servicio: las rutas instancian el servicio por request (patrón actual), así que el lock moriría con cada instancia; debe ser de módulo.
  - Cola de trabajos (Celery/RQ): fuera de alcance v1 (spec: sin colas); el endpoint síncrono por lote es suficiente para ~20 documentos.

## Decision 8: Índices — HNSW para vectores (cosine) + GIN para texto en español

- **Decision**: En `ubv_document_chunks`: índice HNSW sobre `embedding` con `vector_cosine_ops` (parámetros por defecto m=16/ef_construction=64) e índice GIN de expresión `to_tsvector('spanish', content)`. No se toca el índice ivfflat existente de `chat_records`.
- **Rationale**: La tabla nace vacía: el índice ivfflat necesita datos representativos para entrenar listas (con `lists=100` y pocas filas, el recall inicial es pobre), mientras HNSW se construye incrementalmente con buen recall desde el primer documento. La búsqueda híbrida (vectorial + texto completo) es requisito del solicitante (FR-015) y el español exige la configuración `spanish` del índice GIN.
- **Alternatives considered**:
  - ivfflat como en `chat_records`: consistencia con lo existente, pero recall degradado en una tabla joven y necesidad de reentrenar al crecer. Se reserva como alternativa si HNSW resultara excesivo en memoria para el volumen real (irrelevante a escala UBV).

## Decision 9: La imagen Postgres actual no trae pgvector — cambiar a `pgvector/pgvector:pg15`

- **Decision**: En `docker-compose.yml`, la imagen del servicio `db` pasa de `postgres:15-alpine` a `pgvector/pgvector:pg15` (misma major PG15, incluye la extensión `vector`). Esto también sanea la migración `0002` del chat en instalaciones nuevas (hoy su `CREATE EXTENSION vector` fallaría en un volumen fresco). Se agrega además el montaje explícito `./ubv_docs:/app/ubv_docs` (FR-026), redundante hoy con `.:/app` pero explícito ante futuros cambios del montaje raíz.
- **Rationale**: Verificado contra la imagen oficial: `postgres:*-alpine` no incluye el paquete `pgvector`; la familia `pgvector/pgvector` sí, en variantes por major de Postgres. Mantener PG15 evita cambiar de major en datos existentes (el volumen `postgres_data` sigue siendo PG15).
- **Alternatives considered**:
  - Instalar `pgvector` vía apk en una imagen custom: más mantenimiento que adoptar la imagen oficial del proyecto pgvector.
  - Seguir con la imagen actual y asumir una instalación local con la extensión: haría el `docker-compose up` de un entorno nuevo inútil para esta feature y para el chat; rechazado.

## Decision 10: Inferencia de metadatos (Q1=A) — tabla de palabras clave normalizadas

- **Decision**: Normalizar (minúsculas, sin tildes vía NFKD) nombre de archivo y, solo si el nombre es inconcluyente, los primeros ~3000 caracteres del texto extraído. Precedencia de `doc_type` (la primera coincidencia gana): `reglamento|reforma` → `reglamento`; `rubrica` o (`formato`+`evaluacion`) → `rubrica`; `guia`+`pfg` → `guia_pfg`; `tesis|anteproyecto|teg` → `tesis_referencia`; `tramite|arancel|administrativo` → `tramite`; sin coincidencia → `tramite` (genérico por defecto, detectable/revisable en el listado). `nivel_egreso`: `tsu`+(`licenciado|licenciatura`) → `Ambos`; solo `tsu` → `TSU`; solo licenciado/licenciatura → `Licenciado`; nada → `General`. `vigente=false` solo con marcador explícito (`derogado`, `sin vigencia`, `obsoleto`, `reemplazado por` fechado); en caso contrario `true` (una fecha antigua o una "reforma" no implican no-vigencia).
- **Rationale**: Es la opción A elegida por el usuario en `/speckit-clarify`. El orden de precedencia evita falsos positivos del corpus real: p. ej. `FormatoEvaluacionTEG...` debe caer en `rubrica` antes que en `tesis_referencia` por contener `teg`; `CU_09_14_2020_REFORMA REGLAMENTO INGRESO` es `reglamento` (una reforma vigente). El fallback `tramite` es el menos autoritativo de la enumeración: nunca presenta un doc ambiguo como norma vigente.
- **Alternatives considered**: asignación manual por el Administrador (opción C descartada por el usuario: fricción por documento) y defaults constantes (opción B descartada: perdía el filtrado por tipo/nivel que motivó los campos).

## Decision 11: Autorización siguiendo el patrón exacto del chat

- **Decision**: Las rutas usan `Depends(get_current_user)` y chequeo directo `user.role.name == "ADMIN"` para `POST /process` y `DELETE /{id}`, y `in ("ADMIN", "AUDITOR")` para `GET /`, idéntico al patrón de `DELETE /chat/{record_id}`. No se introducen decoradores nuevos.
- **Rationale**: Consistencia con el código existente y con lo pedido explícitamente por el solicitante ("siguiendo el mismo patrón"). Nota conocida: `get_current_user` construye el usuario desde los claims del JWT (rol incluido) sin consultar la DB; es el comportamiento actual del sistema y no se altera en esta feature.
- **Alternatives considered**: helpers `check_roles/check_admin` de `app/utils/auth.py` (existen pero el chat no los usa; usarlos aquí crearía dos estilos de autorización conviviendo). Se deja su adopción unificada fuera de alcance.
