# Feature Specification: Default User, Roles y Permisos

**Feature Branch**: `005-default-user-roles-permissions`

**Created**: 2026-12-16

**Status**: Ready for Planning

**Input**: User description: "create user por defecto, roles y permisos. el usuario debe ser samuelhurtado20@gmail.com samuel hurtado role admin. roles admin, student, reader, determina los roles basado en funcionalidades existentes"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Usuario administrador por defecto (Priority: P1)

Un usuario administrador se crea automáticamente con credenciales predeterminadas al inicializar el sistema. Este usuario debe estar disponible inmediatamente para pruebas y desarrollo sin requerir configuración manual previa.

**Why this priority**: Permite inicio rápido del sistema y desarrollo inmediato. Sin un usuario admin por defecto, los desarrolladores deben crear uno manualmente antes de probar cualquier funcionalidad.

**Independent Test**: Verificar que el usuario `samuelhurtado20@gmail.com` con nombre `samuel hurtado` y rol `admin` existe en la base de datos después de la inicialización del sistema y puede autenticarse correctamente con su contraseña.

**Acceptance Scenarios**:

1. **Given** un sistema recién inicializado, **When** el sistema carga los datos por defecto, **Then** el usuario `samuelhurtado20@gmail.com` con nombre `samuel hurtado` y rol `admin` existe en la tabla `users` y su contraseña está hasheada usando bcrypt.

2. **Given** las credenciales del usuario por defecto (email `samuelhurtado20@gmail.com` y su contraseña configurada), **When** se intenta autenticar, **Then** la autenticación tiene éxito y se devuelve el token/sesión de usuario con rol `admin`.

3. **Given** credenciales incorrectas, **When** se intenta autenticar, **Then** se rechaza el acceso con respuesta 401 y no se crea sesión.

---

### User Story 2 - Roles del sistema (Priority: P1)

El sistema define tres roles con permisos diferenciados: `admin` (administrador completo), `student` (estudiante con acceso limitado) y `reader` (lectura sola). Estos roles se basan en las funcionalidades existentes del sistema y determinan qué operaciones puede ejecutar cada usuario.

**Why this priority**: Los roles son la base de control de acceso del sistema. Sin roles definidos, no es posible restringir ni autorizar ninguna operación del sistema.

**Independent Test**: Verificar que los tres roles `admin`, `student`, `reader` existen en la tabla `roles` y tienen permisos distintos asignados mediante la tabla de asociación `role_permissions`.

**Acceptance Scenarios**:

1. **Given** un sistema sin roles predefinidos, **When** se cargan los roles por defecto, **Then** existen exactamente tres roles: `admin`, `student`, `reader`, cada uno con una descripción distinta y activos.

2. **Given** el rol `admin`, **When** se listan sus permisos, **Then** tiene acceso total a todas las operaciones del sistema (CRUD de usuarios, roles, permisos, documentos, chat).

3. **Given** el rol `student`, **When** se listan sus permisos, **Then** tiene acceso a operaciones de lectura y matrícula, pero no a eliminación ni configuración del sistema.

4. **Given** el rol `reader`, **When** se listan sus permisos, **Then** tiene acceso solo a operaciones de consulta/lectura (listar usuarios, documentos, chat) sin capacidades de modificación.

---

### User Story 3 - Permisos por rol (Priority: P2)

Los permisos específicos se asignan a cada rol basándose en las funcionalidades existentes del sistema. Los permisos determinan qué endpoints API y operaciones puede ejecutar cada rol.

**Why this priority**: Los permisos específicos traducen los roles en capacidades concretas. Sin asignaciones de permisos claras, los roles no tienen significado operativo.

**Independent Test**: Verificar que cada rol tiene asignados los permisos correspondientes y que intentar ejecutar operaciones fuera de esos permisos resulta en rechazo 403.

**Acceptance Scenarios**:

1. **Given** el rol `admin`, **When** se intentan todas las operaciones CRUD, **Then** todas tienen éxito (200/201/204).

2. **Given** el rol `student`, **When** se intenta crear un usuario o eliminar un documento, **Then** se recibe 403 Forbidden.

3. **Given** el rol `reader`, **When** se intenta crear, actualizar o eliminar cualquier recurso, **Then** se recibe 403 Forbidden.

4. **Given** cualquier rol (student, reader), **When** se consultan listados de datos, **Then** el acceso tiene éxito (200).

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST crear automáticamente un usuario administrador por defecto con email `samuelhurtado20@gmail.com`, nombre `samuel hurtado`, contraseña hasheada con bcrypt y rol `admin` al inicializar el sistema por primera vez, sin requerir configuración manual. La contraseña debe ser configurable mediante variable de entorno o archivo de configuración (no hardcodeada).

- **FR-002**: System MUST definir tres roles en la base de datos al inicializar: `admin` (administrador con acceso completo), `student` (estudiante con acceso limitado a operaciones de matrícula y consulta) y `reader` (solo lectura de documentos y listados).

- **FR-003**: System MUST asignar permisos a cada rol basándose en las funcionalidades existentes del sistema, utilizando la tabla de asociación `role_permissions` para establecer qué operaciones puede ejecutar cada rol.

- **FR-004**: System MUST el rol `admin` tener permisos completos de CRUD sobre usuarios, roles, permisos, documentos y operaciones de chat, permitiendo creación, lectura, actualización y eliminación de todos los recursos.

- **FR-005**: System MUST el rol `student` tener permisos de creación y lectura propia, lectura de documentos y listados, pero estar restringido de operaciones de eliminación y configuración del sistema (403 Forbidden en intentos no autorizados).

- **FR-006**: System MUST el rol `reader` tener permisos solo de lectura/consulta: listar usuarios, documentos y operaciones de chat, sin capacidades de creación, actualización o eliminación (403 Forbidden en intentos no autorizados).

- **FR-007**: System MUST hashear la contraseña del usuario por defecto usando bcrypt antes de almacenarla en la base de datos, siguiendo el patrón ya existente en `app/services/user_service.py`.

- **FR-008**: System MUST la asignación de permisos a roles debe basarse en las funcionalidades API existentes (endpoints `/users`, `/roles`, `/permissions`, `/chat`, `/documents`) sin introducir implementaciones nuevas.

- **FR-009**: System MUST cualquier intento de autenticación con credenciales incorrectas o roles no autorizados recibe rechazo 401 (credenciales inválidas) o 403 (rol no autorizado), sin mover archivos ni crear registros secundarios.

---

## Key Entities *(include if feature involves data)*

- **User**: Usuario del sistema. Atributos: identificador único, email (único), nombre, contraseña hasheada con bcrypt, rol activo/inactivo, fecha de creación. Pertenece a exactamente un rol a través de `role_id`.

- **Role**: Rol del sistema. Atributos: identificador único, nombre (único: `admin`, `student`, `reader`), descripción, activo/inactivo, fecha de creación. Tiene muchos permisos a través de la tabla `role_permissions` y muchos usuarios.

- **Permission**: Permiso del sistema. Atributos: identificador único, nombre (descriptivo de la operación), categoría (users, roles, permissions, documents, chat, admin), activo/inactivo, fecha de creación. Pertenece a muchos roles a través de `role_permissions`.

- **RolePermission** (asociación many-to-many): Relaciona roles con permisos. Contiene `role_id` y `permission_id` como clave compuesta.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Un sistema recién inicializado crea automáticamente el usuario `samuelhurtado20@gmail.com` con nombre `samuel hurtado`, rol `admin` y contraseña hasheada; este usuario puede autenticarse con su contraseña configurada inmediatamente después del inicio.

- **SC-002**: Los tres roles del sistema (`admin`, `student`, `reader`) existen en la base de datos después de la inicialización, cada uno con al menos un permiso asignado y estado activo.

- **SC-003**: El rol `admin` puede ejecutar todas las operaciones CRUD (create, read, update, delete) sobre usuarios, roles, permisos, documentos y chat sin restricciones.

- **SC-004**: El rol `student` puede ejecutar operaciones de creación propia, lectura propia y listados, pero recibe 403 al intentar operaciones de eliminación o configuración del sistema.

- **SC-005**: El rol `reader` puede ejecutar solo operaciones de consulta/lectura (listar recursos) y recibe 403 al intentar crear, actualizar o eliminar cualquier recurso.

- **SC-006**: Cualquier intento de autenticación con credenciales incorrectas (email/contraseña que no coinciden con el usuario por defecto) recibe respuesta 401 Unauthorized sin efectos secundarios.

- **SC-007**: El sistema rechaza autenticación para usuarios que no tengan rol `admin`, `student` o `reader` registrado, devolviendo 403 Forbidden.

---

## Assumptions

- **Contraseña bcrypt**: El sistema ya usa passlib con bcrypt para hashing de contraseñas en `app/services/user_service.py` (patrón existente), por lo que la contraseña del usuario por defecto se hasheará usando el mismo algoritmo. La contraseña no se hardcodea; se configura mediante variable de entorno o archivo `.env`.

- **Roles determinados por funcionalidad**: Los permisos de los roles `student` y `reader` se determinan analizando los endpoints API existentes y sus controles de acceso, siguiendo el patrón de roles ya implementados en el sistema (sin introducir nuevas implementaciones).

- **Usuario por defecto único**: Solo se crea un usuario administrador por defecto. Si el usuario ya existe (rehidratación), el sistema no lo vuelve a crear ni lanza error.

- **Roles ya mapeados a permisos**: Los permisos existentes en la tabla `permissions` o que se deriven de los endpoints API cubren las necesidades de los tres roles sin requerir crear permisos nuevos desde cero.

- **Sin migración de datos previa**: El usuario por defecto y los roles se inicializan en la primera ejecución del sistema. No hay datos preexistentes que deban migrarse o preservarse.

- **Base de datos PostgreSQL disponible**: La extensión pgvector y la base de datos están disponibles en todos los entornos (local y contenedor), tal como está configurado en la constitución del proyecto.

- **Tabla role_permissions existente**: La tabla de asociación many-to-many entre roles y permisos ya está definida en el modelo de base de datos (migración 0001 y siguientes).

- **Roles admin, student, reader no existen previamente**: Se asume que al inicializar por primera vez no hay estos roles en la base de datos. Si ya existen, el sistema maneja el escenario sin duplicados (ver FR-002).

- **Patrón de autenticación JWT**: El sistema usa python-jose (JWT, HS256) para autenticación, tal como está documentado en la constitución. Los roles se incluyen en el token de acceso para autorización de endpoints.