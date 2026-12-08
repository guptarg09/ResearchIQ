from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.citations.schemas import RagCitation
from app.modules.conversations.schemas import ConversationMessageResponse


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
