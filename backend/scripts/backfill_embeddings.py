#!/usr/bin/env python
"""
ResearchIQ — Embedding Backfill Utility (Milestone 5.3)

Safely populates missing 1024-dimensional BGE-M3 embeddings for existing document chunks.

Design & Concurrency Safeguards:
  1. Reads bounded batches of chunk IDs and content in a short-lived read transaction that exits immediately.
  2. Runs offline BGE-M3 model inference strictly outside database transactions (zero DB locks during compute).
  3. Pre-validates generated vectors: checks exact dimension (1024), rejects non-finite values (NaN/Inf),
     handles overflow, and strictly rejects boolean values.
  4. Starts a new write transaction per batch and applies updates using conditional SQL:
       UPDATE document_chunks SET embedding = :vec WHERE id = :id AND embedding IS NULL
  5. Treats rowcount == 0 strictly as 'skipped/not updated' (handles rows populated concurrently or removed).
  6. Commits each batch independently; failures at batch N leave batches 1..N-1 safely committed.

Invocation from project root (D:\\ResearchIQ):
  .\\.venv\\Scripts\\python.exe backend\\scripts\\backfill_embeddings.py

Invocation from backend directory (D:\\ResearchIQ\\backend):
  ..\\.venv\\Scripts\\python.exe scripts\\backfill_embeddings.py
"""

import logging
import math
import os
from pathlib import Path
import sys
from typing import Any

# Ensure backend root is on sys.path for reliable imports regardless of current working directory
_backend_root = Path(__file__).resolve().parents[1]
if str(_backend_root) not in sys.path:
    sys.path.insert(0, str(_backend_root))

from sqlalchemy import select, update
from app.db.session import SessionLocal
from app.modules.chunks.models import DocumentChunk
from app.ai.embeddings import get_embedding_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("backfill_embeddings")

BATCH_SIZE: int = 32
EXPECTED_DIM: int = 1024


def validate_vector(vector: Any) -> list[float]:
    """
    Validates that vector contains exactly 1024 finite numeric values.
    Explicitly rejects booleans, NaN, Inf, and overflow values.
    """
    if hasattr(vector, "tolist"):
        vector = vector.tolist()

    if not isinstance(vector, (list, tuple)):
        raise ValueError(f"Vector must be a sequence; got {type(vector).__name__}")

    if len(vector) != EXPECTED_DIM:
        raise ValueError(f"Vector dimension mismatch: expected {EXPECTED_DIM}, got {len(vector)}")

    validated: list[float] = []
    for idx, item in enumerate(vector):
        if isinstance(item, bool):
            raise ValueError(
                f"Vector element at index {idx} is a boolean, which is invalid for numeric vectors: {item!r}"
            )

        if not isinstance(item, (int, float)):
            raise ValueError(
                f"Vector element at index {idx} has invalid non-numeric type {type(item).__name__}: {item!r}"
            )

        try:
            num = float(item)
        except (OverflowError, ValueError) as conv_err:
            raise ValueError(
                f"Vector element at index {idx} overflowed or cannot be converted to float: {item!r} ({conv_err})"
            ) from conv_err

        if not math.isfinite(num):
            raise ValueError(f"Vector element at index {idx} is non-finite (NaN or Inf): {num}")

        validated.append(num)

    return validated


def backfill_embeddings(batch_size: int = BATCH_SIZE) -> dict[str, int]:
    """
    Executes batched backfill of missing embeddings in document_chunks.
    Returns summary statistics: {'updated': count, 'skipped': count}.
    """
    logger.info("Initializing BGE-M3 embedding service for backfill...")
    embedding_service = get_embedding_service()

    total_updated = 0
    total_skipped = 0
    last_id = 0

    logger.info("Starting batched backfill (batch_size=%d)...", batch_size)

    while True:
        # =====================================================================
        # Step 1: Read bounded batch & immediately end read transaction
        # =====================================================================
        with SessionLocal() as read_session:
            stmt = (
                select(DocumentChunk.id, DocumentChunk.content)
                .where(
                    DocumentChunk.id > last_id,
                    DocumentChunk.embedding.is_(None),
                )
                .order_by(DocumentChunk.id.asc())
                .limit(batch_size)
            )
            rows: list[tuple[int, str]] = list(read_session.execute(stmt).all())

        # Read transaction is now closed
        if not rows:
            logger.info("Backfill complete. No remaining chunks with missing embeddings.")
            break

        last_id = rows[-1][0]
        chunk_ids = [r[0] for r in rows]
        chunk_texts = [r[1] for r in rows]

        # =====================================================================
        # Step 2: Generate embeddings outside database transactions
        # =====================================================================
        try:
            embeddings = embedding_service.embed_texts(chunk_texts)
        except Exception as inf_exc:
            logger.error(
                "Model inference failed for chunk batch ending at ID %d: %s. "
                "Previously committed batches remain safe.",
                last_id,
                inf_exc,
            )
            raise

        # =====================================================================
        # Step 3: Validate count, dimensions, finite values, and boolean rejection
        # =====================================================================
        if len(embeddings) != len(rows):
            raise ValueError(
                f"Generated embedding count ({len(embeddings)}) does not match "
                f"chunk row count ({len(rows)})"
            )

        validated_vectors: list[list[float]] = [
            validate_vector(vec) for vec in embeddings
        ]

        # =====================================================================
        # Step 4: Start new write transaction & execute conditional UPDATE
        # =====================================================================
        with SessionLocal() as write_session:
            try:
                batch_updated = 0
                batch_skipped = 0

                for chunk_id, vector in zip(chunk_ids, validated_vectors, strict=True):
                    # Conditional SQL update: matches chunk_id AND verifies embedding is still NULL
                    update_stmt = (
                        update(DocumentChunk)
                        .where(
                            DocumentChunk.id == chunk_id,
                            DocumentChunk.embedding.is_(None),
                        )
                        .values(embedding=vector)
                    )
                    result = write_session.execute(update_stmt)

                    # Treat rowcount == 0 strictly as skipped/not updated
                    if result.rowcount == 1:
                        batch_updated += 1
                    else:
                        batch_skipped += 1

                # Commit each batch independently
                write_session.commit()

                total_updated += batch_updated
                total_skipped += batch_skipped

                logger.info(
                    "Committed batch (up to ID %d): %d updated, %d skipped/not updated (total updated: %d)",
                    last_id,
                    batch_updated,
                    batch_skipped,
                    total_updated,
                )

            except Exception as write_exc:
                # Roll back only the current failed batch; previous batches remain committed
                write_session.rollback()
                logger.error(
                    "Write transaction failed for batch ending at ID %d: %s. "
                    "All previously committed batches remain safe.",
                    last_id,
                    write_exc,
                )
                raise

    logger.info(
        "Backfill summary: %d chunks updated, %d chunks skipped/not updated.",
        total_updated,
        total_skipped,
    )
    return {"updated": total_updated, "skipped": total_skipped}


if __name__ == "__main__":
    backfill_embeddings()

