"""Service layer for project-related database operations."""

from typing import List, Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.project import Project
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectOut
from app.schemas.user import UserOut
from app.services.user_service import UserService


class ProjectService:
    """Service layer for project-related database operations."""

    def __init__(self):
        # Create a new database session when service is instantiated
        self.db: Session = SessionLocal()

    def __del__(self):
        # Ensure the session is closed when service is destroyed
        if hasattr(self, 'db'):
            self.db.close()

    def create(self, project_data: ProjectCreate) -> ProjectOut:
        """Create a new project."""
        db_project = Project(
            name=project_data.name,
            description=project_data.description,
        )
        self.db.add(db_project)
        self.db.commit()
        self.db.refresh(db_project)

        return ProjectOut(
            id=db_project.id,
            name=db_project.name,
            description=db_project.description,
            created_at=db_project.created_at,
        )

    def get(self, project_id: int) -> Optional[ProjectOut]:
        """Get a project by ID."""
        db_project = self.db.query(Project).filter(Project.id == project_id).first()
        if not db_project:
            return None

        return ProjectOut(
            id=db_project.id,
            name=db_project.name,
            description=db_project.description,
            created_at=db_project.created_at,
        )

    def list(self, skip: int = 0, limit: int = 100) -> List[ProjectOut]:
        """List projects with pagination."""
        db_projects = self.db.query(Project).offset(skip).limit(limit).all()

        return [
            ProjectOut(
                id=project.id,
                name=project.name,
                description=project.description,
                created_at=project.created_at,
            )
            for project in db_projects
        ]

    def ensure_default_project(self) -> ProjectOut:
        """Ensure the default project 'project_ubv' exists. Idempotent.

        Returns the project_ubv project, creating it if necessary.
        """
        db_project = self.db.query(Project).filter(Project.name == "project_ubv").first()
        if db_project:
            return ProjectOut(
                id=db_project.id,
                name=db_project.name,
                description=db_project.description,
                created_at=db_project.created_at,
            )

        db_project = Project(
            name="project_ubv",
            description="Default project for UBV system",
        )
        self.db.add(db_project)
        self.db.commit()
        self.db.refresh(db_project)

        return ProjectOut(
            id=db_project.id,
            name=db_project.name,
            description=db_project.description,
            created_at=db_project.created_at,
        )

    def set_user_project(self, user_id: int, project_id: int) -> UserOut:
        """Assign a user to a project and return the updated user."""
        user_service = UserService()
        user = user_service.get(user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")

        user.project_id = project_id
        self.db.commit()
        self.db.refresh(user)

        return user_service.get(user_id)

    def get_user_project(self, user_id: int) -> Optional[ProjectOut]:
        """Get the project assigned to a user."""
        user_service = UserService()
        user = user_service.get(user_id)
        if not user or user.project_id is None:
            return None

        return self.get(user.project_id)