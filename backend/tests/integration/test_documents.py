
import io
import uuid

import pytest
from fastapi import HTTPException

from app.api import dependencies
from app.core.security import AuthenticatedUser


@pytest.fixture(autouse=True)
def mock_supabase_auth(monkeypatch):
    user_a = AuthenticatedUser(
        id=uuid.UUID("a1111111-1111-4000-8000-111111111111"),
        email="user_a@example.com",
    )

    user_b = AuthenticatedUser(
        id=uuid.UUID("b2222222-2222-4000-8000-222222222222"),
        email="user_b@example.com",
    )

    def mock_verify_access_token(token):
        if token == "token-user-a":
            return user_a

        if token == "token-user-b":
            return user_b

        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token",
        )

    monkeypatch.setattr(
        dependencies,
        "verify_access_token",
        mock_verify_access_token,
    )


@pytest.fixture
def auth_user_a():
    return {"Authorization": "Bearer token-user-a"}


@pytest.fixture
def auth_user_b():
    return {"Authorization": "Bearer token-user-b"}


@pytest.fixture
def project_a(client, auth_user_a):
    response = client.post(
        "/api/v1/projects/",
        headers=auth_user_a,
        json={
            "name": "Quantum Research",
            "description": "Project for physics",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_upload_text_document_success(client, auth_user_a, project_a):
    file_content = b"This is a research document on quantum entanglement."
    file = io.BytesIO(file_content)

    response = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("quantum_notes.txt", file, "text/plain")},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["filename"] == "quantum_notes.txt"
    assert data["file_type"] == "text/plain"
    assert data["file_size"] == len(file_content)
    assert data["project_id"] == project_a["id"]
    assert data["status"] == "pending"

    # Verifies that background processing completes and updates status
    get_res = client.get(f"/api/v1/documents/{data['id']}", headers=auth_user_a)
    assert get_res.status_code == 200
    assert get_res.json()["status"] == "completed"
    assert get_res.json()["page_count"] == 1


def test_upload_markdown_document_success(client, auth_user_a, project_a):
    file_content = b"# Research Overview\n\n- Finding 1\n- Finding 2"
    file = io.BytesIO(file_content)

    response = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("overview.md", file, "text/markdown")},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["filename"] == "overview.md"
    assert data["file_type"] == "text/markdown"


def test_upload_empty_file_fails(client, auth_user_a, project_a):
    empty_file = io.BytesIO(b"")

    response = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("empty.txt", empty_file, "text/plain")},
    )

    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_upload_unsupported_file_fails(client, auth_user_a, project_a):
    file = io.BytesIO(b"binary payload")

    response = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("malicious.exe", file, "application/octet-stream")},
    )

    assert response.status_code == 400
    assert "unsupported" in response.json()["detail"].lower()


def test_upload_to_nonexistent_project_fails(client, auth_user_a):
    file = io.BytesIO(b"Some text")

    response = client.post(
        "/api/v1/projects/99999/documents/upload",
        headers=auth_user_a,
        files={"file": ("notes.txt", file, "text/plain")},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found"


def test_upload_to_other_users_project_forbidden(
    client, auth_user_a, auth_user_b, project_a
):
    # User B attempts to upload a document to User A's project.
    file = io.BytesIO(b"Infiltrating project")

    response = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_b,
        files={"file": ("hack.txt", file, "text/plain")},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found"


def test_list_documents(client, auth_user_a, project_a):
    for i in range(2):
        file = io.BytesIO(f"Document content {i}".encode("utf-8"))
        client.post(
            f"/api/v1/projects/{project_a['id']}/documents/upload",
            headers=auth_user_a,
            files={"file": (f"doc_{i}.txt", file, "text/plain")},
        )

    response = client.get(
        f"/api/v1/projects/{project_a['id']}/documents/",
        headers=auth_user_a,
    )

    assert response.status_code == 200
    docs = response.json()
    assert len(docs) == 2


def test_list_documents_other_user_forbidden(client, auth_user_b, project_a):
    response = client.get(
        f"/api/v1/projects/{project_a['id']}/documents/",
        headers=auth_user_b,
    )

    assert response.status_code == 404


def test_get_document_detail_with_extracted_text(client, auth_user_a, project_a):
    raw_text = "Important key finding from the research paper."
    file = io.BytesIO(raw_text.encode("utf-8"))

    upload_res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("paper.txt", file, "text/plain")},
    )
    doc_id = upload_res.json()["id"]

    res = client.get(
        f"/api/v1/documents/{doc_id}",
        headers=auth_user_a,
    )

    assert res.status_code == 200
    doc_data = res.json()
    assert doc_data["id"] == doc_id
    assert doc_data["extracted_text"] == raw_text


def test_get_other_users_document_forbidden(
    client, auth_user_a, auth_user_b, project_a
):
    file = io.BytesIO(b"Secret research")

    upload_res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("secret.txt", file, "text/plain")},
    )
    doc_id = upload_res.json()["id"]

    res = client.get(
        f"/api/v1/documents/{doc_id}",
        headers=auth_user_b,
    )

    assert res.status_code == 404


def test_download_document_success(client, auth_user_a, project_a):
    file_bytes = b"Exact byte content of the research file."
    file = io.BytesIO(file_bytes)

    upload_res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("download_test.txt", file, "text/plain")},
    )
    doc_id = upload_res.json()["id"]

    res = client.get(
        f"/api/v1/documents/{doc_id}/download",
        headers=auth_user_a,
    )

    assert res.status_code == 200
    assert res.content == file_bytes


def test_delete_document_success(client, auth_user_a, project_a):
    file = io.BytesIO(b"To be deleted")

    upload_res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("delete_me.txt", file, "text/plain")},
    )
    doc_id = upload_res.json()["id"]

    del_res = client.delete(
        f"/api/v1/documents/{doc_id}",
        headers=auth_user_a,
    )
    assert del_res.status_code == 204

    get_res = client.get(
        f"/api/v1/documents/{doc_id}",
        headers=auth_user_a,
    )
    assert get_res.status_code == 404


def test_upload_document_cleans_up_file_on_database_failure(
    client, auth_user_a, project_a, monkeypatch
):
    """
    Verifies that if DocumentRepository.create raises an exception,
    the written file is removed and not left orphaned.
    """
    from app.modules.documents.repository import DocumentRepository
    from app.modules.documents.service import DocumentService

    def mock_create_failure(*args, **kwargs):
        raise RuntimeError(
            "Simulated database failure during document persistence"
        )

    monkeypatch.setattr(DocumentRepository, "create", mock_create_failure)

    storage_path = DocumentService.get_storage_path(project_a["id"])

    file = io.BytesIO(b"Data that should not linger on disk")

    with pytest.raises(RuntimeError, match="Simulated database failure"):
        client.post(
            f"/api/v1/projects/{project_a['id']}/documents/upload",
            headers=auth_user_a,
            files={"file": ("orphan_test.txt", file, "text/plain")},
        )

    remaining_files = list(storage_path.glob("*orphan_test.txt"))
    assert len(remaining_files) == 0


def test_storage_isolation_keeps_development_storage_clean(
    client, auth_user_a, project_a
):
    """
    Verifies that document upload tests use isolated temporary storage
    and do not write to backend/storage/documents/.
    """
    from pathlib import Path

    dev_storage = (
        Path(__file__).resolve().parents[2] / "storage" / "documents" / "1"
    )

    file = io.BytesIO(b"Isolation verification content")

    upload_res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("isolation_check.txt", file, "text/plain")},
    )

    assert upload_res.status_code == 201

    if dev_storage.exists():
        residual_in_dev = list(dev_storage.glob("*isolation_check.txt"))
        assert len(residual_in_dev) == 0


def test_upload_oversized_file_rejected_with_413(
    client, auth_user_a, project_a, monkeypatch
):
    """
    Verifies that an oversized upload is rejected with 413 and
    no files or database records are created.
    """
    from app.core.config import settings
    from app.modules.documents.service import DocumentService

    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_BYTES", 100)

    storage_path = DocumentService.get_storage_path(project_a["id"])

    oversized_bytes = b"A" * 150
    file = io.BytesIO(oversized_bytes)

    res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("large_file.txt", file, "text/plain")},
    )

    assert res.status_code == 413
    assert "exceeds maximum permitted size" in res.json()["detail"].lower()

    assert len(list(storage_path.glob("*large_file.txt"))) == 0

    list_res = client.get(
        f"/api/v1/projects/{project_a['id']}/documents/",
        headers=auth_user_a,
    )
    assert len(list_res.json()) == 0


def test_upload_pdf_with_invalid_signature_rejected(client, auth_user_a, project_a):
    """
    Verifies that a PDF without the standard %PDF- signature is rejected.
    """
    from app.modules.documents.service import DocumentService

    fake_pdf_bytes = b"NOT_A_REAL_PDF_HEADER executable content"
    file = io.BytesIO(fake_pdf_bytes)

    res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("fake.pdf", file, "application/pdf")},
    )

    assert res.status_code == 400
    assert "Missing standard %PDF- header signature" in res.json()["detail"]

    storage_path = DocumentService.get_storage_path(project_a["id"])
    assert len(list(storage_path.glob("*fake.pdf"))) == 0


def test_upload_pdf_with_valid_signature_success(client, auth_user_a, project_a):
    """
    Verifies that a file starting with %PDF- is accepted and parsed.
    """
    valid_pdf_bytes = (
        b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF"
    )
    file = io.BytesIO(valid_pdf_bytes)

    res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("valid.pdf", file, "application/pdf")},
    )

    assert res.status_code == 201
    assert res.json()["filename"] == "valid.pdf"


def test_cors_headers_for_allowed_and_disallowed_origins(client):
    """
    Verifies that configured CORS origins receive the expected headers.
    """
    res_allowed = client.get(
        "/health",
        headers={"Origin": "http://localhost:5173"},
    )
    assert res_allowed.status_code == 200
    assert (
        res_allowed.headers.get("access-control-allow-origin")
        == "http://localhost:5173"
    )
    assert res_allowed.headers.get("access-control-allow-credentials") == "true"

    res_allowed_3000 = client.get(
        "/health",
        headers={"Origin": "http://localhost:3000"},
    )
    assert res_allowed_3000.status_code == 200
    assert (
        res_allowed_3000.headers.get("access-control-allow-origin")
        == "http://localhost:3000"
    )

    res_disallowed = client.get(
        "/health",
        headers={"Origin": "http://evil-attacker.com"},
    )
    assert res_disallowed.status_code == 200
    assert "access-control-allow-origin" not in res_disallowed.headers


def test_concurrent_request_not_blocked_during_upload(
    client, auth_user_a, project_a, monkeypatch
):
    """
    Verifies that expensive upload processing does not block unrelated
    endpoints such as /health.
    """
    import concurrent.futures
    import time

    from app.modules.documents.repository import DocumentRepository

    original_create = DocumentRepository.create

    def slow_create(*args, **kwargs):
        time.sleep(0.3)
        return original_create(*args, **kwargs)

    monkeypatch.setattr(DocumentRepository, "create", slow_create)

    def do_upload():
        file = io.BytesIO(b"Data for concurrency test")
        return client.post(
            f"/api/v1/projects/{project_a['id']}/documents/upload",
            headers=auth_user_a,
            files={"file": ("conc.txt", file, "text/plain")},
        )

    def do_health():
        time.sleep(0.05)
        t0 = time.perf_counter()
        res = client.get("/health")
        elapsed = time.perf_counter() - t0
        return res, elapsed

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        f_upload = executor.submit(do_upload)
        f_health = executor.submit(do_health)

        upload_res = f_upload.result()
        health_res, health_elapsed = f_health.result()

    assert upload_res.status_code == 201
    assert health_res.status_code == 200
    assert health_elapsed < 0.5


def test_document_listing_defers_extracted_text(
    client, auth_user_a, project_a, db_session
):
    """
    Verifies that listing defers extracted_text while detail loads it.
    """
    from app.modules.documents.repository import DocumentRepository

    owner_id = project_a["owner_id"]

    file = io.BytesIO(b"Specific test content for deferral verification.")

    res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("deferred_test.txt", file, "text/plain")},
    )

    assert res.status_code == 201
    doc_id = res.json()["id"]

    docs = DocumentRepository.get_by_project(
        db_session,
        project_id=project_a["id"],
        owner_id=owner_id,
    )
    target_doc = next(d for d in docs if d.id == doc_id)
    assert "extracted_text" not in target_doc.__dict__

    doc_detail = DocumentRepository.get_by_id(
        db_session,
        document_id=doc_id,
        owner_id=owner_id,
    )
    assert "extracted_text" in doc_detail.__dict__
    assert doc_detail.extracted_text == (
        "Specific test content for deferral verification."
    )

    list_res = client.get(
        f"/api/v1/projects/{project_a['id']}/documents/",
        headers=auth_user_a,
    )
    assert list_res.status_code == 200

    list_items = list_res.json()
    item = next(i for i in list_items if i["id"] == doc_id)
    assert "extracted_text" not in item

    detail_res = client.get(
        f"/api/v1/documents/{doc_id}",
        headers=auth_user_a,
    )
    assert detail_res.status_code == 200
    assert (
        detail_res.json()["extracted_text"]
        == "Specific test content for deferral verification."
    )


def test_models_utc_timestamps_serialization(client, auth_user_a, project_a):
    """
    Verifies that User, Project, and Document timestamps serialize correctly.
    """
    from datetime import datetime

    p_res = client.get(
        f"/api/v1/projects/{project_a['id']}",
        headers=auth_user_a,
    )
    assert p_res.status_code == 200

    p_data = p_res.json()
    created_at = datetime.fromisoformat(p_data["created_at"])
    updated_at = datetime.fromisoformat(p_data["updated_at"])

    assert created_at is not None
    assert updated_at is not None

    u_res = client.get("/api/v1/users/me", headers=auth_user_a)
    assert u_res.status_code == 200

    u_data = u_res.json()
    user_created_at = datetime.fromisoformat(u_data["created_at"])
    assert user_created_at is not None


# ─────────────────────────────────────────────────────────────────────────────
# Phase 3 — New tests: document edge cases
# ─────────────────────────────────────────────────────────────────────────────

def test_download_missing_physical_file_returns_404(client, auth_user_a, project_a):
    """
    If a document record exists in the database but its physical file has been
    deleted externally, GET /documents/{id}/download must return 404.
    """
    file = io.BytesIO(b"Content that will be externally deleted")

    upload_res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("to_be_deleted.txt", file, "text/plain")},
    )
    assert upload_res.status_code == 201
    doc_id = upload_res.json()["id"]

    # Simulate external file deletion (e.g. storage incident)
    from app.modules.documents.service import DocumentService
    storage_path = DocumentService.get_storage_path(project_a["id"])
    for f in storage_path.glob("*to_be_deleted.txt"):
        f.unlink()

    res = client.get(
        f"/api/v1/documents/{doc_id}/download",
        headers=auth_user_a,
    )
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()


def test_path_traversal_filename_is_sanitized(client, auth_user_a, project_a):
    """
    A filename containing path traversal sequences (../../) must be sanitized
    to its basename only. The file must be saved under the project storage dir,
    not an arbitrary directory.
    """
    from app.modules.documents.service import DocumentService

    traversal_filename = "../../etc/passwd.txt"
    file = io.BytesIO(b"Traversal attempt payload")

    res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": (traversal_filename, file, "text/plain")},
    )

    # Upload should succeed — the filename is sanitized, not rejected
    assert res.status_code == 201

    storage_path = DocumentService.get_storage_path(project_a["id"])

    # The file must be inside the project storage directory
    stored_files = list(storage_path.glob("*passwd.txt"))
    assert len(stored_files) == 1, "Sanitized file must be inside the project directory"

    # No file should exist outside the storage dir
    import os
    stored_abs = stored_files[0].resolve()
    storage_abs = storage_path.resolve()
    assert str(stored_abs).startswith(str(storage_abs)), (
        f"File was stored outside the project directory: {stored_abs}"
    )


def test_document_listing_pagination(client, auth_user_a, project_a):
    """
    Verify skip and limit query parameters correctly paginate the document list.
    """
    # Upload 5 documents
    for i in range(5):
        file = io.BytesIO(f"Pagination test document {i}".encode())
        res = client.post(
            f"/api/v1/projects/{project_a['id']}/documents/upload",
            headers=auth_user_a,
            files={"file": (f"page_{i}.txt", file, "text/plain")},
        )
        assert res.status_code == 201

    # Fetch all 5
    all_res = client.get(
        f"/api/v1/projects/{project_a['id']}/documents/?limit=10",
        headers=auth_user_a,
    )
    assert all_res.status_code == 200
    assert len(all_res.json()) == 5

    # First page: 3 items
    page1_res = client.get(
        f"/api/v1/projects/{project_a['id']}/documents/?skip=0&limit=3",
        headers=auth_user_a,
    )
    assert page1_res.status_code == 200
    assert len(page1_res.json()) == 3

    # Second page: remaining 2 items
    page2_res = client.get(
        f"/api/v1/projects/{project_a['id']}/documents/?skip=3&limit=3",
        headers=auth_user_a,
    )
    assert page2_res.status_code == 200
    assert len(page2_res.json()) == 2

    # Pages must not overlap
    page1_ids = {d["id"] for d in page1_res.json()}
    page2_ids = {d["id"] for d in page2_res.json()}
    assert page1_ids.isdisjoint(page2_ids), "Paginated pages must not share document IDs"

    # Skip beyond total — empty response
    empty_res = client.get(
        f"/api/v1/projects/{project_a['id']}/documents/?skip=100",
        headers=auth_user_a,
    )
    assert empty_res.status_code == 200
    assert empty_res.json() == []


# ===========================================================================
# Milestone 3 Ingestion Lifecycle, Normalization & Error Handling Tests
# ===========================================================================

def test_text_normalization_processor():
    """
    Directly tests the text normalization layer:
    - Line-ending unification (\r\n and \r -> \n)
    - Non-printable control character removal
    - Trailing whitespace stripping on individual lines
    - Collapsing excessive blank lines (3+ -> 2)
    - Preservation of markdown headers, bullet points, and paragraph boundaries.
    """
    from app.modules.documents.processors.normalizer import normalize_text

    raw = (
        "Heading 1   \r\n"
        "\r\n\r\n\r\n\r\n"  # 4 excessive blank lines
        "Paragraph 1 with control char \x00 and \x08.\r"
        "\n"
        "## Subheader   \n"
        "- Item A   \n"
        "- Item B   \n\n"
        "Final paragraph.   \n\n\n"
    )

    normalized = normalize_text(raw)

    assert "\r" not in normalized
    assert "\x00" not in normalized
    assert "\x08" not in normalized
    assert "\n\n\n" not in normalized  # Collapsed
    assert "Heading 1\n\nParagraph 1 with control char  and ." in normalized
    assert "## Subheader\n- Item A\n- Item B\n\nFinal paragraph." in normalized


def test_validation_rejects_empty_and_non_alphanumeric_content():
    """
    Verifies that validate_extracted_content properly identifies unusable content:
    - Completely empty string
    - Whitespace only
    - Non-alphanumeric punctuation/symbols only
    - Valid content with alphanumeric text.
    """
    from app.modules.documents.processors.normalizer import validate_extracted_content

    # Empty
    valid, reason = validate_extracted_content("")
    assert not valid
    assert "no extractable text" in reason

    # Whitespace only
    valid, reason = validate_extracted_content("   \n\t  ")
    assert not valid
    assert "no extractable text" in reason

    # Non-alphanumeric symbols only
    valid, reason = validate_extracted_content("--- *** === +++")
    assert not valid
    assert "no alphanumeric characters" in reason

    # Valid text
    valid, reason = validate_extracted_content("This is valid content 123.")
    assert valid
    assert reason is None


def test_upload_pdf_with_extractable_text_success(client, auth_user_a, project_a, monkeypatch):
    """
    Verifies successful PDF upload and text extraction with background task completion:
    - Status transitions from pending -> completed
    - Extracted text and page count are persisted in PostgreSQL.
    """
    from pypdf import PdfWriter
    from app.modules.documents.processors import pdf as pdf_module

    # Create minimal valid PDF bytes
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    pdf_buf = io.BytesIO()
    writer.write(pdf_buf)
    pdf_bytes = pdf_buf.getvalue()

    # Monkeypatch extract_pdf_content in pdf module to return known text for this test
    monkeypatch.setattr(
        pdf_module,
        "extract_pdf_content",
        lambda _bytes: ("Extracted research findings on quantum decoherence.", 1),
    )

    file = io.BytesIO(pdf_bytes)
    upload_res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("quantum_paper.pdf", file, "application/pdf")},
    )

    assert upload_res.status_code == 201
    doc_id = upload_res.json()["id"]
    assert upload_res.json()["status"] == "pending"

    # Background task ran in TestClient: fetch document detail
    detail_res = client.get(f"/api/v1/documents/{doc_id}", headers=auth_user_a)
    assert detail_res.status_code == 200
    data = detail_res.json()
    assert data["status"] == "completed"
    assert data["error_message"] is None
    assert data["page_count"] == 1
    assert "quantum decoherence" in data["extracted_text"]


def test_upload_pdf_without_extractable_text_fails_gracefully(client, auth_user_a, project_a):
    """
    Verifies that a valid PDF with no extractable text (e.g. blank page or scanned image):
    - Upload succeeds with 201 (pending)
    - Background task marks status = 'failed'
    - Meaningful error_message is recorded
    - Original file is preserved and downloadable.
    """
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    pdf_buf = io.BytesIO()
    writer.write(pdf_buf)
    pdf_bytes = pdf_buf.getvalue()

    file = io.BytesIO(pdf_bytes)
    upload_res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("blank_scanned.pdf", file, "application/pdf")},
    )

    assert upload_res.status_code == 201
    doc_id = upload_res.json()["id"]

    detail_res = client.get(f"/api/v1/documents/{doc_id}", headers=auth_user_a)
    assert detail_res.status_code == 200
    data = detail_res.json()
    assert data["status"] == "failed"
    assert "no extractable text" in data["error_message"].lower()

    # Original file is still downloadable
    download_res = client.get(f"/api/v1/documents/{doc_id}/download", headers=auth_user_a)
    assert download_res.status_code == 200
    assert download_res.content == pdf_bytes


def test_upload_corrupted_pdf_records_failure_and_preserves_file(client, auth_user_a, project_a):
    """
    Verifies that a file with a valid PDF signature but corrupted body:
    - Upload succeeds with 201 (pending)
    - Background task catches corruption, marks status = 'failed'
    - Error message is recorded without crashing the application
    - Original file is preserved on disk and downloadable.
    """
    corrupted_bytes = b"%PDF-1.4\nCorrupted binary junk that cannot be parsed by pypdf \x00\xff\xfe"
    file = io.BytesIO(corrupted_bytes)

    upload_res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("corrupted.pdf", file, "application/pdf")},
    )

    assert upload_res.status_code == 201
    doc_id = upload_res.json()["id"]

    detail_res = client.get(f"/api/v1/documents/{doc_id}", headers=auth_user_a)
    assert detail_res.status_code == 200
    data = detail_res.json()
    assert data["status"] == "failed"
    assert data["error_message"] is not None
    assert "corrupted" in data["error_message"].lower() or "invalid" in data["error_message"].lower()

    # Download works
    download_res = client.get(f"/api/v1/documents/{doc_id}/download", headers=auth_user_a)
    assert download_res.status_code == 200
    assert download_res.content == corrupted_bytes


def test_upload_empty_extractable_text_marks_failed(client, auth_user_a, project_a):
    """
    Verifies that uploading a text file containing only symbols/punctuation
    is marked as failed by background validation.
    """
    file_bytes = b"--- *** === +++ \n\n"
    file = io.BytesIO(file_bytes)

    upload_res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("punctuation_only.txt", file, "text/plain")},
    )

    assert upload_res.status_code == 201
    doc_id = upload_res.json()["id"]

    detail_res = client.get(f"/api/v1/documents/{doc_id}", headers=auth_user_a)
    assert detail_res.status_code == 200
    data = detail_res.json()
    assert data["status"] == "failed"
    assert "no alphanumeric characters" in data["error_message"]


def test_missing_physical_file_during_processing_fails_cleanly(client, auth_user_a, project_a, db_session):
    """
    Verifies that if the physical file disappears before background processing runs:
    - Status is marked failed with clear explanation
    - Does not raise unhandled exception.
    """
    from app.modules.documents.service import DocumentService
    from app.modules.documents.repository import DocumentRepository

    doc = DocumentRepository.create(
        db=db_session,
        project_id=project_a["id"],
        owner_id=project_a["owner_id"],
        filename="vanished.txt",
        file_type="text/plain",
        file_size=100,
        file_path="D:/nonexistent/path/vanished.txt",
        status="pending",
    )

    # Process task directly
    result = DocumentService.process_document_task(document_id=doc.id)
    assert result is not None
    assert result.status == "failed"
    assert "missing from storage" in result.error_message


def test_duplicate_processing_prevention(client, auth_user_a, project_a, db_session):
    """
    Verifies that atomic claim_for_processing prevents duplicate/concurrent execution.
    A document already in 'processing' or 'completed' cannot be claimed.
    """
    from app.modules.documents.repository import DocumentRepository

    doc = DocumentRepository.create(
        db=db_session,
        project_id=project_a["id"],
        owner_id=project_a["owner_id"],
        filename="atomic.txt",
        file_type="text/plain",
        file_size=50,
        file_path="/dummy/path.txt",
        status="pending",
    )

    # First claim succeeds
    first_claim = DocumentRepository.claim_for_processing(db_session, doc.id)
    assert first_claim is not None
    assert first_claim.status == "processing"
    assert first_claim.processing_attempts == 1

    # Second concurrent claim fails (returns None)
    second_claim = DocumentRepository.claim_for_processing(db_session, doc.id)
    assert second_claim is None


def test_retry_document_processing_lifecycle(client, auth_user_a, project_a, db_session):
    """
    Verifies that a failed document can be retried via POST /documents/{id}/retry:
    - Resets status to pending and triggers background worker
    - Increments processing attempts
    - Succeeds when file is valid.
    """
    # 1. Upload valid file
    file = io.BytesIO(b"Valid text content for retry test.")
    upload_res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("retry_test.txt", file, "text/plain")},
    )
    doc_id = upload_res.json()["id"]

    # 2. Simulate failure
    from app.modules.documents.repository import DocumentRepository
    DocumentRepository.update_processing_failure(
        db_session,
        doc_id,
        error_message="Temporary simulated glitch",
    )

    check_res = client.get(f"/api/v1/documents/{doc_id}", headers=auth_user_a)
    assert check_res.json()["status"] == "failed"

    # 3. Call retry endpoint
    retry_res = client.post(f"/api/v1/documents/{doc_id}/retry", headers=auth_user_a)
    assert retry_res.status_code == 200

    # Background task executes and completes
    final_res = client.get(f"/api/v1/documents/{doc_id}", headers=auth_user_a)
    assert final_res.status_code == 200
    data = final_res.json()
    assert data["status"] == "completed"
    assert data["error_message"] is None
    assert "Valid text content" in data["extracted_text"]


def test_retry_limit_enforced(client, auth_user_a, project_a, db_session):
    """
    Verifies that when processing_attempts reaches MAX_PROCESSING_RETRIES (3),
    further retries are rejected with 400 Bad Request.
    """
    from app.modules.documents.repository import DocumentRepository

    doc = DocumentRepository.create(
        db=db_session,
        project_id=project_a["id"],
        owner_id=project_a["owner_id"],
        filename="limit_test.txt",
        file_type="text/plain",
        file_size=50,
        file_path="/dummy/path.txt",
        status="failed",
        error_message="Repeated failure",
        processing_attempts=3,  # Max retries reached
    )

    res = client.post(f"/api/v1/documents/{doc.id}/retry", headers=auth_user_a)
    assert res.status_code == 400
    assert "maximum processing attempts" in res.json()["detail"].lower()


def test_retry_currently_processing_document_rejected(client, auth_user_a, project_a, db_session):
    """
    Verifies that attempting to retry a document currently in 'processing' status
    is rejected with 409 Conflict.
    """
    from app.modules.documents.repository import DocumentRepository

    doc = DocumentRepository.create(
        db=db_session,
        project_id=project_a["id"],
        owner_id=project_a["owner_id"],
        filename="processing_test.txt",
        file_type="text/plain",
        file_size=50,
        file_path="/dummy/path.txt",
        status="processing",
        processing_attempts=1,
    )

    res = client.post(f"/api/v1/documents/{doc.id}/retry", headers=auth_user_a)
    assert res.status_code == 409
    assert "currently being processed" in res.json()["detail"].lower()


def test_retry_other_users_document_forbidden(client, auth_user_b, project_a, db_session):
    """
    Verifies that User B cannot retry User A's document (returns 404).
    """
    from app.modules.documents.repository import DocumentRepository

    doc = DocumentRepository.create(
        db=db_session,
        project_id=project_a["id"],
        owner_id=project_a["owner_id"],
        filename="user_a_doc.txt",
        file_type="text/plain",
        file_size=50,
        file_path="/dummy/path.txt",
        status="failed",
        processing_attempts=1,
    )

    res = client.post(f"/api/v1/documents/{doc.id}/retry", headers=auth_user_b)
    assert res.status_code == 404


# ===========================================================================
# Extraction Module (Option 2 Refactoring) Tests
# ===========================================================================

def test_extraction_module_successful_txt():
    """
    Directly tests process_document_content on valid text bytes:
    - Verifies ExtractionResult instance returned
    - Verifies text normalization applied
    - Verifies metadata computed accurately
    - Verifies is_success is True.
    """
    from app.modules.documents.processors.extraction import (
        ExtractionResult,
        process_document_content,
    )

    raw_bytes = b"Machine learning literature review.\r\n\r\nKey finding: transformers scale well."
    result = process_document_content(raw_bytes, "notes.txt", "text/plain")

    assert isinstance(result, ExtractionResult)
    assert result.is_success is True
    assert result.error_message is None
    assert result.page_count == 1
    assert "Machine learning literature review.\n\nKey finding: transformers scale well." in result.text
    assert result.metadata.character_count == len(result.text)
    assert result.metadata.word_count == len(result.text.split())
    assert result.metadata.file_type == "text/plain"


def test_extraction_module_successful_markdown():
    """
    Directly tests process_document_content on markdown bytes:
    - Preserves markdown headers and lists
    - Verifies ExtractionResult attributes.
    """
    from app.modules.documents.processors.extraction import process_document_content

    md_bytes = b"# Quantum Computing\n\n- Qubit\n- Superposition\n\nDiscussion section."
    result = process_document_content(md_bytes, "quantum.md", "text/markdown")

    assert result.is_success is True
    assert result.error_message is None
    assert result.page_count == 1
    assert "# Quantum Computing" in result.text
    assert "- Qubit" in result.text


def test_extraction_module_successful_pdf(monkeypatch):
    """
    Directly tests process_document_content on PDF bytes:
    - Calls extract_pdf_content
    - Verifies page count and text populated.
    """
    from app.modules.documents.processors import pdf as pdf_module
    from app.modules.documents.processors.extraction import process_document_content

    monkeypatch.setattr(
        pdf_module,
        "extract_pdf_content",
        lambda _bytes: ("Extracted theoretical proof for theorem 1.", 4),
    )

    fake_pdf = b"%PDF-1.5 fake stream"
    result = process_document_content(fake_pdf, "theorem.pdf", "application/pdf")

    assert result.is_success is True
    assert result.error_message is None
    assert result.page_count == 4
    assert "theorem 1" in result.text


def test_extraction_module_unsupported_file_rejected():
    """
    Verifies that process_document_content rejects unsupported file formats
    rather than silently falling back to a text extractor.
    """
    from app.modules.documents.processors.extraction import process_document_content

    binary_bytes = b"\x7fELF\x02\x01\x01\x00"
    for filename in ["malicious.exe", "script.py", "archive.zip", "data.docx"]:
        result = process_document_content(binary_bytes, filename)
        assert result.is_success is False
        assert result.text == ""
        assert "unsupported file format" in result.error_message.lower()


def test_extraction_module_invalid_content_rejected():
    """
    Verifies that process_document_content rejects empty or non-alphanumeric text.
    """
    from app.modules.documents.processors.extraction import process_document_content

    # Whitespace only
    res_empty = process_document_content(b"   \r\n\t  \n  ", "empty.txt")
    assert res_empty.is_success is False
    assert "no extractable text" in res_empty.error_message.lower()

    # Symbols only
    res_symbols = process_document_content(b"=== --- *** +++", "symbols.txt")
    assert res_symbols.is_success is False
    assert "no alphanumeric characters" in res_symbols.error_message.lower()


def test_extraction_module_corrupted_pdf_failure():
    """
    Verifies that process_document_content handles corrupted PDF streams gracefully,
    returning is_success=False with a descriptive error message.
    """
    from app.modules.documents.processors.extraction import process_document_content

    corrupted_pdf = b"%PDF-1.4\nCorrupted binary garbage \xff\xfe\x00"
    result = process_document_content(corrupted_pdf, "corrupted.pdf")

    assert result.is_success is False
    assert result.text == ""
    assert result.error_message is not None
    assert "corrupted" in result.error_message.lower() or "invalid" in result.error_message.lower()


def test_extraction_result_backward_compatible_unpacking():
    """
    Verifies that ExtractionResult supports 2-element tuple unpacking:
    text, metadata = process_document_content(...)
    """
    from app.modules.documents.processors import process_document_content

    text_bytes = b"Unpacking backward compatibility test."
    text, metadata = process_document_content(text_bytes, "compat.txt")

    assert text == "Unpacking backward compatibility test."
    assert metadata.filename == "compat.txt"
    assert metadata.character_count == len(text)
