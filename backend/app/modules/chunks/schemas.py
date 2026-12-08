from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ChunkBase(BaseModel):
    chunk_index: int = Field(..., ge=0, description="Zero-based sequential chunk index")
    content: str = Field(..., min_length=1, description="Text content of the chunk")
    character_count: int = Field(..., ge=1, description="Total characters in content")
    page_number: int | None = Field(default=None, ge=1, description="Source 1-based page number")
    chunk_metadata: dict[str, Any] | None = Field(
        default=None,
        alias="metadata",
        description="Positional offsets or document metadata",
    )


class ChunkCreate(ChunkBase):
    document_id: int = Field(..., description="ID of the parent document")


class ChunkResponse(ChunkBase):
    id: int
    document_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

