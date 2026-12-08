from typing import Any
from pydantic import BaseModel, ConfigDict, Field, field_validator


class SearchRequest(BaseModel):
    """Payload for natural-language semantic literature search within a project."""

    query: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Natural-language search query string",
    )
    limit: int = Field(
        default=10,
        ge=1,
        le=50,
        description="Maximum number of relevant chunks to return (1 to 50)",
    )

    @field_validator("query")
    @classmethod
    def validate_non_whitespace_query(cls, v: str) -> str:
        trimmed = v.strip()
        if not trimmed:
            raise ValueError("Search query cannot be empty or whitespace-only")
        return trimmed


class SearchResultItem(BaseModel):
    """Citation-ready search result item representing a matching document chunk."""

    chunk_id: int = Field(..., description="Unique chunk primary key ID")
    document_id: int = Field(..., description="Parent document primary key ID")
    document_filename: str = Field(..., description="Original filename of the source document")
    chunk_index: int = Field(..., ge=0, description="Sequential index of the chunk within the document")
    page_number: int | None = Field(default=None, ge=1, description="Source 1-based page number if available")
    content: str = Field(..., description="Text content of the chunk")
    character_count: int = Field(..., ge=1, description="Total characters in content")
    chunk_metadata: dict[str, Any] | None = Field(
        default=None,
        description="Positional character offsets or document metadata for citation grounding",
    )
    similarity_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Normalized cosine similarity score where 1.0 indicates exact semantic alignment",
    )

    model_config = ConfigDict(from_attributes=True)


class SearchResponse(BaseModel):
    """Response payload for project-scoped semantic search."""

    query: str = Field(..., description="Original validated search query")
    project_id: int = Field(..., description="ID of the research project searched")
    total_results: int = Field(..., ge=0, description="Total number of results returned within the requested limit")
    results: list[SearchResultItem] = Field(..., description="Ranked list of relevant chunks ordered by similarity")

