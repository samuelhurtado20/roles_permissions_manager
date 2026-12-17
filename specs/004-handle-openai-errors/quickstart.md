# Quickstart: Handle OpenAI API Errors

Guía de validación para verificar que los errores de OpenAI devuelven códigos HTTP semánticos en lugar de 500.

## Prerrequisitos

- Docker corriendo (o Python 3.11+ localmente)
- Dependencias instaladas: `pip install -r requirements.txt`
- Variables en `.env`: `OPENAI_API_KEY` (válida o inválida para probar auth), `CIRCUIT_BREAKER_THRESHOLD=5`, `CIRCUIT_BREAKER_TIMEOUT=30`

## Levantar el proyecto

```bash
docker compose up --build
# o localmente:
python -m venv .venv && .\.venv\Scripts\activate && pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Validaciones

### Paso 1: Verificar que la aplicación inicia sin errores

```bash
curl http://localhost:8000/
curl http://localhost:8000/docs
curl http://localhost:8000/openapi.json
```
**Esperado**: 200 OK en todos.

---

### Paso 2: Probar RateLimitError (cuota agotada)

Si la cuenta tiene cuota agotada (o simula el error con un mock en tests):

```bash
curl -X POST "http://localhost:8000/openai/generate" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "¿Cuál es la capital de Francia?"}'
```

**Resultado esperado ANTES del fix**: HTTP 500 con traceback `openai.RateLimitError`
**Resultado esperado DESPUÉS del fix**: HTTP 429 (o 503) con JSON:
```json
{"detail": "OpenAI rate limit exceeded: insufficient quota"}
```

---

### Paso 3: Probar AuthenticationError (API key inválida)

Edita `.env` temporalmente con `OPENAI_API_KEY=sk-invalid` y reinicia:

```bash
curl -X POST "http://localhost:8000/openai/generate" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "test"}'
```

**Esperado**: HTTP 401 con `{"detail": "OpenAI authentication failed"}`

---

### Paso 4: Probar Circuit Breaker (simular 5 fallos)

Requiere prueba de integración (ver `tests/` si existen) o mock. Comportamiento esperado:

1. Realizar 5 peticiones que fallen (RateLimitError o APIError)
2. La 6ª petición debe devolver HTTP 503 en <100ms:
```json
{"detail": "AI service temporarily unavailable"}
```
3. En logs: entrada con `logger: circuit_breaker`, state: OPEN

---

### Paso 5: Verificar logging estructurado sin API key

Revisa los logs al provocar cualquier error de OpenAI:

```bash
docker logs rag_ubv-app-1 2>&1 | grep -E '"level":"ERROR"|"logger":"openai_service"'
```

**Esperado**: Entrada JSON con `error_type`, `endpoint`, `latency_ms`, mensaje. **NO** debe aparecer la API key completa.

---

### Paso 6: Verificar que /chat/ propaga errores semánticos

Si hay autenticación configurada, invocar `/chat/` (requiere Bearer token):

```bash
curl -X POST "http://localhost:8000/chat/" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{"question": "test"}'
```

**Esperado**: Errores OpenAI propagados como 429/503/504/401, no 500.

---

### Paso 7: Confirmar no regresiones en endpoints no-OpenAI

```bash
curl http://localhost:8000/users/
curl http://localhost:8000/roles/
curl http://localhost:8000/permissions/
```

**Esperado**: 200 OK o 401/403 por autenticación (sin errores 500 nuevos).

---

## Solución implementada (resumen)

1. **`app/services/openai_service.py`**: 
   - Importa `CircuitBreaker` y excepciones OpenAI
   - En `generate()`: verifica circuit breaker, captura excepciones, lanza `HTTPException` semántica
2. **`app/services/openai_client.py`**: 
   - `CircuitBreaker` existente sin cambios (se reutiliza)
3. **`app/core/config.py`**: 
   - Añadir `CIRCUIT_BREAKER_THRESHOLD` y `CIRCUIT_BREAKER_TIMEOUT` a clase `Settings`
4. **`.env.example`**: 
   - Documentar las dos nuevas variables con valores por defecto

---

## Códigos de estado HTTP mapeados

| Excepción OpenAI | Código HTTP | Descripción |
|------------------|-------------|-------------|
| `RateLimitError` | 429 | Cuota agotada / rate limit |
| `APITimeoutError` | 504 | Timeout de OpenAI |
| `APIError` (genérico) | 502 | Error de API de OpenAI |
| `AuthenticationError` | 401 | API key inválida |
| Circuit breaker OPEN | 503 | Servicio IA temporalmente no disponible |
