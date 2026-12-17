# Implementation Plan: Handle OpenAI API Errors

**Branch**: `004-handle-openai-errors` | **Date**: 2026-12-16 | **Spec**: `specs/004-handle-openai-errors/spec.md`

**Input**: Feature specification from `/specs/004-handle-openai-errors/spec.md`

## Summary

El endpoint `POST /openai/generate` lanza excepciones de OpenAI no capturadas (`RateLimitError`, `APITimeoutError`, `APIError`, `AuthenticationError`) resultando en HTTP 500 con traceback. La solución: capturar estas excepciones en `OpenAIService.generate()`, convertirlas a `HTTPException` semánticas (429, 504, 502, 401, 503), integrar el `CircuitBreaker` existente de `app/services/openai_client.py` para degradación graciosa, y registrar errores en logs estructurados sin exponer la API key.

## Technical Context

**Language/Version**: Python 3.11+

**Primary Dependencies**: FastAPI, openai (Python SDK), httpx, pydantic-settings

**Storage**: N/A (no new database entities; no schema changes)

**Testing**: pytest

**Target Platform**: Linux server (Docker + Docker Compose locally)

**Project Type**: web-service

**Performance Goals**: Error responses <500 ms; circuit breaker rejection <100 ms

**Constraints**: No cambiar arquitectura de servicio; no introducir nuevas dependencias externas; mantener compatibilidad con `.env` y configuración existente; reutilizar `CircuitBreaker` y `ErrorHandlingMiddleware` existentes

**Scale/Scope**: Corrección puntual en `app/services/openai_service.py` + integración con `app/services/openai_client.py` + variables de entorno en `app/core/config.py` + `.env.example`; afecta endpoints `/openai/generate` y `/chat/`

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Principle I: Service Layer Pattern
**PASS** — La lógica de manejo de errores OpenAI y circuit breaker se implementa dentro de `app/services/openai_service.py` (service existente). Los route handlers (`/openai/generate`, `/chat/`) delegan al service sin lógica de negocio inline.

### Principle II: Model-Driven Database with Alembic Migrations
**PASS** — No se modifican modelos SQLAlchemy ni se añaden migraciones.

### Principle III: Schema Validation with Pydantic
**PASS** — No se añaden ni modifican esquemas Pydantic. Los códigos de error HTTP se manejan vía `HTTPException` que FastAPI serializa automáticamente.

### Principle IV: RESTful Route Conventions
**PASS** — No se modifican rutas ni se añaden endpoints. Los códigos de estado HTTP devueltos (429, 504, 502, 401, 503) son semánticamente correctos según REST.

### Principle V: Environment-Based Configuration
**PASS** — Los umbrales del circuit breaker (`CIRCUIT_BREAKER_THRESHOLD`, `CIRCUIT_BREAKER_TIMEOUT`) se cargarán vía `pydantic_settings.BaseSettings` en `app/core/config.py`, con defaults documentados en código y `.env.example`.

**GATE RESULT**: All constitution principles pass. Proceeding to Phase 0 research.

## Phase 0: Research

### Investigation: OpenAI Python SDK exception hierarchy

**Decision**: Capturar `openai.RateLimitError`, `openai.APITimeoutError`, `openai.APIError`, `openai.AuthenticationError` (todas subclases de `openai.OpenAIError`) en orden de especificidad (más específicas primero) y mapear cada una a código HTTP apropiado.

**Rationale**: 
- El SDK OpenAI >= 1.0 usa jerarquía de excepciones clara heredada de `OpenAIError`
- `RateLimitError` (429) → HTTP 429 Too Many Requests
- `APITimeoutError` → HTTP 504 Gateway Timeout
- `AuthenticationError` (401) → HTTP 401 Unauthorized
- `APIError` genérico (500/502/503 de OpenAI) → HTTP 502 Bad Gateway
- Orden de captura: más específicas primero, luego genérica

**Alternatives considered**:
1. **Catch-all `Exception`**: Rechazado — demasiado amplio, oculta bugs reales
2. **Solo `OpenAIError` genérica**: Rechazado — pierde granularidad de códigos HTTP
3. **Reintentar automáticamente en RateLimitError**: Rechazado — el circuit breaker ya maneja reintentos y backoff

### Investigation: CircuitBreaker integration pattern

**Decision**: Instanciar `CircuitBreaker` como atributo de `OpenAIService` (o usar singleton existente), invocar `circuit_breaker.allow_request()` antes de cada llamada a OpenAI, y llamar `record_failure()`/`record_success()` según resultado.

**Rationale**: 
- `app/services/openai_client.py` ya tiene `CircuitBreaker` implementado y probado
- Reutilizar infraestructura existente evita duplicación
- Integración natural: service verifica circuito antes de llamar a API

**Alternatives considered**:
1. **Nuevo circuit breaker local**: Rechazado — duplicación de `openai_client.py`
2. **Middleware global**: Rechazado — lógica de negocio pertenece al service layer (Principio I)
3. **Decorator**: Posible pero menos explícito que llamadas directas en el método

### Investigation: Configuration via pydantic-settings

**Decision**: Añadir `CIRCUIT_BREAKER_THRESHOLD: int = 5` y `CIRCUIT_BREAKER_TIMEOUT: int = 30` a `app/core/config.py` (clase `Settings`), documentados en `.env.example`.

**Rationale**: 
- Consistente con Principio V (configuración vía entorno)
- Permite ajuste sin rebuild de imagen Docker
- Defaults razonables: 5 fallos consecutivos, 30s recovery timeout

**Resolved NEEDS CLARIFICATION**: No hay marcadores `[NEEDS CLARIFICATION]` pendientes en el spec. Todos los aspectos están resueltos con valores por defecto razonables.

## Phase 1: Design & Contracts

### data-model.md

No hay nuevas entidades de datos persistentes ni cambios al esquema de base de datos. Las entidades involucradas son de lógica de negocio:

- **OpenAIService**: Servicio existente modificado para capturar excepciones OpenAI, integrar `CircuitBreaker`, y lanzar `HTTPException` semánticas.
- **CircuitBreaker**: Clase existente en `app/services/openai_client.py` (estados: CLOSED, OPEN, HALF_OPEN; contador de fallos; timeout de recuperación).
- **ErrorHandlingMiddleware**: Middleware existente en `app/utils/errors.py` que captura excepciones no manejadas; con este feature, las excepciones OpenAI ya no llegan aquí sin manejar.

No se requiere `data-model.md` adicional (sin datos persistentes nuevos).

### contracts/

La característica no expone nuevas interfaces externas. Los endpoints existentes mantienen sus contratos actuales con la mejora de códigos de error semánticos:

- `POST /openai/generate` — Request: `PromptRequest` (sin cambios); Response: `PromptResponse` (éxito) o `HTTPException` 429/504/502/401/503 con `{"detail": "mensaje"}` (error)
- `POST /chat/` — Request: `ChatRequest` (sin cambios); Response: `ChatResponse` (éxito) o `HTTPException` 429/503/504 propagada desde `ChatService` → `OpenAIService`

No se requiere archivo de contrato nuevo (sin cambios de contrato observable más allá de códigos de error mejorados).

### quickstart.md

Creado con pasos de validación para confirmar que los errores de OpenAI devuelven códigos HTTP semánticos en lugar de 500.

---

**Structure Decision**: Single project (DEFAULT). El repositorio tiene una sola aplicación FastAPI bajo `app/`. No hay frontend separado ni estructura multi-proyecto.

**Complexity Tracking**: No violations. No tabla necesaria.
