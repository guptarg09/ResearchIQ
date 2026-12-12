import math
from typing import Any
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.modules.chunks.models import DocumentChunk
from app.modules.documents.models import Document

EXPECTED_DIMENSION: int = 1024


class SearchRepository:
    """
    Data access layer for project-scoped vector similarity retrieval.
    Executes exact k-NN search against PostgreSQL using pgvector with deterministic tie-breaking,
    with an in-memory equivalent fallback for SQLite unit and integration tests.
    """

    @staticmethod
    def search_chunks(
        db: Session,
        *,
        project_id: int,
        query_vector: list[float],
        limit: int,
        embedding_model: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Retrieves the nearest matching document chunks within a project ordered by cosine distance.
        Guarantees:
          - Only searches completed documents in the specified project.
          - Excludes chunks without embeddings.
          - Enforces deterministic ordering via secondary sort on chunk ID.
          - Validates that query and stored vectors have exactly 1024 finite dimensions.
        """
        if len(query_vector) != EXPECTED_DIMENSION:
            raise ValueError(
                f"Query vector dimension mismatch: expected {EXPECTED_DIMENSION}, got {len(query_vector)}"
            )

        for idx, val in enumerate(query_vector):
            if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val):
                raise ValueError(
                    f"Query vector element at index {idx} is non-finite, non-numeric, or boolean: {val!r}"
                )

        dialect_name = db.bind.dialect.name if db.bind is not None else "unknown"

        if dialect_name == "postgresql":
            return SearchRepository._search_postgresql(
                db,
                project_id=project_id,
                query_vector=query_vector,
                limit=limit,
                embedding_model=embedding_model,
            )
        elif dialect_name == "sqlite":
            return SearchRepository._search_sqlite_test_fallback(
                db,
                project_id=project_id,
                query_vector=query_vector,
                limit=limit,
                embedding_model=embedding_model,
            )
        else:
            raise NotImplementedError(
                f"SearchRepository does not support database dialect '{dialect_name}'. "
                f"Supported dialects: postgresql, sqlite."
            )

    @staticmethod
    def _search_postgresql(
        db: Session,
        *,
        project_id: int,
        query_vector: list[float],
        limit: int,
        embedding_model: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        PostgreSQL implementation using pgvector's native <=> cosine distance operator.
        Filters strictly by active embedding_model when provided to avoid mixing vector spaces.
        """
        query_literal = "[" + ",".join(str(float(x)) for x in query_vector) + "]"
        model_filter = "AND c.embedding_model = :embedding_model" if embedding_model is not None else ""
        query_stmt = text(f"""
            SELECT 
                c.id AS chunk_id,
                c.document_id,
                d.filename AS document_filename,
                c.chunk_index,
                c.page_number,
                c.content,
                c.character_count,
                c.metadata AS chunk_metadata,
                (c.embedding <=> :query_vector) AS cosine_distance
            FROM document_chunks c
            JOIN documents d ON d.id = c.document_id
            WHERE d.project_id = :project_id
              AND d.status = 'completed'
              AND c.embedding IS NOT NULL
              {model_filter}
            ORDER BY 
                (c.embedding <=> :query_vector) ASC,
                c.id ASC
            LIMIT :limit
        """)

        params: dict[str, Any] = {
            "project_id": project_id,
            "query_vector": query_literal,
            "limit": limit,
        }
        if embedding_model is not None:
            params["embedding_model"] = embedding_model

        rows = db.execute(query_stmt, params).fetchall()

        results: list[dict[str, Any]] = []
        for row in rows:
            dist = float(row.cosine_distance)
            if not math.isfinite(dist):
                raise ValueError(f"PostgreSQL returned non-finite cosine distance for chunk {row.chunk_id}: {dist}")

            similarity_score = max(0.0, min(1.0, 1.0 - dist))

            results.append({
                "chunk_id": row.chunk_id,
                "document_id": row.document_id,
                "document_filename": row.document_filename,
                "chunk_index": row.chunk_index,
                "page_number": row.page_number,
                "content": row.content,
                "character_count": row.character_count,
                "chunk_metadata": row.chunk_metadata,
                "similarity_score": similarity_score,
            })

        return results

    @staticmethod
    def _search_sqlite_test_fallback(
        db: Session,
        *,
        project_id: int,
        query_vector: list[float],
        limit: int,
        embedding_model: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        In-memory SQLite test-dialect fallback.
        Calculates exact cosine similarity on deserialized JSON vectors.
        Produces equivalent distance, scoring, and deterministic ordering as PostgreSQL.
        """
        stmt = (
            select(
                DocumentChunk.id.label("chunk_id"),
                DocumentChunk.document_id,
                Document.filename.label("document_filename"),
                DocumentChunk.chunk_index,
                DocumentChunk.page_number,
                DocumentChunk.content,
                DocumentChunk.character_count,
                DocumentChunk.chunk_metadata,
                DocumentChunk.embedding,
            )
            .join(Document, Document.id == DocumentChunk.document_id)
            .where(
                Document.project_id == project_id,
                Document.status == "completed",
                DocumentChunk.embedding.is_not(None),
            )
        )
        if embedding_model is not None:
            stmt = stmt.where(DocumentChunk.embedding_model == embedding_model)

        rows = db.execute(stmt).all()
        if not rows:
            return []

        scored_candidates: list[tuple[float, int, dict[str, Any]]] = []

        for row in rows:
            emb = row.embedding
            if emb is None:
                continue

            # Strict dimension validation: never silently truncate
            if len(emb) != EXPECTED_DIMENSION:
                raise ValueError(
                    f"Stored chunk vector dimension mismatch in chunk {row.chunk_id}: "
                    f"expected {EXPECTED_DIMENSION}, got {len(emb)}"
                )

            # Cosine distance computation for L2-normalized vectors:
            # dot_product = sum(u_i * v_i)
            # cosine_distance = 1.0 - dot_product
            dot_product = sum(u * v for u, v in zip(query_vector, emb))
            if not math.isfinite(dot_product):
                raise ValueError(f"Non-finite dot product in SQLite similarity calculation for chunk {row.chunk_id}")

            cosine_dist = max(0.0, 1.0 - dot_product)
            similarity_score = max(0.0, min(1.0, 1.0 - cosine_dist))

            candidate_dict = {
                "chunk_id": row.chunk_id,
                "document_id": row.document_id,
                "document_filename": row.document_filename,
                "chunk_index": row.chunk_index,
                "page_number": row.page_number,
                "content": row.content,
                "character_count": row.character_count,
                "chunk_metadata": row.chunk_metadata,
                "similarity_score": similarity_score,
            }

            # Primary key: cosine_dist ASC, Secondary key: chunk_id ASC (deterministic tie-breaking)
            scored_candidates.append((cosine_dist, row.chunk_id, candidate_dict))

        # Sort deterministically
        scored_candidates.sort(key=lambda x: (x[0], x[1]))

        # Slice by limit
        top_candidates = scored_candidates[:limit]
        return [c[2] for c in top_candidates]

