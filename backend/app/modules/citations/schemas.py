from pydantic import BaseModel, ConfigDict, Field


class RagCitation(BaseModel):
    """Verified citation referencing a retrieved document chunk and page."""
    document_id: int
    document_filename: str
    chunk_id: int
    chunk_index: int
    page_number: int | None = Field(default=None, ge=1)
    similarity_score: float = Field(ge=0.0, le=1.0)
    excerpt: str | None = None

    model_config = ConfigDict(from_attributes=True)
