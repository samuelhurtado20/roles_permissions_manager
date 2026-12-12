# Feature Specification: UBV Document Ingestion (RAG)

**Feature Branch**: `002-ubv-document-ingestion`

**Created**: 2026-12-11

**Status**: Ready for Planning

**Input**: User description: "Pipeline y Endpoint de Ingesta de Documentos UBV (RAG): procesar archivos de `ubv_docs/raw/`, extraer su contenido, fragmentarlos en chunks con metadatos, generar embeddings, almacenarlos y mover los archivos procesados exitosamente a `ubv_docs/processed/`, restringido al rol ADMIN, con deduplicación por hash, persistencia transaccional y resumen por lote."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ingesta por lote de documentos nuevos (Priority: P1)

Un Administrador deposita archivos institucionales (`.pdf`, `.md`, `.txt`) en la carpeta de entrada y, con una sola invocación, el sistema los procesa: extrae el texto, lo divide en fragmentos ordenados con metadatos de origen, genera la representación semántica de cada fragmento y deja el documento disponible para consultas posteriores. Los archivos procesados salen de la carpeta de entrada y quedan en la carpeta de procesados, de modo que lo pendiente y lo ya ingestido son distinguibles sin consultar la base de datos.

**Why this priority**: Es el valor central de la característica. Sin ingesta no existe corpus institucional buscable; todo lo demás (deduplicación, errores, gestión) protege este flujo.

**Independent Test**: Colocar un PDF nuevo en la carpeta de entrada, invocar el procesamiento como Administrador y verificar que (a) el resumen reporta el documento como procesado con su cantidad de fragmentos, (b) el archivo ya no está en la entrada y sí en procesados, y (c) el documento y todos sus fragmentos pueden consultarse después.

**Acceptance Scenarios**:

1. **Given** un archivo PDF nuevo en la carpeta de entrada, **When** un Administrador invoca el procesamiento, **Then** el resumen lo reporta como `processed` con `chunks_created > 0`, el documento y sus fragmentos quedan almacenados, y el archivo se encuentra en la carpeta de procesados.
2. **Given** varios archivos nuevos de tipos soportados (`.pdf`, `.md`, `.txt`) en la carpeta de entrada, **When** un Administrador invoca el procesamiento, **Then** cada archivo se procesa en una sola invocación del lote y el resumen contabiliza todos los archivos encontrados.
3. **Given** la carpeta de entrada vacía, **When** un Administrador invoca el procesamiento, **Then** el sistema responde con un resumen en cero (`total_found: 0`) sin errores.
4. **Given** un documento procesado, **When** se consultan sus fragmentos, **Then** cada fragmento conserva su orden de aparición, su texto y metadatos de origen (página, sección o artículo cuando se detectan, nombre de archivo, vigencia y nivel de egreso).

---

### User Story 2 - Deduplicación idempotente por contenido (Priority: P1)

Un Administrador vuelve a depositar en la carpeta de entrada un archivo cuyo contenido ya fue procesado (por ejemplo, el mismo reglamento cargado dos veces). El sistema reconoce el contenido ya ingestido, no vuelve a generar representaciones semánticas ni a consumir recursos de IA, retira el archivo de la entrada y lo reporta como duplicado en el resumen.

**Why this priority**: La ingesta consume recursos pagos de IA por fragmento; sin deduplicación, cada reprocesamiento duplica costos y corrompe el corpus con fragmentos repetidos.

**Independent Test**: Procesar un archivo, volver a colocarlo en la entrada con el mismo contenido y reprocesar. Verificar que el resumen lo marca `skipped_duplicate`, que no se generan nuevos fragmentos ni llamadas de IA para ese archivo, y que el archivo termina en procesados.

**Acceptance Scenarios**:

1. **Given** un documento ya procesado con éxito, **When** el mismo contenido (mismo hash de contenido) aparece de nuevo en la entrada y se procesa el lote, **Then** el archivo se reporta como `skipped_duplicate`, no se crean fragmentos nuevos, no se invoca al proveedor de IA para ese archivo, y el archivo se mueve a procesados.
2. **Given** dos archivos con distinto nombre pero contenido idéntico en la misma carpeta de entrada, **When** se procesa el lote, **Then** solo el primero se procesa y el segundo se reporta como `skipped_duplicate`.
3. **Given** un archivo previamente marcado como fallido, **When** vuelve a aparecer en la entrada, **Then** no se trata como duplicado y se intenta procesar nuevamente.

---

### User Story 3 - Fallo aislado por archivo sin perder el lote (Priority: P1)

Durante una ingesta, un archivo está corrupto, no se puede extraer su texto o el proveedor de IA no está disponible. El sistema registra el error de ese archivo, lo deja intacto en la carpeta de entrada para poder reintentarlo, no deja datos parciales almacenados y continúa procesando el resto del lote hasta completar el resumen.

**Why this priority**: Un solo archivo defectuoso o una caída transitoria del proveedor no puede bloquear la carga de todo el corpus institucional ni obligar a reiniciar trabajos ya completados.

**Independent Test**: Colocar en la entrada un archivo corrupto junto a uno válido (y, en una segunda corrida, forzar la indisponibilidad del proveedor de IA). Verificar que el válido se procesa, el fallido permanece en la entrada, el resumen lo reporta como `failed` con su error, y no quedan fragmentos parciales del fallido.

**Acceptance Scenarios**:

1. **Given** un archivo corrupto o sin texto extraíble junto a archivos válidos, **When** se procesa el lote, **Then** los válidos se procesan y se mueven, el corrupto permanece en la entrada y aparece en el resumen como `failed` con su error, sin detener el lote.
2. **Given** el proveedor de IA no responde o está temporalmente no disponible, **When** se intenta procesar un archivo nuevo, **Then** el archivo permanece en la entrada, no se almacena ningún fragmento parcial de ese documento, el error queda reportado por archivo y el resto del lote continúa.
3. **Given** un archivo que falló, **When** la causa desaparece (archivo corregido o proveedor recuperado) y se reprocesa el lote, **Then** el archivo se procesa con éxito sin intervención manual sobre datos ya almacenados.
4. **Given** un fallo durante el guardado de un documento, **When** la operación se revierte, **Then** el archivo no se mueve a procesados y no queda registro del documento en estado procesado.

---

### User Story 4 - Acceso restringido por rol (Priority: P1)

Solo un Administrador puede disparar la ingesta y eliminar documentos del corpus; un Auditor puede consultar el listado de documentos en modo lectura. Ningún otro rol puede ejecutar la ingesta ni alterar el corpus, y toda invocación no autorizada es rechazada sin mover archivos ni crear registros.

**Why this priority**: La ingesta dispara consumo pago del proveedor de IA y escribe el corpus sobre el que responderá el sistema; permitirla a roles no administrativos expone costos y corrosionaría la integridad del corpus.

**Independent Test**: Invocar el procesamiento y la eliminación con usuarios de rol STANDARD, GUEST y AUDITOR, y el listado con STANDARD/GUEST. Verificar rechazo con 403 en todos los casos y que ningún archivo cambió de carpeta ni se creó registro alguno.

**Acceptance Scenarios**:

1. **Given** un usuario autenticado con rol STANDARD (o GUEST, o AUDITOR), **When** invoca el procesamiento de documentos, **Then** recibe 403 Forbidden y ningún archivo se mueve ni se almacena.
2. **Given** un usuario sin autenticación válida, **When** invoca cualquier endpoint de documentos, **Then** recibe 401 Unauthorized.
3. **Given** un usuario con rol AUDITOR, **When** consulta el listado de documentos, **Then** obtiene la lista paginada; si intenta procesar o eliminar, recibe 403.

---

### User Story 5 - Consulta y retiro de documentos del corpus (Priority: P2)

Un Administrador o Auditor puede revisar qué documentos forman el corpus (tipo, vigencia, nivel de egreso, cantidad de fragmentos y estado) y, solo el Administrador, puede retirar un documento completo del corpus junto con todos sus fragmentos, de modo que deje de estar disponible para consultas futuras.

**Why this priority**: El corpus institucional cambiará (reglamentos derogados, versiones nuevas); sin consulta ni retiro, el sistema no puede mantenerse actualizado ni responder con información vigente.

**Independent Test**: Procesar un documento, verificar que aparece en el listado paginado con sus metadatos, eliminarlo como Administrador y verificar que ya no aparece en el listado ni quedan fragmentos asociados; verificar además que un rol no autorizado no puede eliminarlo y que eliminar un identificador inexistente devuelve 404.

**Acceptance Scenarios**:

1. **Given** documentos procesados con distintos estados, **When** un Administrador o Auditor consulta el listado, **Then** recibe una lista paginada con nombre, tipo, vigencia, nivel de egreso, cantidad de fragmentos, estado y fecha de procesamiento de cada documento.
2. **Given** un documento existente, **When** un Administrador lo elimina, **Then** el documento y todos sus fragmentos desaparecen del corpus y dejan de ser consultables.
3. **Given** un usuario sin rol administrador, **When** intenta eliminar un documento, **Then** recibe 403 y el documento permanece intacto.
4. **Given** un identificador de documento inexistente, **When** un Administrador intenta eliminarlo, **Then** recibe 404.

---

### Edge Cases

- **Archivo sin texto extraíble** (p. ej., PDF escaneado como imagen): se reporta como `failed`, permanece en la entrada y no se almacena ningún fragmento.
- **Archivo vacío**: se reporta como `failed` con error explicativo; no se mueve ni se almacena.
- **Extensión no soportada** (p. ej., `.docx`): el archivo no se procesa ni se mueve; se reporta en el detalle del lote como fallido por tipo no soportado, para que el Administrador decida qué hacer con él.
- **Carpeta de entrada inexistente o no legible**: la invocación responde error de disponibilidad de configuración (503), no mueve nada y no crea registros.
- **Carpeta de procesados inexistente**: se crea automáticamente al mover el primer archivo procesado con éxito.
- **Dos invocaciones simultáneas del lote**: el sistema no debe crear documentos ni fragmentos duplicados para el mismo contenido; la segunda invocación observa el trabajo de la primera como duplicados o espera su finalización.
- **Proveedor de IA cae a mitad de un documento**: el documento completo queda sin almacenar (sin fragmentos parciales) y el archivo permanece en la entrada.
- **Mismo nombre de archivo en procesados al momento de mover**: el archivo entrante no sobrescribe silenciosamente al existente; se conserva usando un sufijo que lo distingue (marca de tiempo) y el resumen refleja la ruta final real.
- **Nombres de archivo con espacios, tildes, mayúsculas o paréntesis** (habituales en el corpus UBV): deben procesarse y moverse sin mutilar el nombre.
- **Mismo nombre de archivo con contenido distinto** (p. ej., una versión nueva de un reglamento con el mismo nombre): se almacena como **documento independiente nuevo**, conviviendo con el anterior. Su registro recibe un nombre distinguido con sufijo (marca de tiempo) para mantener la unicidad del nombre registrado, se procesan y almacenan sus fragmentos como cualquier documento nuevo (`status: processed`), y el documento anterior con sus fragmentos queda intacto. La deduplicación sigue aplicándose por huella de contenido: si el contenido coincide con uno ya procesado, el archivo es `skipped_duplicate` aunque el nombre difiera.

## Requirements *(mandatory)*

### Functional Requirements

#### Acceso y seguridad

- **FR-001**: System MUST permitir invocar el procesamiento del lote únicamente a usuarios autenticados con rol Administrador; cualquier otro rol MUST recibir 403 y cualquier invocación sin autenticación válida MUST recibir 401, sin mover archivos ni crear registros.
- **FR-002**: System MUST permitir consultar el listado de documentos a los roles Administrador y Auditor, y MUST denegar el listado (403) a STANDARD y GUEST.
- **FR-003**: System MUST permitir eliminar un documento únicamente al rol Administrador (403 en caso contrario) y MUST responder 404 cuando el documento indicado no exista.

#### Escaneo y cobertura

- **FR-004**: System MUST escanear la carpeta de entrada configurable `UBV_DOCS_RAW_DIR` (valor por defecto: `ubv_docs/raw`) buscando archivos de los tipos soportados `.pdf`, `.md` y `.txt`, de forma extensible a nuevos tipos sin rediseñar el flujo.
- **FR-005**: System MUST procesar cada archivo encontrado de forma independiente dentro de la misma invocación del lote, y el procesamiento de un archivo MUST NOT impedir, revertir ni bloquear el de los demás.
- **FR-006**: System MUST reportar en el detalle del lote los archivos de extensión no soportada sin procesarlos ni moverlos, para que el Administrador conozca su existencia.

#### Deduplicación

- **FR-007**: System MUST calcular para cada archivo una huella de contenido (SHA-256) antes de extraer texto o generar representaciones semánticas.
- **FR-008**: System MUST omitir (sin invocar al proveedor de IA ni crear fragmentos) todo archivo cuya huella coincida con un documento ya procesado con éxito, reportarlo como `skipped_duplicate` y moverlo a la carpeta de procesados.
- **FR-009**: System MUST NOT tratar como duplicado un contenido cuyo intento anterior haya terminado en `failed`.

#### Extracción, fragmentación y metadatos

- **FR-010**: System MUST extraer el texto de cada archivo nuevo preservando saltos de línea, encabezados, estructura por secciones/artículos, tablas y límites de página cuando existan.
- **FR-011**: System MUST dividir el texto extraído en fragmentos semánticos ordenados, con un tamaño objetivo de ~800 tokens y solape de ~100 tokens, respetando los límites de sección o artículo (p. ej., patrones `Artículo \d+`) cuando se detecten.
- **FR-012**: System MUST almacenar por fragmento: orden (`chunk_index`), contenido de texto y metadatos (`page`, `section`, `articulo`, `filename`, `vigente`, `nivel_egreso`).
- **FR-013**: System MUST almacenar por documento: nombre de archivo registrado (único en el registro; ver regla de colisión más abajo), huella de contenido, tipo documental (`reglamento | rubrica | tramite | guia_pfg | tesis_referencia`), nivel de egreso (`TSU | Licenciado | Ambos | General`, por defecto `General`), vigencia (por defecto `true`), total de fragmentos, estado (`processed | skipped_duplicate | failed`), mensaje de error (nullable) y fecha de procesamiento.
  - **Asignación automática de metadatos (resolución Q1=Opción A)**: los metadatos se infieren automáticamente, sin aporte del Administrador, normalizando mayúsculas y tildes, con precedencia del nombre de archivo sobre el contenido y, solo si el nombre no es concluyente, de los encabezados/título iniciales del contenido. Reglas observables mínimas:
    - `doc_type`: contiene `reglamento`/`reforma` → `reglamento`; contiene `rubrica` o formato(s) de evaluación asociados a rúbrica → `rubrica`; contiene `guia` y `pfg` (o guía de proyecto formativo) → `guia_pfg`; contiene `tesis`, `anteproyecto` o `teg` como referencia → `tesis_referencia`; contiene `tramite`, `arancel`, `administrativo` u otro trámite administrativo identificable → `tramite`; sin coincidencias concluyentes → `tramite` (valor genérico por defecto, revisable en el listado).
    - `nivel_egreso`: contiene `tsu` y alguna referencia a licenciado/licenciatura → `Ambos`; solo `tsu` → `TSU`; solo licenciado/licenciatura → `Licenciado`; sin coincidencias → `General`.
    - `vigente`: `true` por defecto; `false` solo ante indicación textual explícita de derogación, pérdida de vigencia u obsolescencia (una reforma vigente o un documento antiguo no se marcan no-vigentes por su fecha).
    - La tabla exacta de palabras clave y precedencias puede ajustarse en la planificación; el contrato es la inferencia automática con estos valores por defecto y la revisibilidad posterior vía el listado (FR-022).
  - **Colisión de nombre con contenido distinto (resolución Q2=Opción C)**: si el nombre de archivo ya está registrado con una huella de contenido distinta, el archivo se procesa y se almacena como documento independiente nuevo (nunca reemplaza ni borra al anterior, y nunca se rechaza por el conflicto). Su nombre registrado se distingue con un sufijo de marca de tiempo (p. ej. `<base>_20261211T153000<ext>`), sus fragmentos llevan ese nombre registrado en sus metadatos, y su archivo físico se mueve a procesados con ese mismo nombre distinguido (si aun así existiera en destino, aplica la regla de FR-017). El documento preexistente y sus fragmentos permanecen intactos y consultables.
- **FR-014**: System MUST generar la representación semántica de cada fragmento reutilizando el modelo y dimensiones de embeddings ya configurados en el sistema (1536 dimensiones, `text-embedding-3-small`) y el cliente de IA existente con su protección ante caídas, generando las representaciones en lote por documento.
- **FR-015**: System MUST soportar, sobre los fragmentos almacenados, búsqueda por similitud semántica y búsqueda de texto completo en español, con índices adecuados para ambas.

#### Persistencia transaccional y movimiento de archivos

- **FR-016**: System MUST persistir el documento y todos sus fragmentos en una única transacción: si el guardado o la generación de representaciones falla, MUST descartarse todo lo del documento (sin fragmentos parciales) y el archivo MUST permanecer en la carpeta de entrada.
- **FR-017**: System MUST mover el archivo desde la carpeta de entrada a la carpeta de procesados configurable `UBV_DOCS_PROCESSED_DIR` (valor por defecto: `ubv_docs/processed`) únicamente después de persistido con éxito (o de detectado como duplicado), creando la carpeta de procesados si no existe.
- **FR-018**: System MUST garantizar que un fallo al mover un archivo no deje el corpus en estado contradictorio visible: el documento no se reportará como completado en el lote sin que la ubicación final real del archivo sea la informada en el detalle.
- **FR-019**: System MUST manejar dos invocaciones concurrentes del lote de forma que el mismo contenido nunca genere documentos o fragmentos duplicados.

#### Resumen del lote

- **FR-020**: System MUST responder la invocación de procesamiento con HTTP 200 y un resumen JSON con `total_found`, `processed`, `skipped_duplicate`, `failed` y un `details` por archivo con `filename`, `status`, `chunks_created`, `moved_to` y `error` (nullable). Los contadores MUST conciliar: `total_found = processed + skipped_duplicate + failed`.
- **FR-021**: System MUST registrar en los logs estructurados existentes, por archivo, el resultado (nombre de archivo, estado, fragmentos creados, y categoría de error cuando aplique) sin incluir el contenido completo del documento.

#### Consulta y retiro

- **FR-022**: System MUST ofrecer un listado paginado de documentos con `doc_type`, `vigente`, `nivel_egreso`, `total_chunks`, `status` y `processed_at`, accesible a Administrador y Auditor.
- **FR-023**: System MUST eliminar, al retirar un documento, todos sus fragmentos asociados (borrado en cascada), de modo que ninguno sea consultable ni recuperable por búsquedas posteriores.
- **FR-024**: System MUST mantener intactos el esquema y comportamiento actuales de `chat_records` (la ingesta es una capacidad nueva y aditiva, sin regresiones sobre el chat existente).

#### Configuración y despliegue

- **FR-025**: System MUST leer las carpetas de entrada y procesados desde la configuración del entorno (`UBV_DOCS_RAW_DIR`, `UBV_DOCS_PROCESSED_DIR`, con los valores por defecto indicados), documentadas en `.env.example`.
- **FR-026**: System MUST poder leer la carpeta de entrada y escribir en la carpeta de procesados en el despliegue basado en contenedores, de modo que los movimientos sean visibles en las carpetas del host (montaje `./ubv_docs` compartido entre contenedor y host).
- **FR-027**: System MUST continuar operando bajo el registro, las métricas y el manejo de errores ya existentes del servicio, sin introducir mecanismos paralelos de observabilidad.

### Key Entities *(include if feature involves data)*

- **UBVDocument**: Documento institucional ingestido. Atributos: identificador único, nombre de archivo registrado (único en el registro; con sufijo de marca de tiempo cuando colisiona el nombre con contenido distinto, conviviendo con el documento anterior), huella de contenido SHA-256, tipo documental, nivel de egreso, vigencia, total de fragmentos, estado de procesamiento, mensaje de error y fecha de procesamiento. Tiene muchos fragmentos.
- **UBVDocumentChunk**: Fragmento ordenado del contenido de un documento. Atributos: identificador único, documento al que pertenece, índice de orden, contenido de texto, metadatos de origen (página, sección, artículo, nombre de archivo, vigencia, nivel de egreso) y representación semántica (vector de 1536 dimensiones). Pertenece a exactamente un documento; desaparece con él.
- **BatchProcessResult**: Resultado por invocación del lote (no persistido como documento): totales por estado y detalle por archivo con su ruta final y error. Es la respuesta que consume el Administrador para saber qué quedó pendiente de reprocesar.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Un Administrador puede ingerir el corpus inicial completo presente en la carpeta de entrada (20 documentos PDF) con una sola invocación por lote, obteniendo un resultado explícito por cada archivo, sin pasos manuales por archivo.
- **SC-002**: El 100 % de los archivos reportados como procesados quedan fuera de la carpeta de entrada y dentro de la carpeta de procesados, y el 100 % de los reportados como fallidos permanecen intactos en la entrada, verificable comparando el resumen contra el sistema de archivos.
- **SC-003**: Reprocesar un contenido ya ingestido consume cero invocaciones de generación de representaciones para ese archivo (verificable en los registros de uso del proveedor) y no crea ningún fragmento nuevo.
- **SC-004**: Con un archivo corrupto y el proveedor de IA degradado, el lote completa igualmente los demás archivos, y el 100 % de los fallos quedan identificados por archivo en el resumen con su causa, sin fragmentos parciales almacenados para ningún documento fallido.
- **SC-005**: El 100 % de las invocaciones de procesamiento o eliminación por roles no autorizados (STANDARD, GUEST y, para procesar/eliminar, AUDITOR) reciben rechazo 403, y en esas pruebas ningún archivo cambia de carpeta ni se crea registro alguno.
- **SC-006**: Los contadores del resumen concilian exactamente con el detalle por archivo y con el estado real de las carpetas y del corpus en el 100 % de las corridas de verificación.
- **SC-007**: Tras eliminar un documento, el 0 % de sus fragmentos permanece consultable por listado o por búsqueda semántica/de texto.
- **SC-008**: La capacidad existente de chat responde sin cambios observables tras aplicar la ingesta y su migración de datos (sin regresiones en sus flujos de caché y de generación).

## Assumptions

- **Colisión de nombre al mover**: si el destino en procesados ya contiene un archivo con el mismo nombre, se conserva agregando un sufijo de marca de tiempo y el resumen informa la ruta final real; nunca se sobrescribe silenciosamente.
- **Extensiones no soportadas**: se informan en el detalle como fallidas por tipo no soportado y permanecen en la entrada (p. ej., `.docx` queda fuera de alcance en esta versión; incorporar nuevos tipos es extensible, no requerido).
- **Carpeta de entrada vacía**: es un lote válido con resumen en cero; **carpeta de entrada inexistente o no legible**: error 503 de configuración sin efectos secundarios.
- **Eliminación (US5/FR-023)**: alcanza al registro del documento y sus fragmentos en el corpus; el archivo físico en procesados se conserva como respaldo y no se borra en esta versión.
- **Listado (FR-022)**: incluye documentos de todos los estados, ordenados por fecha de procesamiento descendente, con la misma convención de paginación ya usada en el historial de chat (límite por defecto 20, máximo 100; desplazamiento desde 0).
- **Tamaños de fragmentación**: ~800 tokens con ~100 de solape son el objetivo; los límites exactos por tipo de archivo pueden ajustarse en la planificación sin cambiar el contrato observable (fragmentos ordenados, con metadatos y solape entre secciones cuando aplique).
- **Reutilización**: se asume disponible y suficiente la autenticación por roles existente, el cliente de IA con protección ante caídas, el modelo de embeddings ya configurado (1536 dimensiones) y la infraestructura de logs/métricas/errores actuales; no se requiere un sistema de archivos distribuido ni colas de trabajos en esta versión.
- **Volumen**: el lote opera sobre archivos depositados previamente en la carpeta de entrada por el Administrador (no hay subida de archivos por HTTP en esta versión) y el tamaño esperado es el del corpus institucional inicial (~20 documentos), no cargas masivas concurrentes de múltiples administradores.
- **Base de datos**: PostgreSQL con la extensión de vectores ya utilizada por el chat está disponible en todos los entornos (local y contenedor); verificar que la imagen de base de datos la provee es responsabilidad de la fase de planificación/despliegue.
- **Idempotencia concurrente**: la garantía de FR-019 puede lograrse serializando el lote o mediante unicidad por huella en la persistencia; el contrato observable es la ausencia de duplicados, no el mecanismo.
- **Sin subida HTTP ni interfaz web**: depositar archivos en la carpeta y consultar el resumen/listado por la API es suficiente para esta versión; una interfaz de carga separada queda fuera de alcance.
