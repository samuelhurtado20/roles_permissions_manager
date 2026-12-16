"""Role-based access control helpers for route handlers.

Provides FastAPI dependencies that enforce the authorization matrix from
`specs/005-default-user-roles-permissions/contracts/auth-rbac.md`.
"""

from typing import List

from fastapi import HTTPException, Depends, status

from app.models.user import User
from app.utils.auth import get_current_user


def _forbidden(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=detail,
    )


def require_admin(user: User = Depends(get_current_user)) -> User:
    """FastAPI dependency: require the authenticated user to have the admin role."""
    if user.role is None or user.role.name != "admin":
        raise _forbidden("Only administrators can perform this operation")
    return user


def require_role(*allowed_roles: str):
    """FastAPI dependency factory: require the authenticated user to have one of the given roles."""

    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role is None or user.role.name not in allowed_roles:
            raise _forbidden(f"Requires role: {', '.join(allowed_roles)}")
        return user

    return dependency
