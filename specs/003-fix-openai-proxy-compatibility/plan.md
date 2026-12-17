# Implementation Plan: Fix OpenAI AsyncClient Proxy Compatibility

**Branch**: `003-fix-openai-proxy-compatibility` | **Date**: 2026-12-16 | **Spec**: `specs/003-fix-openai-proxy-compatibility/spec.md`

**Input**: Feature specification from `/specs/003-fix-openai-proxy-compatibility/spec.md`

## Summary

El endpoint de OpenAI (`POST /openai/generate`, `POST /chat/`) falla con HTTP 500 porque el cliente `AsyncOpenAI` pasa el parámetro `proxies` al constructor de `AsyncClient` de httpx, el cual ya no lo acepta en versiones >= 0.27. Se crea un cliente HTTP personalizado y se pasa vía el parámetro `http_client` de `AsyncOpenAI`, eliminando el parámetro `proxies` no soportado y restaurando la funcionalidad de los endpoints de IA.

## Technical Context

**Language/Version**: Python 3.11+

**Primary Dependencies**: FastAPI, openai (Python SDK), httpx

**Storage**: N/A (no new database entities; no schema changes)

**Testing**: pytest

**Target Platform**: Linux server (Docker + Docker Compose locally)

**Project Type**: web-service

**Performance Goals**: Endpoints de OpenAI respondiendo en <2s bajo carga normal

**Constraints**: No cambiar la arquitectura de servicio; no introducir nuevas dependencias; mantener compatibilidad con `.env` y configuración existente

**Scale/Scope**: Corrección puntual en `app/services/openai_service.py` y posiblemente `requirements.txt`; afecta solo a endpoints que dependen de `OpenAIService`

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Principle I: Service Layer Pattern
**PASS** — La corrección se realiza dentro de `app/services/openai_service.py`, que ya es el service existente. No se mueve lógica a los route handlers.

### Principle II: Model-Driven Database with Alembic Migrations
**PASS** — No se modifican modelos SQLAlchemy ni se añaden migraciones.

### Principle III: Schema Validation with Pydantic
**PASS** — No se añaden ni modifican esquemas Pydantic.

### Principle IV: RESTful Route Conventions
**PASS** — No se modifican rutas ni se añaden endpoints.

### Principle V: Environment-Based Configuration
**PASS** — Se mantiene `settings.OPENAI_API_KEY` como fuente de configuración; no se hardcodean secretos.

**GATE RESULT**: All constitution principles pass. Proceeding to Phase 0 research.

## Phase 0: Research

### Investigation: openai + httpx compatibility issue

**Decision**: Crear un `httpx.AsyncClient()` personalizado sin el parámetro `proxies` y pasarlo a `AsyncOpenAI` vía el parámetro `http_client`.

**Rationale**: 
- `openai==1.38.0` (pinado en `requirements.txt`) pasa internamente `proxies` al constructor de `httpx.AsyncClient`
- `httpx>=0.27.0` eliminó el parámetro `proxies` de `AsyncClient.__init__()`, causando el `TypeError`
- `AsyncOpenAI` acepta un parámetro `http_client` que permite inyectar un cliente httpx ya construido, bypassando la creación interna que pasa `proxies`
- No introduce nuevas dependencias (httpx ya está en requirements.txt)
- No cambia la arquitectura del servicio ni la configuración basada en `.env`

**Alternatives considered**:
1. **Pin httpx<0.27**: Rechazado — restringe innecesariamente una dependencia y podría causar conflictos con otras dependencias transitivas
2. **Upgrade openai a 2.x/3.x**: Rechazado — requeriría revisar cambios rotos en la API del SDK de OpenAI y es fuera del alcance de una corrección puntual
3. **Eliminar proxies del código de openai (monkey-patch)**: Rechazado — frágil, difícil de mantener, y se rompería en cualquier actualización del SDK

**Resolved NEEDS CLARIFICATION**: No hay marcadores `[NEEDS CLARIFICATION]` pendientes en el spec. Todos los aspectos están resueltos con valores por defecto razonables.

## Phase 1: Design & Contracts

### data-model.md

No hay nuevas entidades de datos ni cambios al esquema de base de datos. La corrección afecta únicamente la inicialización del cliente HTTP en `OpenAIService`. El `data-model.md` no aplica para esta característica (sin datos persistentes nuevos).

### contracts/

La característica no expone nuevas interfaces externas. Los endpoints existentes (`/openai/generate`, `/chat/`) mantienen sus contratos actuales (request/response sin cambios). No se requiere un archivo de contrato nuevo.

### quickstart.md

Creado con pasos de validación para confirmar que los endpoints de OpenAI funcionan tras la corrección.

---

**Structure Decision**: Single project (DEFAULT). El repositorio tiene una sola aplicación FastAPI bajo `app/`. No hay frontend separado ni estructura multi-proyecto.

**Complexity Tracking**: No violations. No tabla necesaria.
