#!/usr/bin/env python
"""
ResearchIQ — Live Semantic Retrieval Verification Script (Milestone 6)

Verifies end-to-end semantic search on active PostgreSQL 18.6 with pgvector:
  1. Cloudflare Workers AI (@cf/qwen/qwen3-embedding-0.6b) embedding generation for query and document chunks.
  2. Native pgvector cosine-distance retrieval (<=>) with deterministic secondary sort (chunk.id ASC).
  3. Strict tenant ownership and document status filtering (status == 'completed', embedding IS NOT NULL).
  4. Citation-ready response formatting with similarity score calculation (1 - distance).
  5. Guaranteed transaction rollback leaving zero database mutations.
"""

import math
from pathlib import Path
import sys
import time

# Ensure backend root is on sys.path
_backend_root = Path(__file__).resolve().parents[1]
if str(_backend_root) not in sys.path:
    sys.path.insert(0, str(_backend_root))

from fastapi import HTTPException
from sqlalchemy import func, select
from app.ai.embeddings import get_embedding_service
from app.core.config import settings
from app.db.session import SessionLocal
from app.modules.chunks.models import DocumentChunk
from app.modules.documents.models import Document
from app.modules.projects.models import Project
from app.modules.search.schemas import SearchRequest
from app.modules.search.service import SearchService
from app.modules.users.models import User


def get_table_counts(session):
    return {
        "users": session.scalar(select(func.count(User.id))),
        "projects": session.scalar(select(func.count(Project.id))),
        "documents": session.scalar(select(func.count(Document.id))),
        "chunks": session.scalar(select(func.count(DocumentChunk.id))),
    }


def run_verification():
    print("=" * 75)
    print("ResearchIQ Milestone 6 — Live PostgreSQL Semantic Retrieval Verification")
    print("=" * 75)

    with SessionLocal() as count_session:
        initial_counts = get_table_counts(count_session)
    print(f"\n[Baseline State] DB Row Counts before verification: {initial_counts}")

    print("\n[Step 1/4] Initializing Cloudflare Qwen3-Embedding-0.6B service...")
    t0 = time.perf_counter()
    embedding_service = get_embedding_service()
    active_model_name = getattr(embedding_service, "model_name", None) or settings.EMBEDDING_MODEL

    corpus = [
        "Supervised machine learning algorithms learn patterns from labeled training datasets to predict labels.",
        "Photosynthesis is the biological process used by plants to convert light energy into chemical energy.",
        "PostgreSQL with the pgvector extension enables efficient nearest-neighbor search for high-dimensional vector embeddings.",
    ]
    corpus_embeddings = embedding_service.embed_texts(corpus)
    print(f"  -> Generated {len(corpus_embeddings)} chunk embeddings (1024-dim) in {time.perf_counter() - t0:.2f}s")

    print("\n[Step 2/4] Setting up isolated test hierarchy in PostgreSQL session...")
    with SessionLocal() as session:
        try:
            # 1. Primary test user and project
            user_a = User(
                email="semantic_search_a@example.com",
                supabase_user_id="99999999-0001-4000-8000-000000000001",
            )
            session.add(user_a)
            session.flush()

            proj_a = Project(name="Project Semantic A", owner_id=user_a.id)
            session.add(proj_a)
            session.flush()

            # Completed document in Project A
            doc_completed = Document(
                project_id=proj_a.id,
                owner_id=user_a.id,
                filename="ai_and_biology.pdf",
                file_type="pdf",
                file_size=2048,
                file_path="/storage/documents/ai_and_biology.pdf",
                status="completed",
            )
            session.add(doc_completed)
            session.flush()

            # Add 3 chunks with embeddings to completed document
            for idx, (text_content, emb) in enumerate(zip(corpus, corpus_embeddings)):
                chunk = DocumentChunk(
                    document_id=doc_completed.id,
                    chunk_index=idx,
                    content=text_content,
                    character_count=len(text_content),
                    embedding=emb,
                    embedding_model=active_model_name,
                )
                session.add(chunk)

            # Uncompleted document (status == 'processing') - its chunks should NOT be returned
            doc_processing = Document(
                project_id=proj_a.id,
                owner_id=user_a.id,
                filename="processing_doc.pdf",
                file_type="pdf",
                file_size=1024,
                file_path="/storage/documents/processing.pdf",
                status="processing",
            )
            session.add(doc_processing)
            session.flush()

            chunk_proc = DocumentChunk(
                document_id=doc_processing.id,
                chunk_index=0,
                content="This is processing content that should never appear in search results.",
                character_count=68,
                embedding=corpus_embeddings[0],
                embedding_model=active_model_name,
            )
            session.add(chunk_proc)

            # Chunk with NULL embedding in completed document - should NOT be returned
            chunk_null = DocumentChunk(
                document_id=doc_completed.id,
                chunk_index=99,
                content="Chunk without embedding.",
                character_count=24,
                embedding=None,
            )
            session.add(chunk_null)

            # Another user's project - tenant isolation test
            user_b = User(
                email="semantic_search_b@example.com",
                supabase_user_id="99999999-0002-4000-8000-000000000002",
            )
            session.add(user_b)
            session.flush()

            proj_b = Project(name="Project Semantic B", owner_id=user_b.id)
            session.add(proj_b)
            session.flush()

            session.flush()
            print("  -> Test fixtures staged successfully in PostgreSQL transaction.")

            # -----------------------------------------------------------------
            # Step 3: Run Semantic Searches via SearchService
            # -----------------------------------------------------------------
            print("\n[Step 3/4] Executing live semantic search queries...")

            # Query 1: Database & Vector query
            q1 = "How can relational databases store high dimensional embeddings?"
            limit1 = 10
            res1 = SearchService.search_project_literature(
                db=session,
                project_id=proj_a.id,
                user_id=user_a.id,
                query=q1,
                limit=limit1,
                embedding_service=embedding_service,
            )

            print(f"  -> Query 1: '{q1}'")
            print(f"     total_results returned: {res1.total_results} (requested limit: {limit1})")
            assert res1.total_results == 3, f"Expected 3 results (filtered out uncompleted and null embedding chunks), got {res1.total_results}"
            assert len(res1.results) == 3

            top_result = res1.results[0]
            print(f"     Top Match: doc='{top_result.document_filename}' chunk_idx={top_result.chunk_index} score={top_result.similarity_score:.4f}")
            print(f"     Snippet: {top_result.content[:80]}...")
            assert "pgvector" in top_result.content, f"Expected top match to be PostgreSQL/pgvector chunk, got: {top_result.content}"
            assert 0.0 <= top_result.similarity_score <= 1.0, f"Invalid similarity score: {top_result.similarity_score}"

            # Verify scores are sorted descending
            scores = [r.similarity_score for r in res1.results]
            assert scores == sorted(scores, reverse=True), f"Results not sorted by score descending: {scores}"

            # Query 2: Biology query
            q2 = "How do plants convert sunlight into energy?"
            limit2 = 2
            res2 = SearchService.search_project_literature(
                db=session,
                project_id=proj_a.id,
                user_id=user_a.id,
                query=q2,
                limit=limit2,
                embedding_service=embedding_service,
            )
            print(f"  -> Query 2: '{q2}'")
            print(f"     total_results returned: {res2.total_results} (requested limit: {limit2})")
            assert res2.total_results == 2, f"Expected 2 results with limit=2, got {res2.total_results}"
            assert "Photosynthesis" in res2.results[0].content, f"Expected top match to be Photosynthesis chunk, got: {res2.results[0].content}"

            # Query 3: Multi-tenant isolation verification
            # User B attempts to search User A's project
            print("  -> Query 3: Multi-tenant ownership isolation verification...")
            try:
                SearchService.search_project_literature(
                    db=session,
                    project_id=proj_a.id,
                    user_id=user_b.id,
                    query="database vectors",
                    limit=5,
                    embedding_service=embedding_service,
                )
                assert False, "Security failure: User B was able to query User A's project!"
            except HTTPException as exc:
                print(f"     Ownership check correctly rejected with HTTP {exc.status_code}: {exc.detail}")
                assert exc.status_code == 404, f"Expected 404 Not Found, got {exc.status_code}"

            print("\n  -> All semantic queries, rankings, and filters verified successfully!")

        finally:
            print("\n[Step 4/4] Rolling back test transaction...")
            session.rollback()
            print("  -> Transaction rolled back successfully.")

    with SessionLocal() as count_session:
        final_counts = get_table_counts(count_session)
    print(f"\n[Verification Cleanliness Check] Final DB Row Counts: {final_counts}")
    assert initial_counts == final_counts, f"Database leak detected! Initial: {initial_counts}, Final: {final_counts}"
    print("  -> ZERO data leakage confirmed: database state identical to baseline.")

    print("\n" + "=" * 75)
    print("MILESTONE 6 VERIFICATION COMPLETE: ALL CHECKS PASSED")
    print("=" * 75)


if __name__ == "__main__":
    run_verification()
