# Research: Login Token Functionality Design Decisions

**Feature**: Login Token Functionality (spec 006)  
**Related Spec**: specs/006-login-token-roles/spec.md  
**Generated**: 2026-12-16  
**Purpose**: Resolve all NEEDS CLARIFICATION items from the Technical Context in plan.md

---

## 1. JWT Token Payload Structure

**Decision**: The JWT access token will include the following claims:
- `sub`: user ID (integer, normalized to string per python-jose convention)
- `role`: user's role name string (e.g., "ADMIN", "student", "READER")
- `project_id`: assigned project identifier (integer, nullable)
- `permissions`: comma-separated string of permission names associated with the user's role (e.g., "read:documents,write:metadata")
- `email`: user's email address
- `exp`: expiration timestamp (per `ACCESS_TOKEN_EXPIRE_MINUTES` from `.env`, default 30 minutes)
- `iat`: issued-at timestamp
- `jti`: JWT ID for token revocation tracking

**Rationale**:
- Matches the feature requirements FR-003..FR-006 (token must include role, project id, permissions, email)
- Consistent with existing `auth.py` `create_access_token` pattern which stores arbitrary data in the JWT payload
- Aligns with the `get_current_user` dependency in `auth.py` which reads `payload.role`, `payload.project_id`, `payload.email`
- Token format is technology-agnostic (standard JWT claims) and measurable per SC-002 ("100% of tokens include role, project_id, permissions, and email")
- Permissions as comma-separated string is consistent with the existing `check_roles` utility in `app/utils/auth.py` which already handles comma-separated role names (`user.role.name.split(",")`)

**Alternatives considered**:
- **Option A (chosen)**: Include `permissions` as comma-separated string in token; check via `check_roles` utility. ✅ Selected for consistency with existing codebase.
- **Option B**: Omit `permissions` from token and always query the database for user permissions. Rejected: violates FR-005 (token MUST include permissions), adds database roundtrip, contradicts constitution Principle II (prefer single source of truth) and Principle IV (self-contained authorization).
- **Option C**: Include `permissions` as JSON array in token. Rejected: adds encoding complexity; existing `check_roles` utility expects comma-separated string; no functional benefit over string format.

---

## 2. Login Endpoint Design

**Decision**: Login will be implemented as `POST /api/auth/login` endpoint that:
- Accepts JSON body: `{ "email": "user@example.com", "password": "password123" }`
- Validates credentials against the database using `auth.py` `decode_access_token` flow adapted for credential verification (compare hashed password via `passlib CryptContext`)
- On success: calls `create_access_token` with claims `{sub: user.id, role: user.role.name, project_id: user.project_id, permissions: <comma-separated>, email: user.email}`; returns `200 { "access_token": "...", "token_type": "bearer" }`
- On failure: returns `401 { "detail": "Invalid authentication credentials" }` with `WWW-Authenticate: Bearer` header

**Rationale**:
- Follows the existing FastAPI route pattern (`app/api/routes/` with resource prefixes)
- Consistent with the feature's User Story 1: "User can authenticate and receive a token"
- Uses existing authentication primitives: `auth.py` has `create_access_token` and password verification via `passlib` (already used in `user_service.py`); `main.py` includes routers from `app/api/routes/`
- Returns standard `token_type: bearer` per RFC 6750, making the token usable against other endpoints per User Story 3
- Error handling follows FastAPI conventions and constitution Principle III (Pydantic validation for request/response)

**Alternatives considered**:
- **Option A (chosen)**: `POST /api/auth/login` returning JWT token. ✅ Selected for clarity and standard API pattern.
- **Option B**: `POST /token` OAuth2 token endpoint. Rejected: adds OAuth2 complexity (client credentials, authorization grant) not needed for simple email/password authentication; over-engineering for this feature.
- **Option C**: Embed login within existing `POST /users/` route. Rejected: violates single responsibility principle; login is a distinct auth operation separate from user creation; would conflate authentication with user onboarding.

---

## 3. Permissions Format and Representation

**Decision**: Permissions in the JWT token will be represented as a comma-separated string of permission name patterns (e.g., `"read:documents,write:metadata"`). Downstream authorization will use the existing `check_roles` and `check_roles` utilities from `app/utils/auth.py`, which already support comma-separated role/permission names.

Authorization in protected endpoints will use the `get_current_user` dependency (which decodes the JWT and constructs a `User` object with the `role` attribute), then call `check_roles(user, required_roles)` or `check_permissions(user, required_permissions)` (to be defined) to authorize the request.

**Rationale**:
- Consistent with the feature requirement FR-005 (token MUST include permissions) and FR-007 (endpoints MUST apply the user's role, project id, and permissions)
- Leverages existing `app/utils/auth.py` `check_roles` utility which handles comma-separated names
- Measurable per SC-002: "100% of tokens include the user's role, project id, permissions, and email"
- The permissions string in the token maps to the user's role-to-permissions mapping defined in the database (via `role_permissions` association table or similar), ensuring the token reflects the user's actual authorization scope

**Alternatives considered**:
- **Option A (chosen)**: Permissions as comma-separated string in token; authorize via `check_roles`/`check_permissions` utilities. ✅ Selected for codebase consistency and measurability.
- **Option B**: Permissions as JSON array in token. Rejected: existing `check_roles` expects comma-separated; no functional advantage; adds parsing complexity.
- **Option C**: Omit permissions from token; always query database. Rejected: violates FR-005; contradicts constitution Principle IV (authorization should be self-contained via token); adds latency per authorization check.

---

## 4. Role Mapping: UserService role_id to JWT Token Role Claim

**Decision**: The JWT token's `role` claim will be populated from the user's `Role` model `name` field (e.g., "ADMIN", "student", "READER"). The `role_id` from the User model (foreign key to roles table) maps to the `Role.name` value through the existing `Role` relationship. The `get_current_user` dependency in `app/utils/auth.py` already demonstrates this pattern: it reads `payload.get("role", "STANDARD")` and creates a `Role(id=1, name=role_name, ...)` object.

When a user is created via `UserService.create()`, the `role_id` is set on the User model, and the `Role` relationship is established. The JWT token will include `role: user.role.name` (the human-readable role name).

**Rationale**:
- Consistent with the feature requirement FR-003 (token MUST include the authenticated user's role)
- Leverages the existing `Role` model and `User.role` relationship already defined in `app/models/user.py` and `app/models/role.py`
- Aligns with the `get_current_user` dependency pattern in `app/utils/auth.py` line 87: `role_name = payload.get("role", "STANDARD")`
- The default admin user seeded by `app/services/default_seed.py` has `role_id=1` with name "admin", which will appear as `role: "admin"` in the token
- Measurable per SC-002: tokens consistently include the role field

**Alternatives considered**:
- **Option A (chosen)**: Role name from `Role.name` in token `role` claim. ✅ Selected for consistency with existing `get_current_user` and `check_roles` patterns.
- **Option B**: Role ID (integer) in token `role` claim. Rejected: less readable; `check_roles` expects role names; adds mapping layer at each authorization check.
- **Option C**: Role name from `User.role` relationship. ✅ This is Option A — the relationship is how the name is accessed.

---

## Summary of Research Decisions

| Design Decision | Chosen Option | Key Rationale |
|----------------|---------------|---------------|
| JWT token claims | `sub`, `role`, `project_id`, `permissions` (comma-separated), `email`, `exp`, `iat`, `jti` | Matches FR-003..FR-006; consistent with `auth.py`; measurable per SC-002 |
| Login endpoint | `POST /api/auth/login` | Standard API pattern; follows User Story 1; uses existing auth primitives |
| Permissions format | Comma-separated string | Consistent with `check_roles` utility; measurable; avoids JSON complexity |
| Role mapping | `Role.name` in token | Consistent with `get_current_user`; leverages existing `Role` relationship |

**All NEEDS CLARIFICATION items from Technical Context resolved.** No further research required for Phase 0.

---

**Phase 0 Complete**: research.md generated with all design decisions documented and justified. 

**Proceed to Phase 1**: Generate data-model.md, contracts/, quickstart.md.