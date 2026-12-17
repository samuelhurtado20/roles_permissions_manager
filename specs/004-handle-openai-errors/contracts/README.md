# Contratos de Interfaz: Handle OpenAI API Errors

La característica no expone ni modifica interfaces externas públicas. Los contratos de API existentes mantienen su estructura; solo se mejoran los códigos de error devueltos:

## Endpoints Afectados

### `POST /openai/generate`

| Escenario | Código HTTP | Cuerpo de respuesta |
|-----------|-------------|---------------------|
| Éxito (generación OK) | 200 | `{"response": "...", "model": "..."}` |
| OpenAI RateLimitError (429) | 429 o 503 | `{"detail": "OpenAI rate limit exceeded: ..."}` |
| OpenAI APITimeoutError | 504 | `{"detail": "OpenAI request timeout"}` |
| OpenAI APIError genérico | 502 | `{"detail": "OpenAI API error: ..."}` |
| OpenAI AuthenticationError (401) | 401 | `{"detail": "OpenAI authentication failed"}` |
| Circuit breaker OPEN | 503 | `{"detail": "AI service temporarily unavailable"}` |

### `POST /chat/`

| Escenario | Código HTTP | Cuerpo de respuesta |
|-----------|-------------|---------------------|
| Éxito (cache hit) | 200 | `ChatResponse` sin cambios |
| Éxito (generación nueva) | 201 | `ChatResponse` sin cambios |
| Error propagado de OpenAIService | 429/504/502/401/503 | JSON `{ "detail": ... }` |
| Fallo interno del service | 503 | `{"detail": "The AI service is temporarily unavailable..."}` |

## Nota

La corrección se realiza dentro de `app/services/openai_service.py` y reutiliza `app/services/openai_client.py` (CircuitBreaker). No se añaden ni modifican esquemas Pydantic ni rutas.
