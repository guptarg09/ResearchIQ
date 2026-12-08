from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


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


class RagQueryRequest(BaseModel):
    """Request payload for a project-scoped citation-grounded RAG query."""
    query: str = Field(..., min_length=1, max_length=10000)
    conversation_id: int | None = Field(default=None, gt=0)
    top_k: int = Field(default=6, ge=1, le=20)

    @field_validator("query")
    @classmethod
    def validate_query_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Query must not be empty or whitespace only.")
        return cleaned


class ConversationCreateRequest(BaseModel):
    """Request payload to explicitly initialize an empty project conversation thread."""
    title: str = Field(..., min_length=1, max_length=255)

    @field_validator("title")
    @classmethod
    def validate_title_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Conversation title must not be empty or whitespace only.")
        return cleaned


class ConversationMessageResponse(BaseModel):
    """Serialized conversation turn with verified citations."""
    id: int
    conversation_id: int
    role: Literal["user", "assistant"]
    content: str
    citations: list[RagCitation] = Field(default_factory=list)
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationSummaryResponse(BaseModel):
    """Lightweight conversation metadata entry for sidebar/thread lists."""
    id: int
    project_id: int
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class ConversationDetailResponse(BaseModel):
    """Full conversation thread including ordered message history."""
    id: int
    project_id: int
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[ConversationMessageResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class RagQueryResponse(BaseModel):
    """Complete response payload for a grounded RAG research query."""
    conversation_id: int
    project_id: int
    query: str
    answer: str
    grounded: bool
    citations: list[RagCitation] = Field(default_factory=list)
    retrieved_chunks_count: int = Field(ge=0)
    user_message: ConversationMessageResponse
    assistant_message: ConversationMessageResponse

    model_config = ConfigDict(from_attributes=True)
