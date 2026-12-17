from typing import List
from fastapi import APIRouter, Depends, HTTPException, status

from app.models.user import User
from app.services.role_service import RoleService
from app.schemas.role import RoleCreate, RoleOut
from app.utils.auth import get_current_user
from app.utils.rbac import require_permission

router = APIRouter(prefix="/roles", tags=["roles"])


@router.post("/", response_model=RoleOut, status_code=status.HTTP_201_CREATED)
def create_role(
    role: RoleCreate,
    current_user: User = Depends(require_permission("roles:create")),
):
    """Create a new role. Requires roles:create permission (admin only)."""
    service = RoleService()
    return service.create(role)


@router.get("/", response_model=List[RoleOut])
def list_roles(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(require_permission("roles:read")),
):
    """List roles. Requires roles:read permission (admin, reader)."""
    service = RoleService()
    return service.list(skip=skip, limit=limit)


@router.get("/{role_id}", response_model=RoleOut)
def get_role(
    role_id: int,
    current_user: User = Depends(require_permission("roles:read")),
):
    """Get a role by ID. Requires roles:read permission (admin, reader)."""
    service = RoleService()
    role = service.get(role_id=role_id)
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found",
        )
    return role


@router.get("/name/{role_name}", response_model=RoleOut)
def get_role_by_name(
    role_name: str,
    current_user: User = Depends(require_permission("roles:read")),
):
    """Get a role by name. Requires roles:read permission (admin, reader)."""
    service = RoleService()
    role = service.get_by_name(name=role_name)
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found",
        )
    return role


@router.put("/{role_id}", response_model=RoleOut)
def update_role(
    role_id: int,
    role: RoleCreate,
    current_user: User = Depends(require_permission("roles:update")),
):
    """Update a role. Requires roles:update permission (admin only)."""
    service = RoleService()
    updated = service.update(role_id=role_id, role_data=role)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found",
        )
    return updated


@router.delete("/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_role(
    role_id: int,
    current_user: User = Depends(require_permission("roles:delete")),
):
    """Delete a role. Requires roles:delete permission (admin only)."""
    service = RoleService()
    deleted = service.delete(role_id=role_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found",
        )
    return None
