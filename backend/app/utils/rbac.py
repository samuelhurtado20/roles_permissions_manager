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


def _user_permissions(user: User) -> set:
    """Return the set of permission names the user holds.

    Prefers the `permissions` attribute populated from the JWT token payload
    (set by ``get_current_user``), falling back to the ``role.permissions``
    relationship when the user was fetched from the database.
    """
    token_permissions = getattr(user, "permissions", None)
    if token_permissions:
        return set(token_permissions)

    role_permissions = getattr(user.role, "permissions", None) if user.role else None
    if role_permissions:
        return {p.name for p in role_permissions}

    return set()


def require_permission(permission_name: str):
    """FastAPI dependency factory: require the authenticated user to have the given permission.

    Checks if the user's role has the required permission. Admin role bypasses all permission checks.
    """

    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role is None:
            raise _forbidden("User has no role assigned")

        # Admin has all permissions
        if user.role.name == "admin":
            return user

        user_permissions = _user_permissions(user)
        if permission_name not in user_permissions:
            raise _forbidden(f"Requires permission: {permission_name}")

        return user

    return dependency


def require_permissions(*permission_names: str):
    """FastAPI dependency factory: require the authenticated user to have ALL given permissions.

    Admin role bypasses all permission checks.
    """

    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role is None:
            raise _forbidden("User has no role assigned")

        # Admin has all permissions
        if user.role.name == "admin":
            return user

        user_permissions = _user_permissions(user)
        missing = [p for p in permission_names if p not in user_permissions]
        if missing:
            raise _forbidden(f"Requires permissions: {', '.join(missing)}")

        return user

    return dependency


def require_any_permission(*permission_names: str):
    """FastAPI dependency factory: require the authenticated user to have AT LEAST ONE of the given permissions.

    Admin role bypasses all permission checks.
    """

    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role is None:
            raise _forbidden("User has no role assigned")

        # Admin has all permissions
        if user.role.name == "admin":
            return user

        user_permissions = _user_permissions(user)
        if not any(p in user_permissions for p in permission_names):
            raise _forbidden(f"Requires at least one of permissions: {', '.join(permission_names)}")

        return user

    return dependency
