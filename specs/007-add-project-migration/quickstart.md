# Quickstart Validation Guide: Add Project Infrastructure and Migration

**Feature**: Add Project Infrastructure and Migration (spec 007)  
**Related Spec**: specs/007-add-project-migration/spec.md  
**Generated**: 2026-12-16  
**Purpose**: Runnable validation scenarios proving the feature works end-to-end.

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

### Scenario 1: Projects table exists with default project_ubv (User Story 2, P2)

**Objective**: Verify the projects table is created and contains the default project project_ubv after migration.

**Test Command**:
```bash
# Query the projects table via a psql-like query in the app container
docker-compose exec app python -c "
from app.db.session import SessionLocal
from app.models.project import Project
db = SessionLocal()
projects = db.query(Project).all()
print([(p.id, p.name) for p in projects])
# Expected: [(1, 'project_ubv')]
"

# Or via the new /projects/ endpoint
curl -s http://localhost:8000/projects/ -H "Authorization: Bearer $TOKEN"
```

**Expected Outcome**: The projects list contains at least the project_ubv project (id 1).

---

### Scenario 2: Existing data assigned to project_ubv (User Story 5, P5)

**Objective**: After migration, verify that all existing records (users, roles, permissions, documents, chat) have project_id pointing to project_ubv.

**Test Command**:
```bash
docker-compose exec app python -c "
from app.db.session import SessionLocal
from app.models.user import User
from app.models.role import Role
from app.models.permission import Permission
from app.models.document import Document
from app.models.chat import Chat

db = SessionLocal()
user = db.query(User).first()
role = db.query(Role).first()
perm = db.query(Permission).first()
doc = db.query(Document).first() if hasattr(Document, 'name') else None
chat = db.query(Chat).first()

print('User project_id:', user.project_id if user else None)
print('Role project_id:', role.project_id if role else None)
print('Permission project_id:', perm.project_id if perm else None)
# Expected: all project_id == 1 (the project_ubv id)
"
```

**Expected Outcome**: All queried entities have project_id = 1 (project_ubv id).

---

### Scenario 3: All new entities have project_id (User Story 3, P3)

**Objective**: Verify that newly created entities (user, role, permission, document, chat) have non-null project_id referencing the projects table.

**Test Command**:
```bash
# Create a new project via API
curl -s -X POST http://localhost:8000/projects/ -H "Content-Type: application/json" -d '{"name": "test-project"}'

# Then create a user in that project via admin API (requires admin auth)
# Verify new user has project_id == new project id
```

**Expected Outcome**: New records have project_id matching the new project's id.

---

### Scenario 4: Filtering by logged-in user's project (User Story 4, P4)

**Objective**: Verify that GET list endpoints return only entities from the authenticated user's project.

**Test Command**:
```bash
# Login (with valid credentials - requires DEFAULT_ADMIN_PASSWORD set in .env)
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "samuelhurtado20@gmail.com", "password": "your-password"}' \
  | jq -r '.access_token')

# Call GET /users/ with token
curl -s http://localhost:8000/users/ -H "Authorization: Bearer $TOKEN"

# Expected: returns only users from project_ubv (project_id == 1)
# If a user in another project existed, it should NOT appear
```

**Expected Outcome**: Only entities with project_id = the logged-in user's project_id are returned.

---

### Scenario 5: Endpoints no longer have db_session parameter (User Story 1, P1)

**Objective**: Verify route handlers no longer have `db_session` parameter.

**Test Command**:
```bash
cd C:\Users\samue\onedrive\documents/repositories/rag_ubv
# Check endpoint signatures (grep for db_session in route files)
grep -l "db_session" app/api/routes/*.py
# Expected: no files listed (no db_session in route handlers)

# Or inspect via Python
.venv/Scripts/python.exe -c "
import inspect
from app.api.routes.users import list_users
sig = inspect.signature(list_users)
params = list(sig.parameters.keys())
assert 'db_session' not in params, f'db_session found in {params}'
print('No db_session parameter in endpoint handler:', params)
"
```

**Expected Outcome**: No endpoint handler has db_session parameter.

---

### Scenario 6: Migration idempotency (User Story 5, P5 - acceptance scenario 2)

**Test Command**:
```bash
# Run migration again
docker-compose exec app alembic upgrade head

# Expected: no errors, no duplicate rows
docker-compose exec app python -c "
from app.db.session import SessionLocal
from app.models.project import Project
db = SessionLocal()
print(db.query(Project).count())  # Expected: 1 (only project_ubv)
"
```

**Expected Outcome**: Migration re-runs without error; project count remains 1.

---

## Automated Test Suite (pytest)

Run the project's test suite:

```bash
docker-compose exec app pytest -v
```

**Expected**: All tests pass; any new tests for project models and filtering should pass.

---

## Manual Verification via Swagger UI

1. Open http://localhost:8000/docs
2. Click "Authorize" button (top right), enter `Bearer <token>`
3. Test `GET /projects/` and `POST /projects/`
4. Test existing endpoints (e.g., `GET /users/`) — verify filtered results
5. Remove token, test endpoints — should return 401

---

## Performance Validation (SC-002, SC-005)

**Objective**: Verify projects table has project_ubv and migration is idempotent.

**Test Command**:
```bash
# Measure migration time (single run)
time docker-compose exec app alembic upgrade head
# Expected: < 30 seconds
```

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
| Migration fails on project_id column | Ensure migration uses nullable → populate → alter to non-nullable pattern |
| New user has null project_id | UserService.create() must default project_id to project_ubv id |
| Filter returns all records | Service methods must apply project_id filter when provided |
| project_ubv missing after migration | Migration script bug; check that insert uses correct project name |

---

**Validation Complete**: When all scenarios pass, the feature meets the measurable success criteria:
- SC-001: No endpoint has db_session in handler signature ✅
- SC-002: Projects table with project_ubv default ✅
- SC-003: 100% of records have non-null project_id ✅
- SC-004: Queries filtered by project_id ✅
- SC-005: Migration idempotent ✅

---

**Related Artifacts**:
- Data Model: `data-model.md` — entity definitions and relationships
- Contracts: `contracts/projects-api.md` — project CRUD and filtered endpoint contracts
- Research: `research.md` — design decisions and rationale
- Plan: `plan.md` — implementation plan, technical context, constitution check
- Tasks: `tasks.md` — phase-by-phase task breakdown with file paths