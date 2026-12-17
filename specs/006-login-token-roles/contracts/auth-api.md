# Auth API Contracts

**Feature**: Login Token Functionality (spec 006)  
**Related Spec**: specs/006-login-token-roles/spec.md  
**Generated**: 2026-12-16  
**Purpose**: Define the HTTP interface contracts for authentication and token-based authorization.

---

## Endpoint: POST /auth/login

Authenticate a user with email and password, returning a JWT access token.

### Request

```http
POST /auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123"
}
```

**Request Schema** (`LoginRequest`):
| Field | Type | Required | Constraints |
|-------|------|----------|-------------|
| email | string | Yes | Valid email format, max 255 chars |
| password | string | Yes | Min 8 chars, max 255 chars |

### Responses

#### 200 OK — Authentication Successful
```http
HTTP/1.1 200 OK
Content-Type: application/json

{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**Response Schema** (`TokenResponse`):
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| access_token | string | Yes | JWT access token |
| token_type | string | Yes | Always "bearer" |

#### 401 Unauthorized — Invalid Credentials
```http
HTTP/1.1 401 Unauthorized
Content-Type: application/json
WWW-Authenticate: Bearer

{
  "detail": "Invalid authentication credentials"
}
```

**Response Schema** (`HTTPValidationError`):
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| detail | string | Yes | Error message |

#### 422 Unprocessable Entity — Validation Error
```http
HTTP/1.1 422 Unprocessable Entity
Content-Type: application/json

{
  "detail": [
    {
      "loc": ["body", "email"],
      "msg": "value is not a valid email address",
      "type": "value_error.email"
    }
  ]
}
```

---

## Authorization: Bearer Token

All protected endpoints require the `Authorization` header with the JWT token.

### Header Format
```http
Authorization: Bearer <access_token>
```

### Token Claims (JWT Payload)

The decoded JWT payload contains:

| Claim | Type | Required | Description |
|-------|------|----------|-------------|
| sub | string | Yes | User ID (integer as string) |
| role | string | Yes | User's role name (e.g., "ADMIN", "student", "READER") |
| project_id | integer | No | Assigned project ID (nullable) |
| permissions | string | Yes | Comma-separated permission names (e.g., "read:documents,write:metadata") |
| email | string | Yes | User's email address |
| exp | integer | Yes | Expiration timestamp (Unix epoch) |
| iat | integer | Yes | Issued-at timestamp (Unix epoch) |
| jti | string | Yes | JWT ID for revocation tracking |

### Protected Endpoint Behavior

When a protected endpoint receives a request with `Authorization: Bearer <token>`:

1. **Token Validation** (`app/utils/auth.py` `decode_access_token`):
   - Verify JWT signature using `SECRET_KEY` and `ALGORITHM` (HS256)
   - Verify `exp` claim is in the future
   - If invalid/expired: return 401 Unauthorized

2. **User Construction** (`app/utils/auth.py` `get_current_user`):
   - Extract `sub` (user ID), `role`, `project_id`, `email` from payload
   - Construct `User` object with `id`, `name`, `email`, `role`, `project_id`
   - Role is constructed from `payload.get("role", "STANDARD")`

3. **Authorization Check** (using `app/utils/auth.py` utilities):
   - `check_role(user, allowed_roles)`: returns True if user.role.name in allowed_roles
   - `check_roles(user, required_roles)`: returns True if user has ALL required roles (comma-separated logic)
   - `check_admin(user)`: returns True if user has "ADMIN" role
   - If unauthorized: return 403 Forbidden

### Error Responses

#### 401 Unauthorized — Missing/Invalid Token
```http
HTTP/1.1 401 Unauthorized
Content-Type: application/json
WWW-Authenticate: Bearer

{
  "detail": "Invalid authentication credentials"
}
```

#### 403 Forbidden — Insufficient Permissions
```http
HTTP/1.1 403 Forbidden
Content-Type: application/json

{
  "detail": "Not authorized to access this resource"
}
```

---

## Pydantic Schemas (Reference)

These schemas will be defined in `app/schemas/auth.py` (new) or added to `app/schemas/user.py`:

### LoginRequest
```python
from pydantic import BaseModel, EmailStr, Field

class LoginRequest(BaseModel):
    email: EmailStr = Field(..., max_length=255)
    password: str = Field(..., min_length=8, max_length=255)
```

### TokenResponse
```python
from pydantic import BaseModel, Field

class TokenResponse(BaseModel):
    access_token: str = Field(..., description="JWT access token")
    token_type: str = Field(default="bearer", description="Token type (always 'bearer')")

    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer"
            }
        }
```

---

## Route Registration (Reference)

The login endpoint will be added to a new router `app/api/routes/auth.py`:

```python
from fastapi import APIRouter, Depends, HTTPException, status
from app.schemas.auth import LoginRequest, TokenResponse
from app.services.auth_service import AuthService  # New service

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/login", response_model=TokenResponse)
def login(credentials: LoginRequest):
    """Authenticate user and return JWT access token."""
    service = AuthService()
    token = service.authenticate(credentials.email, credentials.password)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenResponse(access_token=token, token_type="bearer")
```

Registered in `app/main.py`:
```python
from app.api.routes.auth import router as auth_router
app.include_router(auth_router)
```

---

## Summary of Contracts

| Contract | Format | Location |
|----------|--------|----------|
| POST /auth/login | HTTP/JSON (request/response) | This document |
| Authorization header | HTTP Bearer token | This document |
| JWT token payload | JWT claims (this document) | This document |
| Pydantic request schema | Python class (`LoginRequest`) | `app/schemas/auth.py` (new) |
| Pydantic response schema | Python class (`TokenResponse`) | `app/schemas/auth.py` (new) |

---

**Related Artifacts**:
- Data Model: `data-model.md` — entity definitions and relationships
- Quickstart: `quickstart.md` — validation scenarios and test commands