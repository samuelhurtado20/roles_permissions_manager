# Contratos de Interfaz: Fix OpenAI AsyncClient Proxy Compatibility

**No aplica** — Esta corrección no expone ni modifica interfaces externas. Los endpoints existentes mantienen sus contratos actuales sin cambios:

- `POST /openai/generate` — Cuerpo de request y response sin cambios
- `POST /chat/` — Cuerpo de request y response sin cambios

La corrección afecta únicamente la inicialización interna del cliente OpenAI en `app/services/openai_service.py`, sin alterar los contratos de API visibles para el consumidor.
