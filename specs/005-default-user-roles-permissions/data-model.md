# Data Model: Default User, Roles y Permisos

## Entities

### User
**Description**: System user with authentication credentials and role assignment.

**Attributes**:
| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | Integer | PK, autoincrement, index | Unique identifier |
| name | String(255) | NOT NULL | User's full name |
| email | String(255) | UNIQUE, NOT NULL, index | Email address (login identifier) |
| hashed_password | String(255) | NOT NULL | Bcrypt-hashed password |
| is_active | Boolean | DEFAULT true, NOT NULL | Account status |
| project_id | Integer | NULLABLE, index | Optional project association |
| role_id | Integer | FK → roles.id, index, NULLABLE | Assigned role |
| created_at | DateTime(timezone) | DEFAULT now() | Record creation timestamp |
| updated_at | DateTime(timezone) | DEFAULT now(), onupdate now() | Last update timestamp |

**Relationships**:
- `role`: Many-to-one with Role (via `role_id`); a user belongs to exactly one role
- `chat_records`: One-to-many with ChatRecord (user's chat history)

**Validation Rules** (from requirements):
- Email must be valid format (Pydantic `EmailStr`)
- Password must be 8-255 characters before hashing (Pydantic `Field(min_length=8, max_length=255)`)
- Name must be 1-255 characters
- Email must be unique (DB constraint + service check)
- Password must be bcrypt-hashed before storage (service layer)

**State Transitions**:
- `is_active: true` → `false` (deactivation, no deletion)
- `role_id`: can be updated to change user's permissions

---

### Role
**Description**: System role defining a set of permissions.

**Attributes**:
| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | Integer | PK, autoincrement, index | Unique identifier |
| name | String(255) | UNIQUE, NOT NULL, index | Role name (`admin`, `student`, `reader`) |
| description | String(500) | NULLABLE | Human-readable description |
| is_active | Boolean | DEFAULT true, NOT NULL | Role status |
| created_at | DateTime(timezone) | DEFAULT now() | Record creation timestamp |
| updated_at | DateTime(timezone) | DEFAULT now(), onupdate now() | Last update timestamp |

**Relationships**:
- `users`: One-to-many with User (role's assigned users)
- `permissions`: Many-to-many with Permission via `role_permissions` association table

**Validation Rules**:
- Name must be unique (DB constraint + service check)
- Name must be 1-255 characters
- Description max 500 characters
- Three default roles: `admin`, `student`, `reader` (seeded at initialization)

---

### Permission
**Description**: Individual permission granting access to a specific operation.

**Attributes**:
| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | Integer | PK, autoincrement, index | Unique identifier |
| name | String(255) | UNIQUE, NOT NULL, index | Permission name (`resource:action`) |
| description | String(500) | NULLABLE | Human-readable description |
| category | String(255) | NOT NULL, index | Resource category (`users`, `roles`, `permissions`, `documents`, `chat`, `admin`) |
| is_active | Boolean | DEFAULT true, NOT NULL | Permission status |
| created_at | DateTime(timezone) | DEFAULT now() | Record creation timestamp |
| updated_at | DateTime(timezone) | DEFAULT now(), onupdate now() | Last update timestamp |

**Relationships**:
- `roles`: Many-to-many with Role via `role_permissions` association table

**Validation Rules**:
- Name must be unique (DB constraint + service check)
- Category must match predefined resource categories
- Name format: `{category}:{action}` (e.g., `users:create`, `documents:read`)

---

### RolePermission (Association Table)
**Description**: Many-to-many relationship between Role and Permission.

**Attributes**:
| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| role_id | Integer | PK, FK → roles.id (ondelete=CASCADE) | Role reference |
| permission_id | Integer | PK, FK → permissions.id (ondelete=CASCADE) | Permission reference |

**Relationships**:
- Links Role and Permission bidirectionally

---

## Default Data (Seeded at Application Startup)

### Roles
| name | description | is_active |
|------|-------------|-----------|
| admin | Administrador con acceso completo al sistema | true |
| student | Estudiante con acceso a operaciones de matrícula y consulta | true |
| reader | Solo lectura de documentos y listados | true |

### Permissions
| name | category | description | is_active |
|------|----------|-------------|-----------|
| users:create | users | Crear nuevos usuarios | true |
| users:read | users | Consultar usuarios (listar, ver detalle) | true |
| users:update | users | Actualizar usuarios | true |
| users:delete | users | Eliminar usuarios | true |
| roles:create | roles | Crear nuevos roles | true |
| roles:read | roles | Consultar roles (listar, ver detalle) | true |
| roles:update | roles | Actualizar roles | true |
| roles:delete | roles | Eliminar roles | true |
| permissions:create | permissions | Crear nuevos permisos | true |
| permissions:read | permissions | Consultar permisos (listar, ver detalle) | true |
| permissions:update | permissions | Actualizar permisos | true |
| permissions:delete | permissions | Eliminar permisos | true |
| documents:create | documents | Ingestar/crear documentos | true |
| documents:read | documents | Consultar documentos (listar, buscar) | true |
| documents:update | documents | Actualizar metadatos de documentos | true |
| documents:delete | documents | Eliminar documentos del corpus | true |
| chat:create | chat | Crear conversaciones de chat | true |
| chat:read | chat | Consultar historial de chat | true |
| chat:update | chat | Actualizar registros de chat | true |
| chat:delete | chat | Eliminar registros de chat | true |
| admin:all | admin | Acceso administrativo completo (wildcard) | true |

### Role ↔ Permission Assignments

**admin** (all 21 permissions):
- users:create, users:read, users:update, users:delete
- roles:create, roles:read, roles:update, roles:delete
- permissions:create, permissions:read, permissions:update, permissions:delete
- documents:create, documents:read, documents:update, documents:delete
- chat:create, chat:read, chat:update, chat:delete
- admin:all

**student** (7 permissions):
- users:create (own profile), users:read (own profile), users:update (own profile)
- documents:read
- chat:create, chat:read
- permissions:read (optional, for self-service visibility)

**reader** (5 permissions):
- users:read (list only)
- documents:read
- chat:read
- roles:read
- permissions:read

### Default Admin User
| Field | Value |
|-------|-------|
| email | From `DEFAULT_ADMIN_EMAIL` env var (default: `samuelhurtado20@gmail.com`) |
| name | From `DEFAULT_ADMIN_NAME` env var (default: `samuel hurtado`) |
| hashed_password | Bcrypt hash of `DEFAULT_ADMIN_PASSWORD` env var |
| is_active | true |
| role_id | ID of `admin` role |
| project_id | NULL |

---

## Pydantic Schemas (Existing, No Changes Required)

### User Schemas (`app/schemas/user.py`)
- `UserBase`: email (EmailStr), name (str, 1-255), is_active (bool, default True), project_id (int?), role_id (int?)
- `UserCreate`: extends UserBase + password (str, 8-255)
- `UserOut`: extends UserBase + id (int), created_at (datetime), role_id (int?)

### Role Schemas (`app/schemas/role.py`)
- `RoleBase`: name (str, 1-255), description (str?, max 500), is_active (bool, default True)
- `RoleCreate`: extends RoleBase
- `RoleOut`: extends RoleBase + id (int), created_at (datetime), updated_at (datetime?)

### Permission Schemas (`app/schemas/permission.py`)
- `PermissionBase`: name (str, 1-255), description (str?, max 500), category (str, 1-255), is_active (bool, default True)
- `PermissionCreate`: extends PermissionBase
- `PermissionOut`: extends PermissionBase + id (int), created_at (datetime), updated_at (datetime?)

---

## Database Indexes (Existing)

| Table | Index | Columns | Unique |
|-------|-------|---------|--------|
| users | ix_users_email | email | yes |
| users | ix_users_role_id | role_id | no |
| users | ix_users_project_id | project_id | no |
| roles | ix_roles_name | name | yes |
| permissions | ix_permissions_name | name | yes |
| permissions | ix_permissions_category | category | no |
| role_permissions | ix_role_permissions_role_id | role_id | no |
| role_permissions | ix_role_permissions_permission_id | permission_id | no |

---

## Notes

- All entities already exist in the codebase (`app/models/`, `app/schemas/`, `app/services/`).
- This feature adds **initialization logic** (seeding default data) and **environment configuration**, not new models.
- The seed logic will be implemented in a lifespan event in `app/main.py`.
- Environment variables added to `app/core/config.py` and documented in `.env.example`.