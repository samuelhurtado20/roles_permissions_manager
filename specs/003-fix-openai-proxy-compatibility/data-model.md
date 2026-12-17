# Data Model: Fix OpenAI AsyncClient Proxy Compatibility

**No aplica** — Esta corrección no introduce nuevas entidades de datos ni cambia el esquema de base de datos existente. El único cambio es en la inicialización del cliente OpenAI en `app/services/openai_service.py`. Los modelos (`UBVDocument`, `UBVDocumentChunk`, etc.) y el esquema de base de datos permanecen sin modificar.

## Entidades Afectadas

No hay entidades nuevas. La única entidad involucrada es:

- **OpenAIService**: Servicio existente cuya única modificación es la inicialización del cliente HTTP. Sin campos nuevos, sin relaciones nuevas.

## Cambios al Esquema

Ninguno. La corrección es puramente de configuración/inicialización, sin alteraciones persistentes.
