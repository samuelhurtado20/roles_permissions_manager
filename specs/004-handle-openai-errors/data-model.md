# Data Model: Handle OpenAI API Errors

**No aplica como esquema de base de datos** — Esta corrección no introduce entidades de datos persistentes ni cambia el esquema de base de datos existente.

## Entidades de Lógica de Negocio

### OpenAIService (modificada)

**Tipo**: Clase de servicio existente (lógica de aplicación, no de datos)

**Responsabilidades**:
- Inicialización del cliente OpenAI (con cliente httpx personalizado, ver feature 003)
- Captura de excepciones OpenAI (`RateLimitError`, `APITimeoutError`, `APIError`, `AuthenticationError`) y conversión a `HTTPException`
- Invocación del `CircuitBreaker` existente antes de cada llamada a la API de OpenAI
- Registro en el circuit breaker de éxito/fallo

**Modificaciones al estado**:
- Instancia de `CircuitBreaker` (nuevo atributo, configurable vía `CIRCUIT_BREAKER_THRESHOLD`, `CIRCUIT_BREAKER_TIMEOUT`)
- Mapeo de excepciones → códigos HTTP (FR-001 a FR-004)

### CircuitBreaker (reutilizada, sin cambios de datos)

**Tipo**: Clase existente en `app/services/openai_client.py`

**Atributos de estado**:
- `failure_threshold` (default 5)
- `recovery_timeout` (default 30s)
- Estados: CLOSED, OPEN, HALF_OPEN
- Contador de fallos consecutivos

**Cambios**: Ninguno en la clase; solo se invoca desde `OpenAIService`.

### ErrorHandlingMiddleware (reutilizada, sin cambios)

**Tipo**: Middleware existente en `app/utils/errors.py`

**Nota**: Con este feature, las excepciones OpenAI se manejan en `OpenAIService` antes de llegar al middleware.

## Cambios al Esquema

Ninguno. No se modifica ningún modelo SQLAlchemy ni se añaden migraciones.
