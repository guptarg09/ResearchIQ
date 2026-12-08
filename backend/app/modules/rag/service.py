import logging

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.ai.embeddings import EmbeddingService
from app.ai.llm import LLMClient, RagSourceChunk, get_llm_client
from app.modules.projects.repository import ProjectRepository
from app.modules.rag.models import Conversation, ConversationMessage
from app.modules.rag.repository import RagRepository
from app.modules.rag.schemas import (
    ConversationDetailResponse,
    ConversationMessageResponse,
    ConversationSummaryResponse,
    RagCitation,
    RagQueryRequest,
    RagQueryResponse,
)
from app.modules.search.service import SearchService

logger = logging.getLogger(__name__)


def _derive_conversation_title(query: str) -> str:
    """Derives a clean sidebar thread title from the opening user question."""
    compact = " ".join(query.strip().split())
    if len(compact) <= 72:
        return compact
    return compact[:69].rstrip() + "..."


def _serialize_message(message: ConversationMessage) -> ConversationMessageResponse:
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


def _verify_citations(
    cited_chunk_ids: list[int],
    source_map: dict[int, RagSourceChunk],
) -> list[RagCitation]:
    """
    Deterministic citation guardrail: only permits chunk IDs actually retrieved
    for the current user's project, preserving citation order without duplicates.
    """
    verified: list[RagCitation] = []
    seen: set[int] = set()
    for chunk_id in cited_chunk_ids:
        if chunk_id in seen:
            continue
        source = source_map.get(chunk_id)
        if source is None:
            continue
        seen.add(chunk_id)
        snippet = source.content.strip()
        if len(snippet) > 220:
            snippet = snippet[:217].rstrip() + "..."
        verified.append(
            RagCitation(
                document_id=source.document_id,
                document_filename=source.document_filename,
                chunk_id=source.chunk_id,
                chunk_index=source.chunk_index,
                page_number=source.page_number,
                similarity_score=source.similarity_score,
                excerpt=snippet,
            )
        )
    return verified


class RagService:
    """
    Domain business logic for citation-grounded RAG synthesis and persistent
    project-scoped research conversations.
    """

    @staticmethod
    def _require_project(db: Session, *, project_id: int, user_id: int) -> None:
        project = ProjectRepository.get_by_id(db, project_id=project_id, owner_id=user_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found",
            )

    @staticmethod
    def _require_conversation(
        db: Session,
        *,
        conversation_id: int,
        user_id: int,
        project_id: int | None = None,
    ) -> Conversation:
        conversation = RagRepository.get_conversation_by_id(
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
        cls._require_project(db, project_id=project_id, user_id=user_id)
        conversation = RagRepository.create_conversation(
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
        cls._require_project(db, project_id=project_id, user_id=user_id)
        rows = RagRepository.list_conversations_by_project(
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
        conversation = cls._require_conversation(
            db,
            conversation_id=conversation_id,
            user_id=user_id,
        )
        messages = RagRepository.list_messages(db, conversation_id=conversation.id)
        return ConversationDetailResponse(
            id=conversation.id,
            project_id=conversation.project_id,
            title=conversation.title,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
            messages=[_serialize_message(msg) for msg in messages],
        )

    @classmethod
    def delete_conversation(
        cls,
        db: Session,
        *,
        conversation_id: int,
        user_id: int,
    ) -> None:
        conversation = cls._require_conversation(
            db,
            conversation_id=conversation_id,
            user_id=user_id,
        )
        RagRepository.delete_conversation(db, conversation=conversation, commit=True)

    @classmethod
    def query_project(
        cls,
        db: Session,
        *,
        project_id: int,
        user_id: int,
        request: RagQueryRequest,
        embedding_service: EmbeddingService | None = None,
        llm_client: LLMClient | None = None,
    ) -> RagQueryResponse:
        cls._require_project(db, project_id=project_id, user_id=user_id)

        if request.conversation_id is not None:
            conversation = cls._require_conversation(
                db,
                conversation_id=request.conversation_id,
                user_id=user_id,
                project_id=project_id,
            )
            prior_messages = RagRepository.list_messages(db, conversation_id=conversation.id)
            history = [(msg.role, msg.content) for msg in prior_messages]
            created_conversation = False
        else:
            conversation = RagRepository.create_conversation(
                db,
                project_id=project_id,
                owner_id=user_id,
                title=_derive_conversation_title(request.query),
                commit=False,
            )
            history = []
            created_conversation = True

        # Retrieve semantically relevant chunks scoped strictly to project ownership
        search_response = SearchService.search_project_literature(
            db,
            project_id=project_id,
            user_id=user_id,
            query=request.query,
            limit=request.top_k,
            embedding_service=embedding_service,
        )

        sources = [
            RagSourceChunk(
                chunk_id=item.chunk_id,
                document_id=item.document_id,
                document_filename=item.document_filename,
                chunk_index=item.chunk_index,
                page_number=item.page_number,
                content=item.content,
                similarity_score=item.similarity_score,
            )
            for item in search_response.results
        ]
        source_map = {src.chunk_id: src for src in sources}

        active_llm = llm_client or get_llm_client()
        try:
            draft = active_llm.generate_rag_answer(
                query=request.query,
                sources=sources,
                history=history,
            )
        except Exception as exc:
            if created_conversation:
                db.rollback()
            logger.exception(
                "RAG LLM synthesis failed for project %d conversation %s: %s",
                project_id,
                conversation.id,
                exc,
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="AI synthesis failed",
            ) from exc

        verified_citations = _verify_citations(draft.cited_chunk_ids, source_map) if draft.grounded else []
        is_grounded = bool(draft.grounded and verified_citations)

        if not sources or not draft.grounded:
            verified_citations = []
            is_grounded = False
        elif not verified_citations and draft.cited_chunk_ids:
            # LLM only returned invalid/unretrieved chunk IDs
            is_grounded = False

        answer_text = draft.answer.strip()
        if not answer_text:
            answer_text = (
                "I could not find sufficient evidence in this project's processed documents to answer your question."
            )
            verified_citations = []
            is_grounded = False

        try:
            user_msg = RagRepository.add_message(
                db,
                conversation=conversation,
                role="user",
                content=request.query,
                citations=[],
                commit=False,
            )
            assistant_msg = RagRepository.add_message(
                db,
                conversation=conversation,
                role="assistant",
                content=answer_text,
                citations=[citation.model_dump() for citation in verified_citations],
                commit=False,
            )
            db.commit()
            db.refresh(user_msg)
            db.refresh(assistant_msg)
        except Exception as db_exc:
            db.rollback()
            logger.exception("Failed persisting RAG conversation turn: %s", db_exc)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to save conversation turn",
            ) from db_exc

        return RagQueryResponse(
            conversation_id=conversation.id,
            project_id=project_id,
            query=request.query,
            answer=answer_text,
            grounded=is_grounded,
            citations=verified_citations,
            retrieved_chunks_count=len(sources),
            user_message=_serialize_message(user_msg),
            assistant_message=_serialize_message(assistant_msg),
        )
