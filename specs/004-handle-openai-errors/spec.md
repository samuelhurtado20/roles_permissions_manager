# Feature Specification: Handle OpenAI API Errors

**Feature Branch**: `004-handle-openai-errors`

**Created**: 2026-12-16

**Status**: Draft

**Input**: User description: "manejo apropiados de errores: app-1  | Unhandled exception during request processing ... openai.RateLimitError: Error code: 429 - {'error': {'message': 'You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/', 'type': 'insufficient_quota', 'param': None, 'code': 'credit_balance_exhausted'}} ... 500 Internal Server Error. The endpoint /openai/generate throws unhandled OpenAI API exceptions (RateLimitError, etc.) resulting in 500 with full traceback instead of proper error responses."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - OpenAI API rate limit returns proper HTTP error (Priority: P1)

Un usuario invoca `POST /openai/generate` cuando la cuenta de OpenAI no tiene créditos (cuota agotada). En lugar de recibir un HTTP 500 con traceback interno, el sistema devuelve un HTTP 429 Too Many Requests (o 503 Service Unavailable) con un mensaje claro y accionable.

**Why this priority**: Es el defecto más crítico actual. Los errores de cuota de OpenAI son previsibles y deben manejarse con respuestas HTTP semánticas apropiadas, no con errores 500 que ocultan la causa real y exponen internos del sistema.

**Independent Test**: Simular `RateLimitError` de OpenAI (p. ej., sin créditos o mock) e invocar `POST /openai/generate`. Verificar que la respuesta es HTTP 429 o 503 con cuerpo JSON `{ "detail": "mensaje claro" }` y sin traceback en la respuesta.

**Acceptance Scenarios**:

1. **Given** la cuenta de OpenAI tiene cuota agotada (429), **When** un usuario invoca `POST /openai/generate`, **Then** el endpoint devuelve HTTP 429 (o 503) con `{"detail": "OpenAI rate limit exceeded: insufficient quota"}` sin traceback.
2. **Given** un error de autenticación de OpenAI (401 Invalid API key), **When** se invoca el endpoint, **Then** devuelve HTTP 401/403 con mensaje claro sobre credenciales inválidas.
3. **Given** un timeout de red o API de OpenAI no disponible (503/504), **When** se invoca el endpoint, **Then** devuelve HTTP 503/504 con mensaje de indisponibilidad temporal.

---

### User Story 2 - OpenAI errors logged without exposing sensitive data (Priority: P1)

El sistema registra los errores de OpenAI en los logs estructurados existentes con suficiente contexto para diagnóstico, pero sin exponer la API key completa ni información sensible del usuario.

**Why this priority**: Cumple con FR-006 de la especificación anterior y principios de seguridad. Los logs deben ser útiles para debugging sin comprometer secretos.

**Independent Test**: Provocar un error de OpenAI (p. ej., `RateLimitError`) y revisar los logs estructurados. Verificar que contienen el tipo de error, endpoint, latencia, y NO la API key completa.

**Acceptance Scenarios**:

1. **Given** ocurre un `RateLimitError`, **When** se revisan los logs, **Then** aparece entrada con `level: ERROR`, `logger: openai_service` (o similar), `message` descriptivo, y sin la API key completa en el log.

---

### User Story 3 - Circuit breaker integration for graceful degradation (Priority: P2)

El `CircuitBreaker` existente en `app/services/openai_client.py` se integra con el manejo de errores: tras umbral de fallos consecutivos, el sistema rechaza peticiones nuevas rápidamente con HTTP 503 sin llamar a OpenAI, permitiendo recuperación automática.

**Why this priority**: Aprovecha infraestructura existente (circuit breaker) para resiliencia. Evita cascada de fallos cuando OpenAI está degradado.

**Independent Test**: Forzar 5 errores consecutivos de OpenAI (simulados) y verificar que el circuito se abre. La 6ª petición debe devolver HTTP 503 inmediatamente sin llamar a OpenAI. Tras timeout de recuperación, el circuito pasa a HALF_OPEN y permite una prueba.

**Acceptance Scenarios**:

1. **Given** 5 fallos consecutivos de `RateLimitError`/`APIError`, **When** el circuit breaker se abre, **Then** las peticiones subsiguientes devuelven HTTP 503 con `{"detail": "AI service temporarily unavailable"}` en <100ms sin llamada a OpenAI.
2. **Given** el circuito abierto y transcurrido el timeout de recuperación, **When** se hace una petición, **Then** el circuito pasa a HALF_OPEN, permite la petición, y si tiene éxito cierra el circuito; si falla, vuelve a OPEN.

---

### Edge Cases

- **Múltiples tipos de error OpenAI simultáneos**: `RateLimitError`, `APIError`, `APITimeoutError`, `AuthenticationError` — cada uno mapeado a código HTTP apropiado.
- **Error en inicialización del cliente OpenAI**: ya cubierto en feature anterior (003); si falla init, debe ser 503 al inicio de la app, no por petición.
- **Respuesta de OpenAI con error no estándar**: el cliente OpenAI lanza `APIError` genérico; mapear a 502/503 con mensaje genérico.
- **Petición sin API key configurada**: el servicio ya retorna `"OpenAI API key not configured."` como string; debe convertirse a excepción HTTP 503/500 con mensaje claro.

## Requirements *(mandatory)*

### Functional Requirements

#### Manejo de excepciones OpenAI en OpenAIService

- **FR-001**: System MUST capturar `openai.RateLimitError` en `OpenAIService.generate()` y lanzar `HTTPException(status_code=429, detail="OpenAI rate limit exceeded: ...")` (o 503 si se prefiere degradar a indisponible).
- **FR-002**: System MUST capturar `openai.APITimeoutError` y lanzar `HTTPException(status_code=504, detail="OpenAI request timeout")`.
- **FR-003**: System MUST capturar `openai.APIError` genérico y lanzar `HTTPException(status_code=502, detail="OpenAI API error: ...")`.
- **FR-004**: System MUST capturar `openai.AuthenticationError` (o `PermissionError` si aplica) y lanzar `HTTPException(status_code=401, detail="OpenAI authentication failed")`.

#### Integración con Circuit Breaker existente

- **FR-005**: System MUST usar/invocar el `CircuitBreaker` de `app/services/openai_client.py` antes de llamar a OpenAI. Si el circuito está OPEN, rechazar con `HTTPException(status_code=503, detail="AI service temporarily unavailable")` sin llamar a la API.
- **FR-006**: System MUST registrar fallos en el `CircuitBreaker` cuando OpenAI devuelve error (RateLimitError, APIError, etc.), y éxito cuando la llamada completa.
- **FR-007**: System MUST permitir que el circuit breaker pase a HALF_OPEN y CLOSED según su lógica de recovery timeout.

#### Logging estructurado

- **FR-008**: System MUST registrar cada error de OpenAI capturado en los logs estructurados existentes con: `level: ERROR`, `logger: openai_service`, `endpoint`, `error_type` (RateLimitError, etc.), `latency_ms`, y mensaje descriptivo SIN la API key completa.
- **FR-009**: System MUST registrar apertura/cierre/state del circuit breaker en logs con `logger: circuit_breaker` o similar.

#### Comportamiento de endpoints

- **FR-010**: El endpoint `POST /openai/generate` MUST devolver códigos HTTP semánticos (429, 504, 502, 401, 503) según el error, en lugar de 500 con traceback.
- **FR-011**: El endpoint `POST /chat/` (que usa `ChatService` → `OpenAIService` indirectamente) MUST propagar los mismos códigos de error semánticos o convertirlos apropiadamente en su respuesta.

#### Configuración

- **FR-012**: Los umbrales del circuit breaker (fallos consecutivos, timeout de recuperación) MUST ser configurables vía variables de entorno (`CIRCUIT_BREAKER_THRESHOLD`, `CIRCUIT_BREAKER_TIMEOUT`) con valores por defecto razonables (5 fallos, 30s).

### Key Entities *(include if feature involves data)*

- **OpenAIService**: Servicio existente modificado para capturar excepciones OpenAI y lanzar `HTTPException` semánticas.
- **CircuitBreaker**: Clase existente en `app/services/openai_client.py` que ahora se invoca desde `OpenAIService` para protección en cascada.
- **ErrorHandlingMiddleware**: Middleware existente en `app/utils/errors.py` que ya captura excepciones no manejadas; con este feature, las excepciones ya no llegan aquí sin manejar.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100 % de invocaciones a `POST /openai/generate` que resultan en `RateLimitError` de OpenAI devuelven HTTP 429 (o 503) con JSON `{ "detail": ... }` y **0 %** devuelven HTTP 500 con traceback.
- **SC-002**: 100 % de invocaciones con `APITimeoutError` devuelven HTTP 504; 100 % con `AuthenticationError` devuelven HTTP 401; 100 % con `APIError` genérico devuelven HTTP 502.
- **SC-003**: Tras 5 errores consecutivos de OpenAI (simulados), el circuit breaker se abre y la 6ª petición devuelve HTTP 503 en <100 ms sin llamar a OpenAI.
- **SC-004**: Los logs estructurados contienen entradas de error con `error_type`, `endpoint`, `latency_ms` y **sin** la API key completa (verificación manual de 10 errores consecutivos).
- **SC-005**: El endpoint `POST /chat/` mantiene sus códigos de respuesta semánticos (cache hit 200, generación 201, error 429/503/504) sin regresiones.
- **SC-006**: Tiempo de respuesta de error (429, 503, etc.) <500 ms (no timeout de OpenAI).

## Assumptions

- La librería `openai` Python SDK lanza excepciones específicas: `RateLimitError`, `APITimeoutError`, `APIError`, `AuthenticationError` (subclases de `OpenAIError`).
- El `CircuitBreaker` en `openai_client.py` ya está probado y funcional; solo falta integrarlo en `OpenAIService`.
- El middleware `ErrorHandlingMiddleware` en `app/utils/errors.py` ya captura cualquier excepción no manejada y devuelve 500 genérico; con este feature, las excepciones de OpenAI se manejan **antes** de llegar al middleware.
- No se cambia el contrato de `OpenAIService.generate()` (sigue devolviendo `str` en éxito, lanza `HTTPException` en error).
- Variables de entorno para circuit breaker se añaden a `.env.example` con valores por defecto documentados.
- Los códigos HTTP exactos pueden ajustarse en planificación (429 vs 503 para rate limit), pero deben ser semánticamente correctos y no 500.