"""Pydantic schemas for the Project feature."""

from datetime import datetime
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    """Schema for creating a new project."""
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = Field(None, max_length=500)


class ProjectOut(BaseModel):
    """Schema for project output."""
    id: int
    name: str
    description: str | None
    created_at: datetime

    class Config:
        from_attributes = True