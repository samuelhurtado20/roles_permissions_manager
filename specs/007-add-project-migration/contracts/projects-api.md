# Projects API Contracts

**Feature**: Add Project Infrastructure and Migration (spec 007)  
**Related Spec**: specs/007-add-project-migration/spec.md  
**Generated**: 2026-12-16  
**Purpose**: Define the HTTP interface contracts for project management and project-aware endpoints.

---

## Endpoint: GET /projects/

List all projects accessible to the authenticated user.

### Request

```http
GET /projects/
Authorization: Bearer <access_token>
```

### Responses

#### 200 OK
```http
HTTP/1.1 200 OK
Content-Type: application/json

[
  {
    "id": 1,
    "name": "project_ubv",
    "description": "Default project for UBV system",
    "created_at": "2026-12-16T..."
  }
]
```

**Response Schema** (`ProjectOut`):
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| id | integer | Yes | Project unique identifier |
| name | string | Yes | Project name |
| description | string | No | Human-readable description |
| created_at | datetime | Yes | Creation timestamp |

#### 401 Unauthorized
```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer

{
  "detail": "Invalid authentication credentials"
}
```

#### 403 Forbidden
```http
HTTP/1.1 403 Forbidden

{
  "detail": "Not authorized to access projects"
}
```

---

## Endpoint: POST /projects/

Create a new project. Admin only.

### Request

```http
POST /projects/
Content-Type: application/json
Authorization: Bearer <access_token>

{
  "name": "new-project",
  "description": "A new project for organizing resources"
}
```

**Request Schema** (`ProjectCreate`):
| Field | Type | Required | Constraints |
|-------|------|----------|-------------|
| name | string | Yes | Min 1 char, max 255 chars; must be unique |
| description | string | No | Max 500 chars |

### Responses

#### 201 Created
```http
HTTP/1.1 201 Created
Content-Type: application/json

{
  "id": 2,
  "name": "new-project",
  "description": "A new project for organizing resources",
  "created_at": "2026-12-16T..."
}
```

**Response Schema** (`ProjectOut`): Same as GET /projects/ 200 response.

#### 400 Bad Request
```http
HTTP/1.1 400 Bad Request

{
  "detail": "Project with name 'existing-project' already exists"
}
```

#### 401 Unauthorized / 403 Forbidden
Same as GET /projects/ responses.

---

## Endpoint: GET /projects/{project_id}

Get a specific project by id.

### Request

```http
GET /projects/1
Authorization: Bearer <access_token>
```

### Responses

#### 200 OK
```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "id": 1,
  "name": "project_ubv",
  "description": "Default project for UBV system",
  "created_at": "2026-12-16T..."
}
```

#### 404 Not Found
```http
HTTP/1.1 404 Not Found

{
  "detail": "Project not found"
}
```

#### 401 Unauthorized / 403 Forbidden
Same as above.

---

## Endpoint: PUT /projects/{project_id}

Update a project. Admin only.

### Request

```http
PUT /projects/1
Content-Type: application/json
Authorization: Bearer <access_token>

{
  "name": "project_ubv-updated",
  "description": "Updated default project description"
}
```

### Responses

#### 200 OK
Same response as GET /projects/{project_id}.

#### 404 Not Found
Same as GET /projects/{project_id}.

#### 401 Unauthorized / 403 Forbidden
Same as above.

---

## Endpoint: DELETE /projects/{project_id}

Delete a project. Admin only. Cannot delete project_ubv.

### Request

```http
DELETE /projects/2
Authorization: Bearer <access_token>
```

### Responses

#### 204 No Content
```http
HTTP/1.1 204 No Content
```

#### 404 Not Found
```http
HTTP/1.1 404 Not Found

{
  "detail": "Project not found"
}
```

#### 403 Forbidden
```http
HTTP/1.1 403 Forbidden

{
  "detail": "Cannot delete the default project 'project_ubv'"
}
```

#### 401 Unauthorized
Same as above.

---

## Endpoint: GET /users/ (project-filtered)

List users filtered by the authenticated user's project.

### Request

```http
GET /users/
Authorization: Bearer <access_token>
```

### Query Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| skip | integer | No | Pagination offset, default 0 |
| limit | integer | No | Page size, default 100 |

### Responses

#### 200 OK
```http
HTTP/1.1 200 OK
Content-Type: application/json

[
  {
    "id": 1,
    "email": "user@example.com",
    "name": "Full Name",
    "is_active": true,
    "project_id": 1,
    "role_id": 1,
    "created_at": "2026-12-16T..."
  }
]
```

**Response Schema** (`UserOut`): Existing user schema with `project_id` included.

#### 401 Unauthorized
Same as above.

---

## Endpoint: GET /roles/ (project-filtered)

List roles filtered by the authenticated user's project.

### Request

```http
GET /roles/
Authorization: Bearer <access_token>
```

### Query Parameters
Same as GET /users/ (skip, limit).

#### 200 OK
```http
HTTP/1.1 200 OK
Content-Type: application/json

[
  {
    "id": 1,
    "name": "admin",
    "description": "Administrador con acceso completo al sistema",
    "project_id": 1,
    "created_at": "2026-12-16T..."
  }
]
```

**Response Schema** (`RoleOut`): Existing role schema with `project_id` included.

#### 401 Unauthorized
Same as above.

---

## Endpoint: GET /permissions/ (project-filtered)

List permissions filtered by the authenticated user's project.

### Request

```http
GET /permissions/
Authorization: Bearer <access_token>
```

### Query Parameters
Same as GET /users/ (skip, limit).

#### 200 OK
```http
HTTP/1.1 200 OK
Content-Type: application/json

[
  {
    "id": 1,
    "name": "users:read",
    "description": "Consultar usuarios (listar, ver detalle)",
    "category": "users",
    "project_id": 1,
    "created_at": "2026-12-16T..."
  }
]
```

**Response Schema** (`PermissionOut`): Existing permission schema with `project_id` and `category` included.

#### 401 Unauthorized
Same as above.

---

## Endpoint: GET /documents/ (project-filtered)

List documents filtered by the authenticated user's project.

### Request

```http
GET /documents/
Authorization: Bearer <access_token>
```

### Query Parameters
Same as GET /users/ (skip, limit).

#### 200 OK
```http
HTTP/1.1 200 OK
Content-Type: application/json

[
  {
    "id": 1,
    "name": "document_1.pdf",
    "path": "ubv_docs/raw/1.pdf",
    "is_processed": true,
    "project_id": 1,
    "user_id": 1,
    "created_at": "2026-12-16T..."
  }
]
```

**Response Schema** (`DocumentOut`): Existing document schema with `project_id` and `is_processed` included.

#### 401 Unauthorized
Same as above.

---

## Endpoint: GET /chat/ (project-filtered)

List chat records filtered by the authenticated user's project.

### Request

```http
GET /chat/
Authorization: Bearer <access_token>
```

### Query Parameters
Same as GET /users/ (skip, limit).

#### 200 OK
```http
HTTP/1.1 200 OK
Content-Type: application/json

[
  {
    "id": 1,
    "content": "Hello, how can I help?",
    "user_id": 1,
    "project_id": 1,
    "role_name": "assistant",
    "created_at": "2026-12-16T..."
  }
]
```

**Response Schema** (`ChatOut`): Existing chat schema with `project_id` and `role_name` included.

#### 401 Unauthorized
Same as above.

---

## Pydantic Schemas (Reference)

### ProjectCreate
```python
from pydantic import BaseModel, Field

class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = Field(None, max_length=500)
```

### ProjectOut
```python
from pydantic import BaseModel
from datetime import datetime

class ProjectOut(BaseModel):
    id: int
    name: str
    description: str | None
    created_at: datetime

    class Config:
        from_attributes = True
```

### LoginRequest (from spec 006)
```python
from pydantic import BaseModel, EmailStr, Field

class LoginRequest(BaseModel):
    email: EmailStr = Field(..., max_length=255)
    password: str = Field(..., min_length=8, max_length=255)
```

### TokenResponse (from spec 006)
```python
from pydantic import BaseModel, Field

class TokenResponse(BaseModel):
    access_token: str = Field(..., description="JWT access token")
    token_type: str = Field(default="bearer", description="Token type (always 'bearer')")
```

---

## Summary of Contracts

| Contract | Format | Location |
|----------|--------|----------|
| GET /projects/ | HTTP/JSON (paginated list) | This document |
| POST /projects/ | HTTP/JSON (create) | This document |
| GET /projects/{id} | HTTP/JSON (retrieve) | This document |
| PUT /projects/{id} | HTTP/JSON (update) | This document |
| DELETE /projects/{id} | HTTP/JSON (delete) | This document |
| GET /users/ (filtered) | HTTP/JSON (paginated, filtered) | This document |
| GET /roles/ (filtered) | HTTP/JSON (paginated, filtered) | This document |
| GET /permissions/ (filtered) | HTTP/JSON (paginated, filtered) | This document |
| GET /documents/ (filtered) | HTTP/JSON (paginated, filtered) | This document |
| GET /chat/ (filtered) | HTTP/JSON (paginated, filtered) | This document |

---

**Related Artifacts**:
- Data Model: `data-model.md` — entity definitions and relationships
- Quickstart: `quickstart.md` — validation scenarios and test commands
- Research: `research.md` — design decisions and rationale
- Plan: `plan.md` — implementation plan, technical context, constitution check