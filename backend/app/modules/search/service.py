import logging
from typing import Any
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.ai.embeddings import EmbeddingService, get_embedding_service
from app.modules.projects.repository import ProjectRepository
from app.modules.search.repository import SearchRepository
from app.modules.search.schemas import SearchResponse, SearchResultItem

logger = logging.getLogger(__name__)


class SearchService:
    """
    Domain business logic for project-scoped semantic literature search.
    Orchestrates tenant ownership verification, query embedding generation,
    vector distance calculation, and citation-ready response formatting.
    """

    @classmethod
    def search_project_literature(
        cls,
        db: Session,
        *,
        project_id: int,
        user_id: int,
        query: str,
        limit: int = 10,
        embedding_service: EmbeddingService | None = None,
    ) -> SearchResponse:
        """
        Executes semantic search across all completed documents in a project workspace.
        Enforces tenant isolation by returning 404 if the project is nonexistent or unauthorized.
        """
        # 1. Enforce canonical project ownership
        project = ProjectRepository.get_by_id(db, project_id=project_id, owner_id=user_id)
        if not project:
            logger.warning(
                "Search rejected: Project %d not found or not owned by user %d",
                project_id,
                user_id,
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found",
            )

        # 2. Resolve embedding service and embed query string
        if embedding_service is None:
            active_embedding_service = get_embedding_service()
        else:
            active_embedding_service = embedding_service

        try:
            query_vector = active_embedding_service.embed_query(query)
        except Exception as emb_exc:
            logger.exception(
                "Failed to generate embedding for search query in project %d: %s",
                project_id,
                emb_exc,
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Query embedding generation failed",
            ) from emb_exc

        # 3. Retrieve ordered chunks from repository
        raw_items = SearchRepository.search_chunks(
            db,
            project_id=project_id,
            query_vector=query_vector,
            limit=limit,
        )

        results = [SearchResultItem(**item) for item in raw_items]

        logger.info(
            "Semantic search executed for project %d (query length=%d): returned %d chunks",
            project_id,
            len(query),
            len(results),
        )

        return SearchResponse(
            query=query,
            project_id=project_id,
            total_results=len(results),
            results=results,
        )

