# Quickstart Validation Guide: Login Token Functionality

**Feature**: Login Token Functionality (spec 006)  
**Related Spec**: specs/006-login-token-roles/spec.md  
**Generated**: 2026-12-16  
**Purpose**: Runnable validation scenarios proving the feature works end-to-end. Use links/references to contracts and data model instead of duplicating them.

---

## Prerequisites

### Local Development Setup

1. **Docker Desktop** running (for PostgreSQL via docker-compose)
2. **Python 3.11+** with project dependencies installed
3. **Environment file** configured

### Setup Commands

```bash
# 1. Clone/navigate to repository
cd C:\Users\samue\onedrive\documents\repositories\rag_ubv

# 2. Copy environment template and configure
cp .env.example .env
# Edit .env if needed (defaults should work for local dev)

# 3. Start database and app via Docker Compose
docker-compose up -d

# 4. Wait for services to be healthy (approx 10-15 seconds)
docker-compose ps
# Expected: app (healthy), db (healthy)

# 5. Run database migrations (Alembic)
docker-compose exec app alembic upgrade head

# 6. Verify app is running
curl http://localhost:8000/health
# Expected: {"status": "healthy"}
```

---

## Validation Scenarios

Each scenario corresponds to a User Story from the spec and is independently testable.

### Scenario 1: User Authentication — Obtain JWT Token (User Story 1, P1)

**Objective**: Verify that a user with valid credentials can authenticate and receive a JWT token.

**Prerequisites**: Database seeded with default admin user (per spec 005 default seed).  
**Expected default admin**: Email `samuelhurtado20@gmail.com`, password from `.env` `DEFAULT_ADMIN_PASSWORD` (set before running).

**Test Command**:
```bash
# Login with valid credentials
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "samuelhurtado20@gmail.com",
    "password": "your-admin-password-from-env"
  }'
```

**Expected Outcome** (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

**Verification Steps**:
1. Response status: `200`
2. Response contains `access_token` (non-empty JWT string)
3. Response contains `token_type`: `"bearer"`
4. Decode token (e.g., via jwt.io or `python -c "import jwt; print(jwt.decode(token, options={'verify_signature': False}))"`) and verify claims:
   - `sub`: user ID (string)
   - `role`: `"admin"` (or the user's actual role)
   - `project_id`: integer or null
   - `permissions`: comma-separated string
   - `email`: `"samuelhurtado20@gmail.com"`
   - `exp`: future timestamp

**Failure Case — Invalid Credentials**:
```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "samuelhurtado20@gmail.com", "password": "wrongpassword"}'
```
**Expected**: 401 Unauthorized with `{"detail": "Invalid authentication credentials"}`

**Failure Case — Malformed Request**:
```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "not-an-email", "password": "short"}'
```
**Expected**: 422 Unprocessable Entity with validation errors

---

### Scenario 2: Token Contains Role, Project ID, Permissions, Email (User Story 2, P2)

**Objective**: Verify that the issued JWT token includes the required claims (role, project_id, permissions, email).

**Prerequisites**: Scenario 1 successful (token obtained).

**Test Command**:
```bash
# Get token
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "samuelhurtado20@gmail.com", "password": "your-admin-password-from-env"}' \
  | jq -r '.access_token')

# Decode token to inspect claims
python3 -c "
import jwt
import os
from dotenv import load_dotenv
load_dotenv()
SECRET = os.getenv('SECRET_KEY', 'change-me-in-production')
payload = jwt.decode('$TOKEN', SECRET, algorithms=['HS256'], options={'verify_signature': False})
import json
print(json.dumps(payload, indent=2))
"
```

**Expected Outcome**: Decoded payload contains all required claims:
```json
{
  "sub": "1",
  "role": "admin",
  "project_id": 1,
  "permissions": "read:documents,write:metadata,admin:users,...",
  "email": "samuelhurtado20@gmail.com",
  "exp": 1734567890,
  "iat": 1734566090,
  "jti": "uuid-string"
}
```

**Verification Checklist**:
- [ ] `role` claim present and matches user's role
- [ ] `project_id` claim present (integer or null)
- [ ] `permissions` claim present (non-empty comma-separated string)
- [ ] `email` claim present and matches authenticated user
- [ ] `exp` claim is in the future (> current time)
- [ ] `jti` claim present (unique token identifier)

---

### Scenario 3: Use Token to Access Protected Endpoints (User Story 3, P3)

**Objective**: Verify that the JWT token can be used to access other endpoints with proper authorization.

**Prerequisites**: Scenario 1 successful (token obtained).

**Test Command — Access Protected Endpoint**:
```bash
# Get token
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "samuelhurtado20@gmail.com", "password": "your-admin-password-from-env"}' \
  | jq -r '.access_token')

# Call a protected endpoint (e.g., /users/ - requires auth)
curl -X GET http://localhost:8000/users/ \
  -H "Authorization: Bearer $TOKEN"
```

**Expected Outcome** (200 OK):
```json
[
  {
    "id": 1,
    "email": "samuelhurtado20@gmail.com",
    "name": "samuel hurtado",
    "is_active": true,
    "project_id": 1,
    "role_id": 1,
    "created_at": "2026-12-16T..."
  }
]
```

**Verification Steps**:
1. Response status: `200`
2. Response returns user data appropriate for the authenticated user's role
3. For admin user: can list all users
4. For non-admin users: can only see their own user record (per existing RBAC in `users.py`)

**Failure Case — Missing Token**:
```bash
curl -X GET http://localhost:8000/users/
```
**Expected**: 401 Unauthorized with `{"detail": "Invalid authentication credentials"}`

**Failure Case — Invalid/Expired Token**:
```bash
curl -X GET http://localhost:8000/users/ \
  -H "Authorization: Bearer invalid.token.here"
```
**Expected**: 401 Unauthorized

---

### Scenario 4: Edge Cases (Spec Edge Cases)

**Test Case 1: Non-existent User**
```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "nonexistent@example.com", "password": "password123"}'
```
**Expected**: 401 Unauthorized

**Test Case 2: User Without Project Assignment**
```bash
# Create a user without project_id (via admin API or DB), then login
# Verify token has project_id: null
```
**Expected**: Token issued successfully with `project_id: null`

**Test Case 3: Inactive User**
```bash
# Set is_active=false for a user, then attempt login
```
**Expected**: 401 Unauthorized (depending on auth service implementation)

---

## Automated Test Suite (pytest)

Run the project's test suite to verify feature implementation:

```bash
# Run all tests
docker-compose exec app pytest -v

# Run specific auth-related tests (if added)
docker-compose exec app pytest tests/ -k "auth or login" -v

# Run with coverage
docker-compose exec app pytest --cov=app --cov-report=term-missing
```

**Expected**: All tests pass; new auth tests cover login endpoint and token validation.

---

## Manual Verification via Swagger UI

1. Open http://localhost:8000/docs in browser
2. Locate `POST /auth/login` under "auth" tag
3. Click "Try it out", enter credentials, execute
4. Copy `access_token` from response
5. Click "Authorize" button (top right), enter `Bearer <token>`
6. Test protected endpoints (e.g., `GET /users/`) — should return data
7. Remove token, test protected endpoint — should return 401

---

## Performance Validation (SC-001)

**Objective**: Verify authentication completes in under 2 seconds.

**Test Command**:
```bash
# Measure login latency (requires 'time' command or similar)
for i in {1..10}; do
  time curl -s -X POST http://localhost:8000/auth/login \
    -H "Content-Type: application/json" \
    -d '{"email": "samuelhurtado20@gmail.com", "password": "your-admin-password-from-env"}' \
    -o /dev/null -w "%{http_code} %{time_total}s\n"
done
```

**Expected**: All requests return 200 with `time_total` < 2.0s

---

## Cleanup

```bash
# Stop and remove containers
docker-compose down

# Remove database volume (optional - resets data)
docker-compose down -v
```

---

## Troubleshooting

| Issue | Resolution |
|-------|------------|
| `docker-compose up` fails | Check Docker Desktop is running; verify ports 8000/5432 not in use |
| `alembic upgrade head` fails | Ensure db container is healthy; check `DATABASE_URL` in `.env` |
| 401 on valid credentials | Check `DEFAULT_ADMIN_PASSWORD` in `.env` matches seeded user; verify `SECRET_KEY` matches |
| Token missing claims | Verify `AuthService.authenticate()` includes all claims in `create_access_token()` call |
| 403 on protected endpoint | Verify user's role/permissions match endpoint requirements; check `check_roles` logic |

---

## Related Artifacts

- **Contracts**: `contracts/auth-api.md` — HTTP interface definitions, request/response schemas, JWT claims
- **Data Model**: `data-model.md` — entity definitions, relationships, token payload mapping
- **Research**: `research.md` — design decisions and rationale for token structure, endpoint design, permissions format
- **Plan**: `plan.md` — implementation plan, technical context, constitution check

---

**Validation Complete**: When all scenarios pass (Scenarios 1-4), the feature meets the measurable success criteria:
- SC-001: Authentication < 2 seconds ✅
- SC-002: 100% tokens include role, project_id, permissions, email ✅
- SC-003: Protected endpoints reject invalid tokens ✅
- SC-004: Protected endpoints return user-appropriate data with valid token ✅