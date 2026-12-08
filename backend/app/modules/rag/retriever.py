from sqlalchemy.orm import Session

from app.ai.embeddings import EmbeddingService
from app.ai.llm.base import RagSourceChunk
from app.modules.search.service import SearchService


def retrieve_project_sources(
    db: Session,
    *,
    project_id: int,
    user_id: int,
    query: str,
    top_k: int,
    embedding_service: EmbeddingService | None = None,
) -> list[RagSourceChunk]:
    """Retrieves top-k semantically matching document chunks for grounded synthesis."""
    search_response = SearchService.search_project_literature(
        db,
        project_id=project_id,
        user_id=user_id,
        query=query,
        limit=top_k,
        embedding_service=embedding_service,
    )
    return [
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
