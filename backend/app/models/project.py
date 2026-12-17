"""Project model stored in PostgreSQL."""

from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.session import Base


class Project(Base):
    """Project model stored in PostgreSQL."""

    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    users = relationship("User", back_populates="project")
    roles = relationship("Role", back_populates="project")
    permissions = relationship("Permission", back_populates="project")
    documents = relationship("UbvDocument", back_populates="project")
    chat_records = relationship("ChatRecord", back_populates="project")