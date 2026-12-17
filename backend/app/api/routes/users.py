from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserOut
from app.services.user_service import UserService
from app.utils.auth import get_current_user, check_role
from app.utils.rbac import require_permission

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    user: UserCreate,
    current_user: User = Depends(require_permission("users:create")),
):
    """Create a new user. Requires users:create permission (admin only)."""
    service = UserService()
    return service.create(user)


@router.get("/", response_model=List[UserOut])
def list_users(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(require_permission("users:read")),
):
    """List users. Requires users:read permission (all authenticated roles)."""
    service = UserService()
    return service.list(skip=skip, limit=limit)


@router.get("/{user_id}", response_model=UserOut)
def get_user(
    user_id: int,
    current_user: User = Depends(require_permission("users:read")),
):
    """Get a user by ID. Admin can view any user; student/reader can view their own."""
    service = UserService()
    target = service.get(user_id=user_id)
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    # Admin can view any user; others can only view their own
    if current_user.role and current_user.role.name == "admin":
        return target
    if current_user.id == target.id and current_user.role.name in ("student", "reader"):
        return target
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Not authorized to view this user",
    )


@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    user: UserCreate,
    current_user: User = Depends(require_permission("users:update")),
):
    """Update a user. Admin can update any user; student/reader can update their own."""
    service = UserService()
    target = service.get(user_id=user_id)
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    # Admin can update any user; others can only update their own
    if current_user.role and current_user.role.name == "admin":
        updated = service.update(user_id=user_id, user_data=user)
        return updated
    if current_user.id == target.id and current_user.role.name in ("student", "reader"):
        updated = service.update(user_id=user_id, user_data=user)
        return updated
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Not authorized to update this user",
    )


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    current_user: User = Depends(require_permission("users:delete")),
):
    """Delete a user. Requires users:delete permission (admin only)."""
    service = UserService()
    deleted = service.delete(user_id=user_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return None
