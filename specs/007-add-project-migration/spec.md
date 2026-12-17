# Feature Specification: Add Project Infrastructure and Migration

**Feature Branch**: `007-add-project-migration`

**Created**: 2026-12-16

**Status**: Draft

**Input**: User description: "los endpoint no deberiaon pedir db session, tambien agrega tabla de projectos, cada documento chat y usuario permisos y roles deben pertenecer a un projecto y filtrarse por el proyecto del usurio logueado, creaporjecto por defecto project_ubv, y asigna todo lo existente a ese project_ubv, crea la migracion"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - P1: Endpoints should not require direct db session dependency

**Why this priority**: Route handlers must delegate all data access to service layer per constitution Principle I. Endpoints currently accepting `db_session` parameter violate this constraint and make testing harder.

**Independent Test**: Remove `db_session` parameter from an endpoint and verify it still works via service dependency injection; or add `db_session` to an endpoint that previously didn't have it and verify it delegates to service.

**Acceptance Scenarios**:
1. **Given** an endpoint with `db_session` parameter in its signature, **When** the parameter is removed and the route handler delegates to a service instance, **Then** the endpoint still functions correctly via the service's internal session management.
2. **Given** an endpoint without `db_session` parameter, **When** a new `db_session` parameter is added, **Then** the endpoint should not store the session directly but delegate to a service.

### User Story 2 - P2: Add projects table with default project project_ubv

**Why this priority**: All entities (users, roles, permissions, documents, chat) need project affiliation. A projects table is the foundation for project-level filtering.

**Independent Test**: Verify the projects table exists in the database schema and contains at least the default project project_ubv after migration.

**Acceptance Scenarios**:
1. **Given** a fresh database, **When** the migration runs, **Then** the projects table is created with id, name, description, created_at columns.
2. **Given** the migration runs against existing database, **Then** a default project with name project_ubv is inserted and all existing data is assigned to it.

### User Story 3 - P3: All entities belong to a project

**Why this priority**: Users, roles, permissions, documents, and chat records must have a project_id foreign key. This enables project-level data isolation and filtering.

**Independent Test**: After migration, verify that querying entities by project_id returns the correct filtered set, and that null project_id is not allowed (or has proper handling).

**Acceptance Scenarios**:
1. **Given** a user, role, permission, document, or chat record, **When** it is created, **Then** it has a non-null project_id referencing the projects table.
2. **Given** an entity without project_id, **When** it is queried, **Then** it is either rejected or assigned to the user's project context.

### User Story 4 - P4: Filtering by logged-in user's project

**Why this priority**: API endpoints must filter results based on the authenticated user's project affiliation, ensuring data isolation between projects.

**Independent Test**: Login as a user in project A, query an endpoint listing entities, verify only entities from project A are returned; repeat for project B.

**Acceptance Scenarios**:
1. **Given** a user authenticated in project X, **When** a GET endpoint lists entities, **Then** only entities with project_id = project X are returned.
2. **Given** a user authenticated without project assignment, **When** a listing endpoint is called, **Then** an appropriate error or empty result is returned.

### User Story 5 - P5: Migrate existing data to default project

**Why this priority**: All existing data (users, roles, permissions, documents, chat records) must be assigned to the default project project_ubv during migration, maintaining data integrity.

**Independent Test**: Run the migration against the existing database, then verify that all tables containing project_id have that field populated with the project_ubv project id.

**Acceptance Scenarios**:
1. **Given** existing data in tables without project_id, **When** the migration runs, **Then** all records are assigned project_id referencing project_ubv.
2. **Given** the migration re-runs, **Then** it is idempotent — already-assigned records are not duplicated or broken.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST not accept `db_session` as a parameter in API route handlers; session management must be handled by service layer
- **FR-002**: System MUST create a projects table with id, name (unique), description, created_at columns
- **FR-003**: System MUST add project_id (non-null Foreign Key → projects.id) to users, roles, permissions, documents, and chat tables
- **FR-004**: System MUST provide a default project with name project_ubv that all existing data is assigned to
- **FR-005**: System MUST filter all entity queries by the authenticated user's project_id
- **FR-006**: System MUST make migration idempotent — re-running does not break existing data
- **FR-007**: System MUST maintain backward compatibility during transition (existing queries without project filtering still work or are updated)

### Key Entities *(include if feature involves data)*

- **[Project]**: Represents an organizational unit that groups users, roles, permissions, documents, and chat records. Has id, name (unique), description, created_at.
- **[User]**: Now includes project_id foreign key to Projects. A user belongs to one project.
- **[Role]**: Now includes project_id foreign key to Projects. A role belongs to one project.
- **[Permission]**: Now includes project_id foreign key to Projects. A permission belongs to one project.
- **[Document]**: Now includes project_id foreign key to Projects. A document belongs to one project.
- **[Chat]**: Now includes project_id foreign key to Projects. A chat record belongs to one project.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: All API endpoints no longer have `db_session` in their handler signature (verified by code review)
- **SC-002**: Projects table exists with at least the project_ubv default project after migration
- **SC-003**: 100% of users, roles, permissions, documents, and chat records have a non-null project_id after migration
- **SC-004**: Querying entities filtered by project_id returns the correct subset for the authenticated user's project
- **SC-005**: Migration can be re-run without breaking existing data (idempotent)

## Assumptions

- Existing codebase has users, roles, permissions, documents, and chat records that need to be assigned to a project
- The default project name "project_ubv" is the designated organizational unit for this deployment
- Migration can add a non-nullable project_id column with a default value and later make it non-nullable after data is populated
- The service layer pattern (constitution Principle I) will be updated to manage sessions internally rather than passing them as parameters
- All existing data can be safely assigned to the default project project_ubv without data loss

## Additional Context

This feature addresses multiple interrelated requirements:
1. **Constitution compliance**: Fixes violations of Principle I (Service Layer Pattern) by removing db_session from endpoint handlers
2. **Data organization**: Provides the project infrastructure that was missing, enabling the multi-tenant data isolation needed for the Rag UVB system
3. **Migration requirement**: Creates the schema change and data migration in a single, reversible Alembic migration
4. **Security**: Enables project-level data isolation, ensuring users can only access data from their assigned project

## Additional Notes

- The user description was in Spanish; key technical terms were preserved (db session, project, migration) while the spec is written in English following project conventions
- The short name "add-project-migration" captures both the infrastructure additions (projects table, project_id fields) and the migration creation aspect
- This spec builds upon the existing codebase structure from the FastAPI backend, service layer, and Alembic migration system
- Related specs: 005-default-user-roles-permissions (default user/roles/permissions), 006-login-token-roles (authentication with JWT tokens)

---

**Generated with Claude Code** 🤖