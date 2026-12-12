import logging

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.ai.embeddings import EmbeddingService
from app.ai.exceptions import AIProviderError
from app.ai.llm import LLMClient, get_llm_client
from app.modules.citations.service import verify_citations
from app.modules.conversations.repository import ConversationRepository
from app.modules.conversations.service import ConversationService
from app.modules.rag.context_builder import extract_history_turns
from app.modules.rag.retriever import retrieve_project_sources
from app.modules.rag.schemas import RagQueryRequest, RagQueryResponse

logger = logging.getLogger(__name__)


def _derive_conversation_title(query: str) -> str:
    """Derives a clean sidebar thread title from the opening user question."""
    compact = " ".join(query.strip().split())
    if len(compact) <= 72:
        return compact
    return compact[:69].rstrip() + "..."


class RagService:
    """
    Orchestrates project-scoped retrieval, XML context assembly, grounded synthesis,
    citation verification, and atomic persistence of conversation turns.
    """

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
        ConversationService.require_project(db, project_id=project_id, user_id=user_id)

        if request.conversation_id is not None:
            conversation = ConversationService.require_conversation(
                db,
                conversation_id=request.conversation_id,
                user_id=user_id,
                project_id=project_id,
            )
            prior_messages = ConversationRepository.list_messages(db, conversation_id=conversation.id)
            history = extract_history_turns(prior_messages)
            created_conversation = False
        else:
            conversation = ConversationRepository.create_conversation(
                db,
                project_id=project_id,
                owner_id=user_id,
                title=_derive_conversation_title(request.query),
                commit=False,
            )
            history = []
            created_conversation = True

        sources = retrieve_project_sources(
            db,
            project_id=project_id,
            user_id=user_id,
            query=request.query,
            top_k=request.top_k,
            embedding_service=embedding_service,
        )
        source_map = {src.chunk_id: src for src in sources}

        active_llm = llm_client or get_llm_client()
        try:
            draft = active_llm.generate_rag_answer(
                query=request.query,
                sources=sources,
                history=history,
            )
        except AIProviderError as exc:
            if created_conversation:
                db.rollback()
            logger.warning(
                "RAG LLM provider error for project %d conversation %s (%s): %s",
                project_id,
                conversation.id,
                type(exc).__name__,
                exc.safe_message,
            )
            raise HTTPException(
                status_code=exc.http_status,
                detail=exc.safe_message,
            ) from exc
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

        verified_citations = verify_citations(draft.cited_chunk_ids, source_map) if draft.grounded else []
        is_grounded = bool(draft.grounded and verified_citations)

        if not sources or not draft.grounded:
            verified_citations = []
            is_grounded = False
        elif not verified_citations and draft.cited_chunk_ids:
            is_grounded = False

        answer_text = draft.answer.strip()
        if not answer_text:
            answer_text = (
                "I could not find sufficient evidence in this project's processed documents to answer your question."
            )
            verified_citations = []
            is_grounded = False

        try:
            user_msg = ConversationRepository.add_message(
                db,
                conversation=conversation,
                role="user",
                content=request.query,
                citations=[],
                commit=False,
            )
            assistant_msg = ConversationRepository.add_message(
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
            user_message=ConversationService.serialize_message(user_msg),
            assistant_message=ConversationService.serialize_message(assistant_msg),
        )
