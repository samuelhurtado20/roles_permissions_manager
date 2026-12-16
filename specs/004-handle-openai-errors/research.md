# Research: Handle OpenAI API Errors

## Investigation 1: OpenAI Python SDK exception hierarchy

**Decision**: Capturar `openai.RateLimitError`, `openai.APITimeoutError`, `openai.APIError`, `openai.AuthenticationError` (subclases de `openai.OpenAIError`) en orden de especificidad (más específicas primero), mapeando a códigos HTTP: RateLimitError→429, APITimeoutError→504, APIError genérico→502, AuthenticationError→401.

**Rationale**:
- El SDK OpenAI >= 1.0 usa jerarquía de excepciones clara heredada de `OpenAIError`
- Los códigos HTTP deben ser semánticamente correctos (Nunca 500 para errores del proveedor externo)
- El orden de captura: más específicas primero, luego genérica

**Alternatives considered**:
1. Catch-all `Exception`: Rechazado — demasiado amplio, oculta bugs reales
2. Solo `OpenAIError` genérica: Rechazado — pierde granularidad de códigos HTTP
3. Reintentar automáticamente en RateLimitError: Rechazado — el circuit breaker ya maneja reintentos y backoff

## Investigation 2: CircuitBreaker integration pattern

**Decision**: Instanciar `CircuitBreaker` en `OpenAIService`, invocar `allow_request()` antes de cada llamada a OpenAI, y registrar éxito/fallo en el circuit breaker.

**Rationale**:
- `app/services/openai_client.py` ya tiene `CircuitBreaker` implementado y probado
- Reutilizar infraestructura existente evita duplicación
- Integración natural: service verifica circuito antes de llamar a API

**Alternatives considered**:
1. Nuevo circuit breaker local: Rechazado — duplicación de `openai_client.py`
2. Middleware global: Rechazado — lógica de negocio pertenece al service layer (Principio I)
3. Decorator: Posible pero menos explícito que llamadas directas en el método

## Investigation 3: Configuration via pydantic-settings

**Decision**: Añadir `CIRCUIT_BREAKER_THRESHOLD: int = 5` y `CIRCUIT_BREAKER_TIMEOUT: int = 30` a `app/core/config.py` (clase `Settings`), documentados en `.env.example`.

**Rationale**:
- Consistente con Principio V (configuración vía entorno)
- Permite ajuste sin rebuild de imagen Docker
- Defaults razonables: 5 fallos consecutivos, 30s recovery timeout

**Alternatives considered**:
1. Valores hardcodeados: Rechazado — viola Principio V (configuración vía entorno)
2. Añadir a `.env` directamente: Rechazado — inconsistente con patrón pydantic-settings del proyecto
