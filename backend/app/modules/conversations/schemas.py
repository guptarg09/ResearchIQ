from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.citations.schemas import RagCitation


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
