# Quickstart: Fix OpenAI AsyncClient Proxy Compatibility

Guía de validación rápida para verificar que la corrección soluciona el error de compatibilidad del cliente OpenAI.

## Prerrequisitos

- Docker corriendo (o Python 3.11+ localmente)
- Dependencias instaladas: `pip install -r requirements.txt`
- Variable `OPENAI_API_KEY` configurada en `.env` (consultar `.env.example`)

## Pasos para levantar el proyecto

```bash
# Desde el directorio raíz del proyecto
docker compose up --build
```

O localmente:

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

## Validar la corrección

### Paso 1: Verificar que la aplicación inicia

```bash
# La aplicación debe iniciar sin errores
# Deberías ver: "Application startup complete"
```

### Paso 2: Probar endpoint OpenAI generate

```bash
curl -X POST "http://localhost:8000/openai/generate" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "¿Cuál es la capital de Francia?"}'
```

**Resultado esperado**: HTTP 200 con respuesta de OpenAI, ej:
```json
{
  "response": "La capital de Francia es París."
}
```

**Resultado antes de la corrección**: HTTP 500 con `TypeError: AsyncClient.__init__() got an unexpected keyword argument 'proxies'`

### Paso 3: Probar endpoint de chat con caché semántico

```bash
curl -X POST "http://localhost:8000/chat/" \
  -H "Content-Type: application/json" \
  -d '{"question": "¿Cómo affecta el cambio climático a la agricultura?"}'
```

**Resultado esperado**: HTTP 200 con respuesta generada o caché hit, sin error 500.

### Paso 4: Verificar que endpoints no relacionados siguen funcionando

```bash
curl http://localhost:8000/docs
curl http://localhost:8000/openapi.json
```

**Resultado esperado**: 200 OK en ambos casos.

## Solución implementada

La corrección se realizó en `app/services/openai_service.py` creando un cliente httpx personalizado y pasándolo a `AsyncOpenAI` vía el parámetro `http_client`:

```python
import httpx
from openai import AsyncOpenAI

class OpenAIService:
    def __init__(self):
        # Crear cliente httpx personalizado para evitar parámetro proxies no soportado
        http_client = httpx.AsyncClient()
        self.client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            http_client=http_client
        )
```

Esto bypassa la creación interna de `httpx.AsyncClient` por parte del SDK de OpenAI, la cual pasaba el parámetro `proxies` no compatible con httpx >= 0.27.0.

## Verificar que no hay regresiones

- Endpoints `/`, `/docs`, `/openapi.json` continúan funcionando
- Endpoints de usuarios, roles, permisos sin cambios
- Migraciones de base de datos sin afectar
- Funcionalidad de chat existente sin regresiones
