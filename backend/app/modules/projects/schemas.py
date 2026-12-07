
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


# Request body for creating a new project
class ProjectCreate(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=255,
    )
    description: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Project name cannot be empty or contain only whitespace")
        return trimmed


# Request body for updating an existing project
class ProjectUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )
    description: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Project name cannot be empty or contain only whitespace")
        return trimmed


# Response body for a project
class ProjectResponse(BaseModel):
    id: int
    owner_id: int 
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
