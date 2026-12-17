# Quickstart: Default User, Roles y Permisos

Feature: `005-default-user-roles-permissions` · Prerequisites: [data-model.md](data-model.md) · Contrato: [contracts/auth-rbac.md](contracts/auth-rbac.md)

Guía de validación end-to-end. No incluye código de implementación: solo preparación, ejecución y resultados esperados de cada escenario.

## Prerequisites

1. Dependencias instaladas (`pip install -r requirements.txt`), incluyendo `fastapi`, `sqlalchemy`, `pgvector`, `pydantic-settings`, `python-jose`, `passlib[bcrypt]`, `python-dotenv`.
2. PostgreSQL con la extensión `vector` disponible. Con Docker Compose: `docker compose up -d db`.
3. Migraciones aplicadas hasta head (migración 0001 ya crea `users`, `roles`, `permissions`, `role_permissions`):
   ```bash
   alembic upgrade head
   alembic current   # debe mostrar 0003_ubv_documents_rag_schema (head)
   ```
4. `.env` configurado con las variables nuevas de esta feature (ver `.env.example` para la plantilla completa; `SECRET_KEY` y `DATABASE_URL` son obligatorias):
   ```env
   DEFAULT_ADMIN_EMAIL=<email configurado>
   DEFAULT_ADMIN_NAME=<nombre configurado>
   DEFAULT_ADMIN_PASSWORD=<contraseña segura>
   ```
5. Servidor en ejecución: `uvicorn app.main:app --reload` (API en `http://localhost:8000`, docs en `/docs`).
6. Tokens JWT de prueba (firmados con `SECRET_KEY`, mismo mecanismo que usa el chat):
   ```python
   from app.utils.auth import create_access_token
   admin  = create_access_token({"sub": 1, "role": "admin", "name": "Admin", "email": "admin@ubv.test"})
   student = create_access_token({"sub": 2, "role": "student", "name": "student", "email": "student@ubv.test"})
   reader = create_access_token({"sub": 3, "role": "reader", "name": "Reader", "email": "reader@ubv.test"})
   ```

## Scenario 1 — Inicialización del usuario por defecto y roles

1. Ejecutar `alembic upgrade head` para crear tablas de usuarios, roles, permisos.
2. Iniciar el servidor con las variables de entorno de DEFAULT_ADMIN_* configuradas.
3. Verificar que al iniciar:
   - La tabla `roles` contiene `admin`, `student`, `reader` (3 filas activas).
   - La tabla `permissions` contiene permisos para cada categoría (`users`, `roles`, `permissions`, `documents`, `chat`, `admin`).
   - La tabla `users` contiene el usuario con email de `DEFAULT_ADMIN_EMAIL` y rol `admin`.
   - La tabla `role_permissions` contiene las asignaciones de permisos a cada rol (21 para admin, 7 para student, 5 para reader).
   - La contraseña almacenada es un hash bcrypt (no texto plano).

Esperado (spec US1/US2): el usuario por defecto puede autenticarse con su contraseña configurada; los tres roles existen y están activos.

## Scenario 2 — Autenticación del usuario por defecto

1. Obtener un token JWT para el usuario por defecto con su contraseña configurada (endpoint de autenticación existente o creación directa del token con el email del usuario por defecto).
2. Usar ese token para llamar a `GET /users/` con rol `admin` → **200** con lista de usuarios.
3. Intentar autenticación con contraseña incorrecta → **401**.

Esperado (spec SC-001/SC-006): autenticación exitosa con credenciales correctas; rechazo 401 con credenciales incorrectas.

## Scenario 3 — RBAC: admin tiene acceso completo

1. Con token de rol `admin`:
   - `POST /users/` → **201** (puede crear usuarios)
   - `GET /users/` → **200** (puede listar usuarios)
   - `PUT /users/{id}` → **200** (puede actualizar)
   - `DELETE /users/{id}` → **204** (puede eliminar)
   - `POST /roles/`, `GET /roles/`, `DELETE /roles/{id}` → 201/200/204
   - `POST /permissions/`, `GET /permissions/`, `DELETE /permissions/{id}` → 201/200/204
   - `POST /chat/`, `GET /chat/history`, `DELETE /chat/{id}` → 201/200/204
   - `POST /documents/process`, `GET /documents/`, `DELETE /documents/{id}` → 200/200/204

Esperado (spec SC-003): admin puede ejecutar todas las operaciones CRUD sin restricciones.

## Scenario 4 — RBAC: student recibe 403 en operaciones restringidas

1. Con token de rol `student`:
   - `POST /users/` → **403** (no puede crear usuarios del sistema)
   - `DELETE /users/{id}` → **403** (no puede eliminar usuarios)
   - `POST /roles/` → **403** (no puede crear roles)
   - `DELETE /roles/{id}` → **403** (no puede eliminar roles)
   - `POST /permissions/` → **403** (no puede crear permisos)
   - `POST /chat/` → **201** (puede crear conversación de chat)
   - `GET /chat/history` → **200** (puede leer historial)
   - `GET /documents/` → **200** (puede listar documentos)

Esperado (spec SC-004): student puede crear/leer propios recursos pero recibe 403 en eliminación y configuración del sistema.

## Scenario 5 — RBAC: reader solo lectura

1. Con token de rol `reader`:
   - `POST /users/` → **403**
   - `PUT /users/{id}` → **403**
   - `DELETE /users/{id}` → **403**
   - `POST /roles/` → **403**
   - `POST /permissions/` → **403**
   - `DELETE /permissions/{id}` → **403**
   - `POST /documents/process` → **403**
   - `GET /documents/` → **200** (puede listar documentos)
   - `GET /chat/history` → **200** (puede leer historial de chat)

Esperado (spec SC-005): reader solo puede consultar; recibe 403 en cualquier operación de escritura/eliminación.

## Scenario 6 — Sin autenticación

1. Llamar a cualquier endpoint sin header `Authorization: Bearer <token>` → **401**.

Esperado (spec SC-006/SC-009): 401 Unauthorized sin efectos secundarios.

## Regression check

- El flujo de chat existente sigue operativo: `POST /chat/` con un usuario válido responde igual que antes.
- Suite existente: `pytest` — los tests previos de usuarios/roles/permisos/chat siguen verdes.
- No se rompen las rutas existentes ni se introduce comportamiento regresivo en migraciones.
