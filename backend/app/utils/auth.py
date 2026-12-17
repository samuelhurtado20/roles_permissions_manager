"""Authentication and authorization utilities."""

import logging
import time
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError

from app.core.config import settings
from app.models.user import User
from app.models.role import Role

logger = logging.getLogger("auth")


def create_access_token(
    data: dict,
    expires_delta: Optional[int] = None,
) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    # python-jose rejects non-string `sub` claims on decode; normalize
    # integer subjects (used throughout this project's docs/helpers).
    if to_encode.get("sub") is not None:
        to_encode["sub"] = str(to_encode["sub"])
    if expires_delta:
        expire = time.time() + expires_delta
    else:
        expire = time.time() + settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    return encoded_jwt


def decode_access_token(token: str) -> Optional[dict]:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        return payload
    except JWTError as exc:
        logger.warning("JWT decode error: %s", exc)
        return None


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(HTTPBearer()),
) -> User:
    """Extract and validate the current user from JWT token.

    This dependency extracts the JWT token from the Authorization header,
    decodes it, and retrieves the corresponding user from the database.
    For initial development, a test user is returned when no real auth is configured.
    """
    token = credentials.credentials
    payload = decode_access_token(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # python-jose validates that `sub` is a string; accept both the
    # RFC-compliant string form and the integer form used by existing
    # token helpers/docs in this project.
    raw_user_id = payload.get("sub")
    try:
        user_id = int(raw_user_id)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )

    # Extract permissions from token payload (set by AuthService.authenticate)
    # or from role.permissions relationship when fetching from DB
    raw_permissions = payload.get("permissions")
    if raw_permissions is not None:
        if isinstance(raw_permissions, str):
            user_permissions = [p.strip() for p in raw_permissions.split(",") if p.strip()]
        else:
            user_permissions = raw_permissions
    else:
        user_permissions = []

    # In a real app, fetch user from DB with role and permissions
    # For now, create a test user with a role based on the token
    role_name = payload.get("role", "STANDARD")
    role = Role(id=1, name=role_name, description=f"Role: {role_name}")

    user = User(
        id=user_id,
        name=payload.get("name", "Test User"),
        email=payload.get("email", "test@example.com"),
        hashed_password="",  # Not used in auth check
        is_active=True,
        project_id=payload.get("project_id"),
        role=role,
    )
    # Attach permissions from token for permission-based dependency checks
    user.permissions = user_permissions  # type: ignore[attr-defined]

    return user


def check_role(user: User, allowed_roles: list) -> bool:
    """Check if the user has one of the allowed roles.

    Args:
        user: The user to check
        allowed_roles: List of role names that are allowed

    Returns:
        True if user has one of the allowed roles, False otherwise
    """
    if user.role is None:
        return False
    return user.role.name in allowed_roles


def check_roles(
    user: User, required_roles: list[str],
) -> bool:
    """Check if the user has all of the required roles.

    This is useful for AND logic (user must have ALL specified roles).

    Args:
        user: The user to check
        required_roles: List of role names that must all be present

    Returns:
        True if user has all of the required roles, False otherwise
    """
    if user.role is None:
        return False
    # Handle comma-separated role names
    user_roles = user.role.name.split(",")
    return all(r.strip() in user_roles for r in required_roles)


def check_admin(user: User) -> bool:
    """Check if the user has Administrator role."""
    return check_roles(user, ["ADMIN"])