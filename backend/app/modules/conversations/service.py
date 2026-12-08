from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.citations.schemas import RagCitation
from app.modules.conversations.models import Conversation, ConversationMessage
from app.modules.conversations.repository import ConversationRepository
from app.modules.conversations.schemas import (
    ConversationDetailResponse,
    ConversationMessageResponse,
    ConversationSummaryResponse,
)
from app.modules.projects.repository import ProjectRepository


class ConversationService:
    """Domain business logic for project-scoped persistent research conversations."""

    @staticmethod
    def serialize_message(message: ConversationMessage) -> ConversationMessageResponse:
        """Maps a ConversationMessage ORM entity to ConversationMessageResponse."""
        citations = [RagCitation.model_validate(item) for item in (message.citations or [])]
        return ConversationMessageResponse(
            id=message.id,
            conversation_id=message.conversation_id,
            role="assistant" if message.role == "assistant" else "user",
            content=message.content,
            citations=citations,
            created_at=message.created_at,
        )

    @staticmethod
    def require_project(db: Session, *, project_id: int, user_id: int) -> None:
        project = ProjectRepository.get_by_id(db, project_id=project_id, owner_id=user_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found",
            )

    @staticmethod
    def require_conversation(
        db: Session,
        *,
        conversation_id: int,
        user_id: int,
        project_id: int | None = None,
    ) -> Conversation:
        conversation = ConversationRepository.get_conversation_by_id(
            db,
            conversation_id=conversation_id,
            owner_id=user_id,
        )
        if not conversation or (project_id is not None and conversation.project_id != project_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )
        return conversation

    @classmethod
    def create_conversation(
        cls,
        db: Session,
        *,
        project_id: int,
        user_id: int,
        title: str,
    ) -> ConversationSummaryResponse:
        cls.require_project(db, project_id=project_id, user_id=user_id)
        conversation = ConversationRepository.create_conversation(
            db,
            project_id=project_id,
            owner_id=user_id,
            title=title,
            commit=True,
        )
        return ConversationSummaryResponse(
            id=conversation.id,
            project_id=conversation.project_id,
            title=conversation.title,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
            message_count=0,
        )

    @classmethod
    def list_conversations(
        cls,
        db: Session,
        *,
        project_id: int,
        user_id: int,
    ) -> list[ConversationSummaryResponse]:
        cls.require_project(db, project_id=project_id, user_id=user_id)
        rows = ConversationRepository.list_conversations_by_project(
            db,
            project_id=project_id,
            owner_id=user_id,
        )
        return [
            ConversationSummaryResponse(
                id=conv.id,
                project_id=conv.project_id,
                title=conv.title,
                created_at=conv.created_at,
                updated_at=conv.updated_at,
                message_count=msg_count,
            )
            for conv, msg_count in rows
        ]

    @classmethod
    def get_conversation_detail(
        cls,
        db: Session,
        *,
        conversation_id: int,
        user_id: int,
    ) -> ConversationDetailResponse:
        conversation = cls.require_conversation(
            db,
            conversation_id=conversation_id,
            user_id=user_id,
        )
        messages = ConversationRepository.list_messages(db, conversation_id=conversation.id)
        return ConversationDetailResponse(
            id=conversation.id,
            project_id=conversation.project_id,
            title=conversation.title,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
            messages=[cls.serialize_message(msg) for msg in messages],
        )

    @classmethod
    def delete_conversation(
        cls,
        db: Session,
        *,
        conversation_id: int,
        user_id: int,
    ) -> None:
        conversation = cls.require_conversation(
            db,
            conversation_id=conversation_id,
            user_id=user_id,
        )
        ConversationRepository.delete_conversation(db, conversation=conversation, commit=True)
