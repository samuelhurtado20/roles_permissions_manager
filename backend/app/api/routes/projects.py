from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.project import ProjectCreate, ProjectOut
from app.services.project_service import ProjectService
from app.utils.rbac import require_admin

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("/", response_model=List[ProjectOut])
def list_projects():
    """List all projects."""
    service = ProjectService()
    return service.list()


@router.post("/", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(project: ProjectCreate, current_user=Depends(require_admin)):
    """Create a new project. Admin only."""
    service = ProjectService()
    return service.create(project)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int):
    """Get a project by ID."""
    service = ProjectService()
    project = service.get(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    return project


@router.put("/{project_id}", response_model=ProjectOut)
def update_project(project_id: int, project: ProjectCreate, current_user=Depends(require_admin)):
    """Update a project. Admin only."""
    service = ProjectService()
    db_project = service.get(project_id)
    if not db_project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    db_project.name = project.name
    db_project.description = project.description
    service.db.commit()
    service.db.refresh(db_project)
    return ProjectOut(
        id=db_project.id,
        name=db_project.name,
        description=db_project.description,
        created_at=db_project.created_at,
    )


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, current_user=Depends(require_admin)):
    """Delete a project. Admin only. Cannot delete project_ubv."""
    service = ProjectService()
    db_project = service.get(project_id)
    if not db_project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    if db_project.name == "project_ubv":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete the default project 'project_ubv'",
        )
    service.db.delete(db_project)
    service.db.commit()
    return None