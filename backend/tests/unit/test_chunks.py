import io
import uuid
from unittest.mock import patch

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.api import dependencies
from app.core.security import AuthenticatedUser
from app.modules.chunks.chunkers import (
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    ChunkData,
    RecursiveTextSplitter,
)
from app.modules.chunks.models import DocumentChunk
from app.modules.chunks.repository import ChunkRepository
from app.modules.chunks.service import ChunkService
from app.modules.documents.models import Document
from app.modules.documents.repository import DocumentRepository
from app.modules.documents.service import DocumentService


@pytest.fixture(autouse=True)
def mock_supabase_auth(monkeypatch):
    user_a = AuthenticatedUser(
        id=uuid.UUID("a1111111-1111-4000-8000-111111111111"),
        email="user_a@example.com",
    )

    def mock_verify_access_token(token):
        if token == "token-user-a":
            return user_a
        raise HTTPException(status_code=401, detail="Invalid token")

    monkeypatch.setattr(
        dependencies,
        "verify_access_token",
        mock_verify_access_token,
    )


@pytest.fixture
def auth_user_a():
    return {"Authorization": "Bearer token-user-a"}


# ==============================================================================
# 1. Chunker Unit Tests
# ==============================================================================

def test_chunker_empty_input_returns_empty_list():
    splitter = RecursiveTextSplitter(chunk_size=500, chunk_overlap=50)
    assert splitter.split_text("") == []
    assert splitter.create_chunks("") == []


def test_chunker_whitespace_only_returns_empty_list():
    splitter = RecursiveTextSplitter(chunk_size=500, chunk_overlap=50)
    assert splitter.split_text("   \n\n\t   \n   ") == []
    assert splitter.create_chunks("   \n\n\t   \n   ") == []


def test_chunker_short_document_returns_single_chunk():
    text = "ResearchIQ is an automated research assistant."
    splitter = RecursiveTextSplitter(chunk_size=500, chunk_overlap=50)

    chunks = splitter.create_chunks(text)
    assert len(chunks) == 1
    assert chunks[0].chunk_index == 0
    assert chunks[0].content == text
    assert chunks[0].character_count == len(text)
    assert chunks[0].start_char_idx == 0
    assert chunks[0].end_char_idx == len(text)
    assert chunks[0].metadata["start_char_idx"] == 0
    assert chunks[0].metadata["end_char_idx"] == len(text)


def test_chunker_multi_chunk_with_paragraph_preservation():
    p1 = "Paragraph 1: Deep learning has achieved remarkable results in natural language processing."
    p2 = "Paragraph 2: Transformer models rely on self-attention mechanisms to capture dependencies."
    p3 = "Paragraph 3: Retrieval augmented generation combines external knowledge with generative LLMs."
    full_text = f"{p1}\n\n{p2}\n\n{p3}"

    # Set chunk_size small enough so paragraphs don't all fit in one chunk
    splitter = RecursiveTextSplitter(chunk_size=120, chunk_overlap=20)
    chunks = splitter.create_chunks(full_text)

    assert len(chunks) >= 3
    # Check that chunks respect paragraph prefix
    assert any("Paragraph 1:" in c.content for c in chunks)
    assert any("Paragraph 2:" in c.content for c in chunks)
    assert any("Paragraph 3:" in c.content for c in chunks)
    # Check ascending index
    for i, chunk in enumerate(chunks):
        assert chunk.chunk_index == i
        assert len(chunk.content) <= 120


def test_chunker_overlap_correctness():
    text = (
        "alpha beta gamma delta epsilon zeta eta theta "
        "iota kappa lambda mu nu xi omicron pi rho sigma "
        "tau upsilon phi chi psi omega"
    )
    splitter = RecursiveTextSplitter(chunk_size=40, chunk_overlap=15)
    chunks = splitter.create_chunks(text)

    assert len(chunks) > 1
    # Consecutive chunks must have shared substring content reflecting the overlap
    for i in range(len(chunks) - 1):
        curr_words = set(chunks[i].content.split())
        next_words = set(chunks[i + 1].content.split())
        shared = curr_words.intersection(next_words)
        assert len(shared) > 0, f"Expected overlapping words between chunk {i} and {i+1}: {chunks[i].content!r} vs {chunks[i+1].content!r}"


def test_chunker_sentence_and_word_boundary_preservation():
    text = "Sentence one is clear. Sentence two provides context. Sentence three concludes the point."
    splitter = RecursiveTextSplitter(chunk_size=40, chunk_overlap=10)
    chunks = splitter.create_chunks(text)

    assert len(chunks) > 1
    for chunk in chunks:
        # Chunks should not start or end with arbitrary mid-word fragments when space separator exists
        assert not chunk.content.startswith(" ")
        assert not chunk.content.endswith(" ")


def test_chunker_unicode_and_multilingual_text():
    multilingual = (
        "Machine learning (機械学習) and Natural Language Processing (自然言語処理) "
        "have revolutionized research. Éléments clés d'un résumé de recherche scientifique: "
        "Précision, clarté, reproductibilité et rigueur méthodologique."
    )
    splitter = RecursiveTextSplitter(chunk_size=90, chunk_overlap=20)
    chunks = splitter.create_chunks(multilingual)

    assert len(chunks) >= 2
    reconstructed = " ".join(c.content for c in chunks)
    assert "機械学習" in reconstructed
    assert "Éléments clés" in reconstructed


def test_chunker_invalid_configuration_raises_value_error():
    # Negative chunk_size
    with pytest.raises(ValueError, match="chunk_size must be positive"):
        RecursiveTextSplitter(chunk_size=-10, chunk_overlap=5)

    # Zero chunk_size
    with pytest.raises(ValueError, match="chunk_size must be positive"):
        RecursiveTextSplitter(chunk_size=0, chunk_overlap=0)

    # Negative overlap
    with pytest.raises(ValueError, match="chunk_overlap must be non-negative"):
        RecursiveTextSplitter(chunk_size=100, chunk_overlap=-1)

    # Overlap >= chunk_size
    with pytest.raises(ValueError, match="chunk_overlap .* must be strictly less than chunk_size"):
        RecursiveTextSplitter(chunk_size=100, chunk_overlap=100)

    with pytest.raises(ValueError, match="chunk_overlap .* must be strictly less than chunk_size"):
        RecursiveTextSplitter(chunk_size=100, chunk_overlap=150)


def test_chunker_deterministic_output():
    text = (
        "Reproducibility is foundational to scientific literature. "
        "Given the same input text and configuration, chunking must always yield "
        "the exact same sequence of chunks with identical lengths and indices."
    )
    splitter = RecursiveTextSplitter(chunk_size=80, chunk_overlap=20)

    run_1 = [(c.chunk_index, c.content, c.start_char_idx, c.end_char_idx) for c in splitter.create_chunks(text)]
    run_2 = [(c.chunk_index, c.content, c.start_char_idx, c.end_char_idx) for c in splitter.create_chunks(text)]

    assert run_1 == run_2


# ==============================================================================
# 2. Service & Repository Integration Tests
# ==============================================================================

def test_chunk_service_persistence_and_ordering(db_session, client, auth_user_a):
    """
    Verifies that ChunkService persists chunks into database and retrieves them
    in strictly ascending chunk_index order.
    """
    # Create project and document row in DB
    proj_res = client.post(
        "/api/v1/projects/",
        json={"name": "Chunk DB Test Project"},
        headers=auth_user_a,
    )
    project_id = proj_res.json()["id"]

    doc_res = client.post(
        f"/api/v1/projects/{project_id}/documents/upload",
        headers=auth_user_a,
        files={"file": ("chunk_test.txt", io.BytesIO(b"Initial content"), "text/plain")},
    )
    doc_id = doc_res.json()["id"]

    sample_text = (
        "Section 1: Background of the study.\n\n"
        "Section 2: Methodology and algorithmic architecture.\n\n"
        "Section 3: Empirical evaluation and benchmarking.\n\n"
        "Section 4: Concluding remarks and future directions."
    )

    chunks = ChunkService.create_chunks_for_document(
        db_session,
        document_id=doc_id,
        text=sample_text,
        chunk_size=70,
        chunk_overlap=15,
    )

    assert len(chunks) >= 4
    for idx, chunk in enumerate(chunks):
        assert chunk.chunk_index == idx
        assert chunk.document_id == doc_id
        assert chunk.character_count == len(chunk.content)
        assert chunk.chunk_metadata is not None
        assert "start_char_idx" in chunk.chunk_metadata

    # Retrieve from repository and check ordering
    retrieved = ChunkRepository.get_by_document_id(db_session, doc_id)
    assert len(retrieved) == len(chunks)
    assert [c.chunk_index for c in retrieved] == list(range(len(retrieved)))
    assert ChunkRepository.count_by_document_id(db_session, doc_id) == len(chunks)


def test_chunk_replacement_on_retry_prevents_duplicates(db_session, client, auth_user_a):
    """
    When processing is retried or executed repeatedly, existing chunks for that
    document must be purged before new chunks are stored, preventing duplicate records.
    """
    proj_res = client.post(
        "/api/v1/projects/",
        json={"name": "Retry Chunk Project"},
        headers=auth_user_a,
    )
    project_id = proj_res.json()["id"]

    doc_res = client.post(
        f"/api/v1/projects/{project_id}/documents/upload",
        headers=auth_user_a,
        files={"file": ("retry_chunk.txt", io.BytesIO(b"Data"), "text/plain")},
    )
    doc_id = doc_res.json()["id"]

    text_run_1 = "Initial text that produces some chunks for this research paper."
    ChunkService.create_chunks_for_document(
        db_session,
        document_id=doc_id,
        text=text_run_1,
        chunk_size=30,
        chunk_overlap=5,
    )
    count_1 = ChunkRepository.count_by_document_id(db_session, doc_id)
    assert count_1 > 1

    # Run 2: Re-chunking with updated/reprocessed text
    text_run_2 = "Slightly modified text on re-run."
    ChunkService.create_chunks_for_document(
        db_session,
        document_id=doc_id,
        text=text_run_2,
        chunk_size=30,
        chunk_overlap=5,
    )
    retrieved_2 = ChunkRepository.get_by_document_id(db_session, doc_id)

    # Must contain only chunks from Run 2, never accumulating chunks from Run 1
    assert [c.chunk_index for c in retrieved_2] == list(range(len(retrieved_2)))
    assert all("modified" in c.content or "re-run" in c.content or "Slightly" in c.content for c in retrieved_2)


def test_document_deletion_cascades_to_chunks(db_session, client, auth_user_a):
    """
    Deleting a document record must automatically cascade and remove all associated
    chunks from the database.
    """
    proj_res = client.post(
        "/api/v1/projects/",
        json={"name": "Cascade Chunk Project"},
        headers=auth_user_a,
    )
    project_id = proj_res.json()["id"]

    content = b"Content to generate chunks and test cascading deletion."
    doc_res = client.post(
        f"/api/v1/projects/{project_id}/documents/upload",
        headers=auth_user_a,
        files={"file": ("cascade_test.txt", io.BytesIO(content), "text/plain")},
    )
    doc_id = doc_res.json()["id"]

    # Verify chunks exist in DB
    chunks_before = ChunkRepository.get_by_document_id(db_session, doc_id)
    assert len(chunks_before) >= 1

    # Delete the document
    del_res = client.delete(
        f"/api/v1/documents/{doc_id}",
        headers=auth_user_a,
    )
    assert del_res.status_code == 204

    # Chunks must be deleted via CASCADE
    chunks_after = ChunkRepository.get_by_document_id(db_session, doc_id)
    assert len(chunks_after) == 0


def test_project_deletion_cascades_to_chunks(db_session, client, auth_user_a):
    """
    Deleting a project must cascade to documents, and then cascade to chunks.
    """
    proj_res = client.post(
        "/api/v1/projects/",
        json={"name": "Project Cascade Chunks"},
        headers=auth_user_a,
    )
    project_id = proj_res.json()["id"]

    content = b"Research paper text for project cascade testing."
    doc_res = client.post(
        f"/api/v1/projects/{project_id}/documents/upload",
        headers=auth_user_a,
        files={"file": ("proj_cascade.txt", io.BytesIO(content), "text/plain")},
    )
    doc_id = doc_res.json()["id"]

    chunks_before = ChunkRepository.get_by_document_id(db_session, doc_id)
    assert len(chunks_before) >= 1

    # Delete project
    del_res = client.delete(
        f"/api/v1/projects/{project_id}",
        headers=auth_user_a,
    )
    assert del_res.status_code == 204

    # Chunks must be gone
    chunks_after = ChunkRepository.get_by_document_id(db_session, doc_id)
    assert len(chunks_after) == 0


# ==============================================================================
# 3. Pipeline Ingestion & Failure Integration Tests
# ==============================================================================

def test_upload_text_document_automatically_creates_chunks(client, auth_user_a, db_session):
    """
    End-to-end integration: uploading a document executes the background task,
    extracts/normalizes text, and automatically creates chunks in document_chunks.
    """
    proj_res = client.post(
        "/api/v1/projects/",
        json={"name": "Automatic Chunking Test"},
        headers=auth_user_a,
    )
    project_id = proj_res.json()["id"]

    text_content = (
        "Abstract: This study presents a novel architecture for document understanding.\n\n"
        "Introduction: Information retrieval systems often struggle with long context.\n\n"
        "Conclusion: Chunking with recursive boundary preservation significantly improves retrieval."
    )
    upload_res = client.post(
        f"/api/v1/projects/{project_id}/documents/upload",
        headers=auth_user_a,
        files={"file": ("auto_chunk.txt", io.BytesIO(text_content.encode()), "text/plain")},
    )
    assert upload_res.status_code == 201
    doc_id = upload_res.json()["id"]

    # Verify document completed
    detail_res = client.get(f"/api/v1/documents/{doc_id}", headers=auth_user_a)
    assert detail_res.status_code == 200
    assert detail_res.json()["status"] == "completed"

    # Verify chunks in database
    chunks = ChunkRepository.get_by_document_id(db_session, doc_id)
    assert len(chunks) >= 1
    assert any("Abstract:" in c.content for c in chunks)
    assert any("Introduction:" in c.content for c in chunks)


def test_chunking_failure_marks_document_failed(client, auth_user_a, db_session, monkeypatch):
    """
    If chunk creation fails during the ingestion pipeline, the document must be marked
    as 'failed' and NOT marked as 'completed'.
    """
    proj_res = client.post(
        "/api/v1/projects/",
        json={"name": "Chunk Failure Test"},
        headers=auth_user_a,
    )
    project_id = proj_res.json()["id"]

    # Simulate chunking failure
    def mock_failing_chunking(*args, **kwargs):
        raise RuntimeError("Simulated chunking database failure")

    monkeypatch.setattr(ChunkService, "create_chunks_for_document", mock_failing_chunking)

    upload_res = client.post(
        f"/api/v1/projects/{project_id}/documents/upload",
        headers=auth_user_a,
        files={"file": ("fail_chunk.txt", io.BytesIO(b"Valid content that fails during chunking"), "text/plain")},
    )
    assert upload_res.status_code == 201
    doc_id = upload_res.json()["id"]

    detail_res = client.get(f"/api/v1/documents/{doc_id}", headers=auth_user_a)
    assert detail_res.status_code == 200
    assert detail_res.json()["status"] == "failed"
    assert "Document chunking failed" in detail_res.json()["error_message"]


# ==============================================================================
# 5. Milestone 4.1: Database Transaction Integrity Tests
# ==============================================================================


def test_chunk_replacement_failure_restores_previous_chunks(client, auth_user_a, db_session, monkeypatch):
    """
    Test 1: When chunk replacement fails during create_many, transaction rollback
    ensures previously committed chunks remain intact and no partial chunks remain.
    """
    proj_res = client.post("/api/v1/projects/", json={"name": "Tx Integrity Project 1"}, headers=auth_user_a)
    project_id = proj_res.json()["id"]

    upload_res = client.post(
        f"/api/v1/projects/{project_id}/documents/upload",
        headers=auth_user_a,
        files={"file": ("tx_initial.txt", io.BytesIO(b"Initial sentence one. Initial sentence two."), "text/plain")},
    )
    doc_id = upload_res.json()["id"]

    initial_chunks = ChunkRepository.get_by_document_id(db_session, doc_id)
    assert len(initial_chunks) >= 1
    initial_chunk_ids = [c.id for c in initial_chunks]
    initial_contents = [c.content for c in initial_chunks]

    # Simulate failure during create_many on replacement
    def mock_failing_create_many(db, chunks):
        raise RuntimeError("Simulated DB error during chunk insertion")

    monkeypatch.setattr(ChunkRepository, "create_many", mock_failing_create_many)

    result = DocumentService.process_document_task(doc_id, force=True)
    assert result is not None
    assert result.status == "failed"
    assert "Document chunking failed" in (result.error_message or "")

    # Verify previous chunks were restored by rollback
    current_chunks = ChunkRepository.get_by_document_id(db_session, doc_id)
    assert len(current_chunks) == len(initial_chunks)
    assert [c.id for c in current_chunks] == initial_chunk_ids
    assert [c.content for c in current_chunks] == initial_contents


def test_document_completion_failure_rolls_back_chunk_replacement(client, auth_user_a, db_session, monkeypatch):
    """
    Test 2: If DocumentRepository.update_processing_success fails after chunks are staged,
    the entire transaction is rolled back: previous chunks are preserved and document is not completed.
    """
    proj_res = client.post("/api/v1/projects/", json={"name": "Tx Integrity Project 2"}, headers=auth_user_a)
    project_id = proj_res.json()["id"]

    upload_res = client.post(
        f"/api/v1/projects/{project_id}/documents/upload",
        headers=auth_user_a,
        files={"file": ("tx_initial2.txt", io.BytesIO(b"Initial paragraph for rollback test."), "text/plain")},
    )
    doc_id = upload_res.json()["id"]

    initial_chunks = ChunkRepository.get_by_document_id(db_session, doc_id)
    assert len(initial_chunks) >= 1
    initial_chunk_ids = [c.id for c in initial_chunks]

    def mock_failing_update_success(*args, **kwargs):
        raise RuntimeError("Simulated DB error during document completion update")

    monkeypatch.setattr(DocumentRepository, "update_processing_success", mock_failing_update_success)

    result = DocumentService.process_document_task(doc_id, force=True)
    assert result is not None
    assert result.status == "failed"

    # Verify previous chunks remain unchanged
    current_chunks = ChunkRepository.get_by_document_id(db_session, doc_id)
    assert [c.id for c in current_chunks] == initial_chunk_ids


def test_successful_processing_commits_chunks_and_completion_together(client, auth_user_a, db_session):
    """
    Test 3: Successful processing persists new chunks, extracted text, and completed status atomically.
    """
    proj_res = client.post("/api/v1/projects/", json={"name": "Tx Success Project"}, headers=auth_user_a)
    project_id = proj_res.json()["id"]

    content = b"Comprehensive text content that validates atomic persistence of chunks and metadata."
    upload_res = client.post(
        f"/api/v1/projects/{project_id}/documents/upload",
        headers=auth_user_a,
        files={"file": ("atomic_success.txt", io.BytesIO(content), "text/plain")},
    )
    doc_id = upload_res.json()["id"]

    detail_res = client.get(f"/api/v1/documents/{doc_id}", headers=auth_user_a)
    assert detail_res.status_code == 200
    doc_data = detail_res.json()
    assert doc_data["status"] == "completed"
    assert "Comprehensive text content" in doc_data["extracted_text"]
    assert doc_data["error_message"] is None

    chunks = ChunkRepository.get_by_document_id(db_session, doc_id)
    assert len(chunks) >= 1
    assert any("Comprehensive text" in c.content for c in chunks)


def test_failure_recording_committed_separately_after_rollback(client, auth_user_a, db_session, monkeypatch):
    """
    Test 4: When the final transaction fails and rolls back, document failure status
    is committed separately in a clean transaction.
    """
    proj_res = client.post("/api/v1/projects/", json={"name": "Failure Commit Project"}, headers=auth_user_a)
    project_id = proj_res.json()["id"]

    upload_res = client.post(
        f"/api/v1/projects/{project_id}/documents/upload",
        headers=auth_user_a,
        files={"file": ("fail_commit.txt", io.BytesIO(b"Valid text before failure simulation."), "text/plain")},
    )
    doc_id = upload_res.json()["id"]

    def mock_db_failure(*args, **kwargs):
        raise RuntimeError("Database connection reset during chunking")

    monkeypatch.setattr(ChunkService, "create_chunks_for_document", mock_db_failure)

    res = DocumentService.process_document_task(doc_id, force=True)
    assert res is not None
    assert res.status == "failed"
    assert "Document chunking failed" in (res.error_message or "")

    detail_res = client.get(f"/api/v1/documents/{doc_id}", headers=auth_user_a)
    assert detail_res.status_code == 200
    assert detail_res.json()["status"] == "failed"


def test_retry_after_failure_replaces_cleanly_without_duplicates(client, auth_user_a, db_session, monkeypatch):
    """
    Test 5: Retrying after failure produces clean sequential chunks without duplicates.
    """
    proj_res = client.post("/api/v1/projects/", json={"name": "Retry Success Project"}, headers=auth_user_a)
    project_id = proj_res.json()["id"]

    def mock_fail_first_time(*args, **kwargs):
        raise RuntimeError("First attempt failure")

    with monkeypatch.context() as m:
        m.setattr(ChunkService, "create_chunks_for_document", mock_fail_first_time)
        upload_res = client.post(
            f"/api/v1/projects/{project_id}/documents/upload",
            headers=auth_user_a,
            files={"file": ("retry_clean.txt", io.BytesIO(b"Paragraph one for retry.\n\nParagraph two for retry."), "text/plain")},
        )
        doc_id = upload_res.json()["id"]

    doc_state = client.get(f"/api/v1/documents/{doc_id}", headers=auth_user_a).json()
    assert doc_state["status"] == "failed"

    retry_res = client.post(f"/api/v1/documents/{doc_id}/retry", headers=auth_user_a)
    assert retry_res.status_code == 200

    final_res = client.get(f"/api/v1/documents/{doc_id}", headers=auth_user_a).json()
    assert final_res["status"] == "completed"
    assert final_res["error_message"] is None

    chunks = ChunkRepository.get_by_document_id(db_session, doc_id)
    assert len(chunks) >= 1
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))


def test_concurrent_workers_cannot_both_claim_and_replace_document(client, auth_user_a, db_session):
    """
    Test 6: Two workers attempting to process the same document simultaneously cannot both claim it.
    The second worker returns None and skips processing.
    """
    proj_res = client.post("/api/v1/projects/", json={"name": "Concurrency Project"}, headers=auth_user_a)
    project_id = proj_res.json()["id"]

    upload_res = client.post(
        f"/api/v1/projects/{project_id}/documents/upload",
        headers=auth_user_a,
        files={"file": ("concurrent.txt", io.BytesIO(b"Concurrent document content test."), "text/plain")},
    )
    doc_id = upload_res.json()["id"]

    doc = db_session.scalar(select(Document).where(Document.id == doc_id))
    doc.status = "processing"
    db_session.commit()

    claimed = DocumentRepository.claim_for_processing(db_session, doc_id, force=False)
    assert claimed is None

    worker_2_res = DocumentService.process_document_task(doc_id, force=False)
    assert worker_2_res is None


def test_multipage_pdf_assigns_chunk_page_numbers(client, auth_user_a, db_session):
    """Multi-page PDF extraction tracks 1-based page spans and persists chunk page_number."""
    from reportlab.pdfgen import canvas
    from app.modules.documents.processors.extraction import process_document_content
    from app.modules.documents.processors.pdf import extract_pdf_pages

    pdf_buffer = io.BytesIO()
    c = canvas.Canvas(pdf_buffer)
    c.drawString(72, 720, "Page one introduction text about transformer attention mechanisms. " * 20)
    c.showPage()
    c.drawString(72, 720, "Page two experimental evaluation and ablation findings. " * 20)
    c.showPage()
    c.save()
    pdf_bytes = pdf_buffer.getvalue()

    extracted_text, page_count, page_spans = extract_pdf_pages(pdf_bytes)
    assert page_count == 2
    assert len(page_spans) == 2
    assert [span[0] for span in page_spans] == [1, 2]

    extraction = process_document_content(pdf_bytes, "multipage.pdf")
    assert extraction.page_count == 2
    assert extraction.page_spans == page_spans

    prepared = ChunkService.prepare_chunks(
        extraction.text,
        chunk_size=350,
        chunk_overlap=30,
        page_spans=extraction.page_spans,
    )
    assert len(prepared) >= 2
    assert any(chunk.page_number == 1 for chunk in prepared)
    assert any(chunk.page_number == 2 for chunk in prepared)

    proj_res = client.post("/api/v1/projects/", json={"name": "PDF Page Project"}, headers=auth_user_a)
    project_id = proj_res.json()["id"]
    upload_res = client.post(
        f"/api/v1/projects/{project_id}/documents/upload",
        headers=auth_user_a,
        files={"file": ("multipage.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
    )
    assert upload_res.status_code == 201
    doc_id = upload_res.json()["id"]

    chunks = ChunkRepository.get_by_document_id(db_session, doc_id)
    assert len(chunks) >= 2
    assert chunks[0].page_number == 1
    assert chunks[0].chunk_metadata["page_number"] == 1
    assert any(c.page_number == 2 and c.chunk_metadata["page_number"] == 2 for c in chunks)

