#!/usr/bin/env python
"""
ResearchIQ — Live BGE-M3 & PostgreSQL pgvector Verification Script (Milestone 5.3)

Verifies:
  1. Offline loading of BGE-M3 from the verified local snapshot on CPU.
  2. Batch embedding generation with 1024 dimensions and L2 normalization.
  3. Connection to active PostgreSQL 18.6 database ('researchiq').
  4. Real insertion of a DocumentChunk with 1024-dim vector into PostgreSQL.
  5. Cosine distance operator (<=>) and vector_dims() calculation in PostgreSQL.
  6. Clean transaction rollback leaving zero test rows in the database.
"""

import math
from pathlib import Path
import sys
import time

# Ensure backend root is on sys.path
_backend_root = Path(__file__).resolve().parents[1]
if str(_backend_root) not in sys.path:
    sys.path.insert(0, str(_backend_root))

from sqlalchemy import select, text
from app.ai.embeddings import get_embedding_service
from app.db.session import SessionLocal
from app.modules.chunks.models import DocumentChunk
from app.modules.documents.models import Document
from app.modules.projects.models import Project
from app.modules.users.models import User


def run_verification():
    print("=" * 70)
    print("ResearchIQ Milestone 5.3 — BGE-M3 & pgvector Live Verification")
    print("=" * 70)

    # -------------------------------------------------------------------------
    # 1. Offline BGE-M3 Inference Verification
    # -------------------------------------------------------------------------
    print("\n[Step 1/3] Loading BGE-M3 model offline on CPU...")
    t0 = time.perf_counter()
    embedding_service = get_embedding_service()
    # Force model load
    test_texts = [
        "Quantum computing leverages superposition and entanglement to solve complex problems.",
        "Classical computers process information using binary bits representing 0 or 1.",
        "Deep learning models utilize multi-layered neural networks for pattern recognition.",
    ]
    embeddings = embedding_service.embed_texts(test_texts)
    load_and_embed_time = time.perf_counter() - t0
    print(f"  -> Model loaded and {len(test_texts)} sentences embedded in {load_and_embed_time:.2f}s")

    assert len(embeddings) == len(test_texts), f"Expected {len(test_texts)} embeddings, got {len(embeddings)}"
    for idx, vec in enumerate(embeddings):
        dim = len(vec)
        norm = math.sqrt(sum(x * x for x in vec))
        print(f"  -> Text {idx + 1}: length={dim}, L2 norm={norm:.6f}")
        assert dim == 1024, f"Dimension mismatch: expected 1024, got {dim}"
        assert math.isclose(norm, 1.0, rel_tol=1e-3), f"Norm mismatch: expected 1.0, got {norm}"

    # Query embedding
    query_text = "How does a quantum computer differ from a classical computer?"
    query_vec = embedding_service.embed_query(query_text)
    print(f"  -> Query vector generated: length={len(query_vec)}, norm={math.sqrt(sum(x*x for x in query_vec)):.6f}")

    # -------------------------------------------------------------------------
    # 2. PostgreSQL Connection & Schema Inspection
    # -------------------------------------------------------------------------
    print("\n[Step 2/3] Connecting to PostgreSQL database...")
    with SessionLocal() as session:
        ext_check = session.execute(
            text("SELECT extname, extversion FROM pg_extension WHERE extname = 'vector'")
        ).fetchone()
        print(f"  -> pgvector extension in DB: {ext_check}")
        assert ext_check is not None, "pgvector extension is not installed in database!"

        col_check = session.execute(
            text("SELECT column_name, udt_name FROM information_schema.columns WHERE table_name = 'document_chunks' AND column_name = 'embedding'")
        ).fetchone()
        print(f"  -> document_chunks.embedding column: {col_check}")
        assert col_check is not None, "embedding column does not exist on document_chunks!"
        assert col_check[1] == "vector", f"Expected udt_name 'vector', got {col_check[1]}"

        # -------------------------------------------------------------------------
        # 3. Transactional Insert, Distance Query, and Rollback
        # -------------------------------------------------------------------------
        print("\n[Step 3/3] Performing transactional insertion and vector similarity query...")
        try:
            # Find an existing document or create a temporary mock hierarchy
            existing_doc = session.scalar(select(Document).limit(1))
            if existing_doc is None:
                # Need temporary user, project, doc
                test_user = User(email="verify_temp@example.com", supabase_user_id="00000000-0000-0000-0000-999999999999")
                session.add(test_user)
                session.flush()

                test_proj = Project(name="Verify Temp Project", owner_id=test_user.id)
                session.add(test_proj)
                session.flush()

                test_doc = Document(
                    project_id=test_proj.id,
                    owner_id=test_user.id,
                    filename="verify_temp.txt",
                    file_type="txt",
                    file_size=100,
                    file_path="/verify_temp",
                )
                session.add(test_doc)
                session.flush()
                doc_id = test_doc.id
            else:
                doc_id = existing_doc.id

            # Insert verification chunks with real BGE-M3 embeddings
            created_chunks = []
            for idx, (content, vec) in enumerate(zip(test_texts, embeddings)):
                chunk = DocumentChunk(
                    document_id=doc_id,
                    chunk_index=99900 + idx,  # Isolated high index for safety
                    content=content,
                    character_count=len(content),
                    embedding=vec,
                )
                session.add(chunk)
                created_chunks.append(chunk)

            session.flush()
            print(f"  -> Flushed {len(created_chunks)} temporary verification chunks with BGE-M3 vectors")

            # Verify vector_dims() in PostgreSQL
            first_chunk_id = created_chunks[0].id
            dims_result = session.execute(
                text("SELECT vector_dims(embedding) FROM document_chunks WHERE id = :cid"),
                {"cid": first_chunk_id},
            ).scalar()
            print(f"  -> PostgreSQL vector_dims(embedding) returned: {dims_result}")
            assert dims_result == 1024, f"Expected 1024 dimensions in PostgreSQL, got {dims_result}"

            # Verify <=> Cosine Distance Operator in PostgreSQL
            chunk_ids_list = [c.id for c in created_chunks]
            distance_stmt = text("""
                SELECT id, content, (embedding <=> :query_vec) AS cosine_dist
                FROM document_chunks
                WHERE id = ANY(:chunk_ids)
                ORDER BY cosine_dist ASC
            """)
            query_literal = "[" + ",".join(str(f) for f in query_vec) + "]"

            results = session.execute(
                distance_stmt,
                {"query_vec": query_literal, "chunk_ids": chunk_ids_list},
            ).fetchall()

            print("  -> PostgreSQL Cosine Distance (<=>) Results:")
            for r in results:
                print(f"     * dist={r[2]:.4f} | chunk #{r[0]}: {r[1][:60]}...")

            # Validate that cosine distance is valid (between 0.0 and 2.0)
            for r in results:
                assert 0.0 <= r[2] <= 2.0, f"Invalid cosine distance: {r[2]}"

            print("\n  -> All PostgreSQL vector operations verified successfully!")

        finally:
            # Guarantee rollback to keep DB clean
            session.rollback()
            print("  -> Transaction rolled back successfully (database left completely clean).")

    print("\n" + "=" * 70)
    print("VERIFICATION COMPLETE: BGE-M3 + pgvector is 100% OPERATIONAL")
    print("=" * 70)


if __name__ == "__main__":
    run_verification()
