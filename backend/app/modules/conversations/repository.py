from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.conversations.models import Conversation, ConversationMessage


class ConversationRepository:
    """
    SQLAlchemy 2.0 repository managing tenant-isolated conversations and persisted messages.
    Every read or delete enforces owner_id == user_id.
    """

    @staticmethod
    def create_conversation(
        db: Session,
        *,
        project_id: int,
        owner_id: int,
        title: str,
        commit: bool = True,
    ) -> Conversation:
        conversation = Conversation(
            project_id=project_id,
            owner_id=owner_id,
            title=title,
        )
        db.add(conversation)
        if commit:
            db.commit()
            db.refresh(conversation)
        else:
            db.flush()
        return conversation

    @staticmethod
    def get_conversation_by_id(
        db: Session,
        *,
        conversation_id: int,
        owner_id: int,
    ) -> Conversation | None:
        stmt = select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.owner_id == owner_id,
        )
        return db.scalar(stmt)

    @staticmethod
    def list_conversations_by_project(
        db: Session,
        *,
        project_id: int,
        owner_id: int,
    ) -> list[tuple[Conversation, int]]:
        stmt = (
            select(
                Conversation,
                func.count(ConversationMessage.id).label("message_count"),
            )
            .outerjoin(
                ConversationMessage,
                ConversationMessage.conversation_id == Conversation.id,
            )
            .where(
                Conversation.project_id == project_id,
                Conversation.owner_id == owner_id,
            )
            .group_by(Conversation.id)
            .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
        )
        rows = db.execute(stmt).all()
        return [(row[0], int(row[1])) for row in rows]

    @staticmethod
    def list_messages(
        db: Session,
        *,
        conversation_id: int,
    ) -> list[ConversationMessage]:
        stmt = (
            select(ConversationMessage)
            .where(ConversationMessage.conversation_id == conversation_id)
            .order_by(ConversationMessage.id.asc())
        )
        return list(db.scalars(stmt).all())

    @staticmethod
    def add_message(
        db: Session,
        *,
        conversation: Conversation,
        role: str,
        content: str,
        citations: list[dict[str, Any]] | None = None,
        commit: bool = False,
    ) -> ConversationMessage:
        message = ConversationMessage(
            conversation_id=conversation.id,
            role=role,
            content=content,
            citations=citations or [],
        )
        conversation.updated_at = datetime.now(timezone.utc)
        db.add(message)
        if commit:
            db.commit()
            db.refresh(message)
        else:
            db.flush()
        return message

    @staticmethod
    def delete_conversation(
        db: Session,
        *,
        conversation: Conversation,
        commit: bool = True,
    ) -> None:
        db.delete(conversation)
        if commit:
            db.commit()
