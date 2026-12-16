# Feature Specification: Fix OpenAI AsyncClient Proxy Compatibility

**Feature Branch**: `003-fix-openai-proxy-compatibility`

**Created**: 2026-12-16

**Status**: Draft

**Input**: User description: "FastAPI application returns 500 Internal Server Error when calling OpenAI API endpoints. Error traceback shows TypeError: AsyncClient.__init__() got an unexpected keyword argument 'proxies' in OpenAIService initialization at app/services/openai_service.py:10. The application starts successfully and serves health/docs endpoints, but any OpenAI-related request fails."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - OpenAI API endpoints work without proxy parameter error (Priority: P1)

Un usuario envía una pregunta o un prompt a cualquiera de los endpoints de OpenAI (generación, chat con caché semántica) y el sistema responde correctamente con el resultado de OpenAI en lugar de devolver un error 500 causado por un parámetro no soportado en el cliente HTTP interno.

**Why this priority**: Es el defecto más crítico del sistema. Los endpoints de OpenAI son inutilizables en su estado actual, bloqueando la funcionalidad principal de generación de texto y el caché semántico de chat.

**Independent Test**: Invocar `POST /openai/generate` o `POST /chat/` con una pregunta válida y verificar que el sistema devuelve una respuesta exitosa (200 OK) con contenido generado por OpenAI en lugar de 500 Internal Server Error.

**Acceptance Scenarios**:

1. **Given** el servicio está en ejecución y el endpoint de OpenAI es invocado, **When** se envía una petición válida, **Then** el sistema responde con HTTP 200 y el texto generado por OpenAI, sin errores de inicialización del cliente HTTP.
2. **Given** el cliente de OpenAI se inicializa, **When** se construye `AsyncOpenAI(api_key=...)`, **Then** no se pasa el parámetro `proxies` al cliente HTTP subyacente y la inicialización completa sin lanzar `TypeError`.
3. **Given** una petición al endpoint `/chat/` con caché semántico, **When** se realiza la consulta, **Then** el flujo completo (verificación de caché, generación si es necesario, almacenamiento) se completa sin error 500.

---

### Edge Cases

- **Cliente OpenAI reiniciado**: el servicio debe poder inicializar múltiples veces sin acumular estado problemático en el cliente HTTP.
- **OPENAI_API_KEY ausente o inválida**: el error debe ser claro y accionable (credenciales faltantes), no un `TypeError` crudo del cliente HTTP.
- **Variable de entorno proxy configurada**: si el entorno tiene variables proxy (HTTP_PROXY, HTTPS_PROXY), el sistema debe manejarlas correctamente sin pasar el parámetro `proxies` directamente al constructor de `AsyncClient`.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST inicializar el cliente de OpenAI (`AsyncOpenAI`) sin pasar el parámetro `proxies` al constructor del cliente HTTP subyacente (`AsyncClient`), evitando el `TypeError` que impide cualquier petición a OpenAI.
- **FR-002**: System MUST mantener la capacidad de realizar peticiones HTTP salientes a la API de OpenAI con el mismo comportamiento funcional previo (envío de API key, manejo de respuestas, manejo de errores de red).
- **FR-003**: System MUST devolver HTTP 200 con una respuesta válida de OpenAI cuando se invoca `POST /openai/generate` con un prompt válido.
- **FR-004**: System MUST devolver HTTP 200 con una respuesta válida cuando se invoca `POST /chat/` con una pregunta que resulte en caché hit o generación nueva.
- **FR-005**: System MUST manejar la configuración de proxy (si existe) a través del mecanismo estándar del cliente HTTP (variables de entorno o configuración de httpx) sin pasar `proxies` como argumento del constructor.
- **FR-006**: System MUST registrar en los logs estructurados existentes cualquier error de inicialización o de llamada a OpenAI con suficiente contexto para diagnóstico, sin incluir la API key completa.

### Key Entities *(include if feature involves data)*

- **OpenAIService**: Servicio existente que envuelve el cliente de OpenAI. Sus responsabilidades incluyen inicializar el cliente y realizar llamadas a generación y embeddings. La corrección afecta su inicialización para eliminar el parámetro `proxies` no soportado.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El 100 % de las invocaciones a `POST /openai/generate` con prompt válido devuelven HTTP 200 con contenido generado, y el 0 % devuelven `TypeError` o 500 causado por inicialización del cliente.
- **SC-002**: El 100 % de las invocaciones a `POST /chat/` con pregunta válida completan el flujo (caché o generación) sin error 500 de inicialización del cliente OpenAI.
- **SC-003**: La inicialización de `AsyncOpenAI(api_key=...)` completa sin lanzar excepción, verificable invocando cualquier endpoint que dependa de `get_openai_service`.
- **SC-004**: Las peticiones a endpoints no relacionados con OpenAI (`/`, `/docs`, `/openapi.json`) continúan funcionando sin regresiones.

## Assumptions

- La versión instalada de la librería `openai` y de `httpx` son incompatibles con respecto al parámetro `proxies`; se asume que eliminar ese parámetro del constructor es suficiente para restaurar la funcionalidad.
- No se requiere configuración de proxy específica para el despliegue actual; si fuera necesaria, se gestionará a través de variables de entorno estándar del sistema operativo o de httpx.
- La corrección es de nivel de configuración/inicialización del cliente, no cambia la arquitectura de servicio ni introduce nuevas dependencias.
- El resto de la aplicación (endpoints, servicios, base de datos, autenticación) continúa funcionando igual que antes del defecto.