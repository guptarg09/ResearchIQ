import math
import uuid
import pytest
from sqlalchemy import select

from app.ai.embeddings import EmbeddingService
from app.ai.exceptions import AIQuotaExhaustedError
from app.core.config import settings
from app.modules.chunks.models import DocumentChunk
from app.modules.documents.models import Document
from app.modules.projects.models import Project
from app.modules.search.service import SearchService
from app.modules.users.models import User


class MockSearchEmbeddingService:
    """
    Deterministic mock embedding service for search tests.
    Produces predictable unit vectors aligned with specific test keywords.
    """

    def __init__(self, should_fail: bool = False):
        self.should_fail = should_fail

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if self.should_fail:
            raise RuntimeError("Simulated embedding inference failure")
        return [self._vector_for_text(t) for t in texts]

    def embed_query(self, query: str) -> list[float]:
        if self.should_fail:
            raise RuntimeError("Simulated embedding query failure")
        return self._vector_for_text(query)

    def _vector_for_text(self, text: str) -> list[float]:
        vec = [0.0] * 1024
        lower = text.lower()
        if "quantum" in lower:
            vec[0] = 1.0  # Axis 0 for quantum
        elif "neural" in lower or "deep" in lower:
            vec[1] = 1.0  # Axis 1 for deep learning
        elif "biology" in lower:
            vec[2] = 1.0  # Axis 2 for biology
        else:
            vec[1023] = 1.0  # Default axis
        return vec


@pytest.fixture
def auth_headers(client, monkeypatch):
    """Generates two distinct authenticated user headers for tenant isolation testing."""
    user_a_uuid = uuid.UUID("a1111111-1111-4000-8000-111111111111")
    user_b_uuid = uuid.UUID("b2222222-2222-4000-8000-222222222222")

    from app.core.security import AuthenticatedUser

    def mock_verify_token(token: str) -> AuthenticatedUser:
        if token == "token_a":
            return AuthenticatedUser(id=user_a_uuid, email="user_a@example.com")
        elif token == "token_b":
            return AuthenticatedUser(id=user_b_uuid, email="user_b@example.com")
        from fastapi import HTTPException
        raise HTTPException(status_code=401, detail="Invalid token")

    monkeypatch.setattr("app.api.dependencies.verify_access_token", mock_verify_token)

    return {
        "user_a": {"Authorization": "Bearer token_a"},
        "user_b": {"Authorization": "Bearer token_b"},
    }


def test_search_requires_authentication(client):
    res = client.post("/api/v1/projects/1/search", json={"query": "quantum computing"})
    assert res.status_code == 401


def test_search_project_ownership_isolation(client, auth_headers):
    # User A creates a project
    create_res = client.post(
        "/api/v1/projects/",
        json={"name": "User A Private Study"},
        headers=auth_headers["user_a"],
    )
    assert create_res.status_code == 201
    proj_id = create_res.json()["id"]

    # User B attempts to search User A's project -> must receive 404 (never 403)
    search_res = client.post(
        f"/api/v1/projects/{proj_id}/search",
        json={"query": "quantum"},
        headers=auth_headers["user_b"],
    )
    assert search_res.status_code == 404
    assert search_res.json()["detail"] == "Project not found"

    # Search nonexistent project -> 404
    res_nonexistent = client.post(
        "/api/v1/projects/999999/search",
        json={"query": "quantum"},
        headers=auth_headers["user_a"],
    )
    assert res_nonexistent.status_code == 404


def test_search_empty_and_whitespace_query_rejected(client, auth_headers):
    create_res = client.post(
        "/api/v1/projects/",
        json={"name": "Validation Project"},
        headers=auth_headers["user_a"],
    )
    proj_id = create_res.json()["id"]

    # Empty string
    res_empty = client.post(
        f"/api/v1/projects/{proj_id}/search",
        json={"query": ""},
        headers=auth_headers["user_a"],
    )
    assert res_empty.status_code == 422

    # Whitespace only
    res_spaces = client.post(
        f"/api/v1/projects/{proj_id}/search",
        json={"query": "   \t\n   "},
        headers=auth_headers["user_a"],
    )
    assert res_spaces.status_code == 422


def test_search_result_limits_rejected(client, auth_headers):
    create_res = client.post(
        "/api/v1/projects/",
        json={"name": "Limits Project"},
        headers=auth_headers["user_a"],
    )
    proj_id = create_res.json()["id"]

    # limit < 1
    res_zero = client.post(
        f"/api/v1/projects/{proj_id}/search",
        json={"query": "valid query", "limit": 0},
        headers=auth_headers["user_a"],
    )
    assert res_zero.status_code == 422

    # limit > 50
    res_overflow = client.post(
        f"/api/v1/projects/{proj_id}/search",
        json={"query": "valid query", "limit": 51},
        headers=auth_headers["user_a"],
    )
    assert res_overflow.status_code == 422


def test_search_empty_project_returns_zero_results(client, auth_headers, monkeypatch):
    monkeypatch.setattr("app.modules.search.service.get_embedding_service", lambda: MockSearchEmbeddingService())

    create_res = client.post(
        "/api/v1/projects/",
        json={"name": "Empty Project"},
        headers=auth_headers["user_a"],
    )
    proj_id = create_res.json()["id"]

    search_res = client.post(
        f"/api/v1/projects/{proj_id}/search",
        json={"query": "quantum entanglement", "limit": 10},
        headers=auth_headers["user_a"],
    )
    assert search_res.status_code == 200
    data = search_res.json()
    assert data["query"] == "quantum entanglement"
    assert data["project_id"] == proj_id
    assert data["total_results"] == 0
    assert data["results"] == []


def test_search_filters_and_ranking_with_citation_metadata(client, auth_headers, db_session, monkeypatch):
    mock_service = MockSearchEmbeddingService()
    monkeypatch.setattr("app.modules.search.service.get_embedding_service", lambda: mock_service)

    # 1. Setup user & project
    create_res = client.post(
        "/api/v1/projects/",
        json={"name": "Literature Repository"},
        headers=auth_headers["user_a"],
    )
    proj_id = create_res.json()["id"]

    # Retrieve local DB user
    user_a = db_session.scalar(select(User).where(User.email == "user_a@example.com"))
    assert user_a is not None

    # 2. Document A: completed with chunks & embeddings
    doc_completed = Document(
        project_id=proj_id,
        owner_id=user_a.id,
        filename="quantum_physics.pdf",
        file_type="pdf",
        file_size=1024,
        file_path="/storage/test/quantum.pdf",
        status="completed",
    )
    db_session.add(doc_completed)
    db_session.flush()

    chunk_quantum = DocumentChunk(
        document_id=doc_completed.id,
        chunk_index=0,
        content="Quantum processors manipulate qubits in superposition.",
        character_count=52,
        chunk_metadata={"start_char_idx": 0, "end_char_idx": 52},
        embedding=mock_service._vector_for_text("quantum"),
        embedding_model=settings.EMBEDDING_MODEL,
    )
    chunk_neural = DocumentChunk(
        document_id=doc_completed.id,
        chunk_index=1,
        content="Neural networks optimize loss functions using gradient descent.",
        character_count=64,
        chunk_metadata={"start_char_idx": 53, "end_char_idx": 117},
        embedding=mock_service._vector_for_text("neural"),
        embedding_model=settings.EMBEDDING_MODEL,
    )
    # Chunk with no embedding -> must be omitted
    chunk_unembedded = DocumentChunk(
        document_id=doc_completed.id,
        chunk_index=2,
        content="Unembedded text content should never be returned.",
        character_count=49,
        chunk_metadata={"start_char_idx": 118, "end_char_idx": 167},
        embedding=None,
    )
    db_session.add_all([chunk_quantum, chunk_neural, chunk_unembedded])

    # 3. Document B: status='pending' -> must be omitted even if chunks exist
    doc_pending = Document(
        project_id=proj_id,
        owner_id=user_a.id,
        filename="pending_paper.txt",
        file_type="txt",
        file_size=500,
        file_path="/storage/test/pending.txt",
        status="pending",
    )
    db_session.add(doc_pending)
    db_session.flush()

    chunk_pending_doc = DocumentChunk(
        document_id=doc_pending.id,
        chunk_index=0,
        content="Quantum notes in an uncompleted document.",
        character_count=41,
        embedding=mock_service._vector_for_text("quantum"),
    )
    db_session.add(chunk_pending_doc)

    # 4. Document C: status='failed' -> must be omitted
    doc_failed = Document(
        project_id=proj_id,
        owner_id=user_a.id,
        filename="failed_paper.txt",
        file_type="txt",
        file_size=500,
        file_path="/storage/test/failed.txt",
        status="failed",
    )
    db_session.add(doc_failed)
    db_session.flush()

    chunk_failed_doc = DocumentChunk(
        document_id=doc_failed.id,
        chunk_index=0,
        content="Quantum notes in a failed document.",
        character_count=35,
        embedding=mock_service._vector_for_text("quantum"),
    )
    db_session.add(chunk_failed_doc)
    db_session.commit()

    # 5. Search for "quantum"
    search_res = client.post(
        f"/api/v1/projects/{proj_id}/search",
        json={"query": "quantum computing", "limit": 10},
        headers=auth_headers["user_a"],
    )
    assert search_res.status_code == 200
    data = search_res.json()

    # Only completed doc's embedded chunks returned (2 chunks: quantum and neural)
    assert data["total_results"] == 2
    assert len(data["results"]) == 2

    top_chunk = data["results"][0]
    # Exact quantum chunk ranked #1 with similarity_score == 1.0
    assert top_chunk["chunk_id"] == chunk_quantum.id
    assert top_chunk["document_filename"] == "quantum_physics.pdf"
    assert top_chunk["document_id"] == doc_completed.id
    assert top_chunk["chunk_index"] == 0
    assert top_chunk["content"] == "Quantum processors manipulate qubits in superposition."
    assert top_chunk["chunk_metadata"] == {"start_char_idx": 0, "end_char_idx": 52}
    assert math.isclose(top_chunk["similarity_score"], 1.0, rel_tol=1e-5)

    # Verify no embedding vector was leaked in response
    assert "embedding" not in top_chunk


def test_search_deterministic_tie_breaking(client, auth_headers, db_session, monkeypatch):
    mock_service = MockSearchEmbeddingService()
    monkeypatch.setattr("app.modules.search.service.get_embedding_service", lambda: mock_service)

    create_res = client.post(
        "/api/v1/projects/",
        json={"name": "Tie Breaking Project"},
        headers=auth_headers["user_a"],
    )
    proj_id = create_res.json()["id"]

    user_a = db_session.scalar(select(User).where(User.email == "user_a@example.com"))

    doc = Document(
        project_id=proj_id,
        owner_id=user_a.id,
        filename="tie_doc.txt",
        file_type="txt",
        file_size=200,
        file_path="/storage/test/tie.txt",
        status="completed",
    )
    db_session.add(doc)
    db_session.flush()

    # Two chunks with identical vector (same similarity distance)
    identical_vec = mock_service._vector_for_text("quantum")

    chunk_first = DocumentChunk(
        document_id=doc.id,
        chunk_index=0,
        content="First chunk with identical vector",
        character_count=33,
        embedding=identical_vec,
        embedding_model=settings.EMBEDDING_MODEL,
    )
    chunk_second = DocumentChunk(
        document_id=doc.id,
        chunk_index=1,
        content="Second chunk with identical vector",
        character_count=34,
        embedding=identical_vec,
        embedding_model=settings.EMBEDDING_MODEL,
    )
    db_session.add_all([chunk_first, chunk_second])
    db_session.commit()

    search_res = client.post(
        f"/api/v1/projects/{proj_id}/search",
        json={"query": "quantum", "limit": 10},
        headers=auth_headers["user_a"],
    )
    assert search_res.status_code == 200
    results = search_res.json()["results"]
    assert len(results) == 2
    # Deterministic tie-breaking on chunk_id ASC
    assert results[0]["chunk_id"] < results[1]["chunk_id"]
    assert results[0]["chunk_id"] == chunk_first.id
    assert results[1]["chunk_id"] == chunk_second.id


def test_search_query_embedding_failure_returns_500(client, auth_headers, monkeypatch):
    failing_service = MockSearchEmbeddingService(should_fail=True)
    monkeypatch.setattr("app.modules.search.service.get_embedding_service", lambda: failing_service)

    create_res = client.post(
        "/api/v1/projects/",
        json={"name": "Failing Service Project"},
        headers=auth_headers["user_a"],
    )
    proj_id = create_res.json()["id"]

    search_res = client.post(
        f"/api/v1/projects/{proj_id}/search",
        json={"query": "test query"},
        headers=auth_headers["user_a"],
    )
    assert search_res.status_code == 500
    assert "Query embedding generation failed" in search_res.json()["detail"]


def test_search_repository_score_equivalence_and_validation(db_session):
    from app.modules.search.repository import SearchRepository

    user = User(email="math_test@example.com", supabase_user_id=uuid.UUID("a3333333-3333-4000-8000-333333333333"))
    db_session.add(user)
    db_session.flush()

    proj = Project(name="Math Study", owner_id=user.id)
    db_session.add(proj)
    db_session.flush()

    doc = Document(
        project_id=proj.id,
        owner_id=user.id,
        filename="geometry.txt",
        file_type="txt",
        file_size=100,
        file_path="/fake/geometry.txt",
        status="completed",
    )
    db_session.add(doc)
    db_session.flush()

    # Vector 1: identical to query ([1.0] + [0.0]*1023) -> similarity = 1.0
    vec_identical = [1.0] + [0.0] * 1023
    # Vector 2: orthogonal to query ([0.0, 1.0] + [0.0]*1022) -> similarity = 0.0
    vec_orthogonal = [0.0, 1.0] + [0.0] * 1022

    chunk_identical = DocumentChunk(
        document_id=doc.id,
        chunk_index=0,
        content="Identical content",
        character_count=17,
        embedding=vec_identical,
    )
    chunk_orthogonal = DocumentChunk(
        document_id=doc.id,
        chunk_index=1,
        content="Orthogonal content",
        character_count=18,
        embedding=vec_orthogonal,
    )
    db_session.add_all([chunk_identical, chunk_orthogonal])
    db_session.commit()

    query_vec = [1.0] + [0.0] * 1023
    results = SearchRepository.search_chunks(
        db_session,
        project_id=proj.id,
        query_vector=query_vec,
        limit=10,
    )

    assert len(results) == 2
    assert results[0]["chunk_id"] == chunk_identical.id
    assert math.isclose(results[0]["similarity_score"], 1.0, abs_tol=1e-5)

    assert results[1]["chunk_id"] == chunk_orthogonal.id
    assert math.isclose(results[1]["similarity_score"], 0.0, abs_tol=1e-5)

    # Validate that invalid query dimensions raise ValueError
    with pytest.raises(ValueError, match="Query vector dimension mismatch"):
        SearchRepository.search_chunks(db_session, project_id=proj.id, query_vector=[1.0] * 50, limit=10)


def test_search_returns_chunk_page_number(client, auth_headers, db_session, monkeypatch):
    """Search repository and HTTP endpoint include chunk page_number in results."""
    from app.modules.documents.models import Document
    from app.modules.search import service as search_service_module
    from app.modules.search.repository import SearchRepository

    proj_res = client.post(
        "/api/v1/projects/",
        json={"name": "Search Page Number Project"},
        headers=auth_headers["user_a"],
    )
    assert proj_res.status_code == 201
    project_payload = proj_res.json()
    project_id = project_payload["id"]

    doc = Document(
        project_id=project_id,
        owner_id=project_payload["owner_id"],
        filename="paged_paper.pdf",
        file_path="/tmp/paged_paper.pdf",
        file_type="application/pdf",
        file_size=1024,
        status="completed",
    )
    db_session.add(doc)
    db_session.flush()

    vec = [1.0] + [0.0] * 1023
    chunk = DocumentChunk(
        document_id=doc.id,
        chunk_index=0,
        page_number=4,
        content="Results on page four demonstrate strong retrieval accuracy.",
        character_count=58,
        embedding=vec,
        embedding_model=settings.EMBEDDING_MODEL,
    )
    db_session.add(chunk)
    db_session.commit()

    repo_results = SearchRepository.search_chunks(
        db_session,
        project_id=project_id,
        query_vector=vec,
        limit=5,
    )
    assert len(repo_results) == 1
    assert repo_results[0]["page_number"] == 4

    class FakeEmbeddingService:
        def embed_query(self, _query: str) -> list[float]:
            return vec

    monkeypatch.setattr(search_service_module, "get_embedding_service", lambda: FakeEmbeddingService())
    response = client.post(
        f"/api/v1/projects/{project_id}/search",
        json={"query": "retrieval accuracy", "limit": 5},
        headers=auth_headers["user_a"],
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["total_results"] == 1
    assert payload["results"][0]["page_number"] == 4


def test_search_excludes_chunks_from_different_embedding_model(client, auth_headers, db_session, monkeypatch):
    """Search never mixes vectors generated by BAAI/bge-m3 with @cf/qwen/qwen3-embedding-0.6b."""
    from app.modules.search import service as search_service_module

    proj_payload = client.post(
        "/api/v1/projects/",
        json={"name": "Model Isolation Project"},
        headers=auth_headers["user_a"],
    ).json()

    doc = Document(
        project_id=proj_payload["id"],
        owner_id=proj_payload["owner_id"],
        filename="mixed_models.pdf",
        file_path="/tmp/mixed_models.pdf",
        file_type="application/pdf",
        file_size=1024,
        status="completed",
    )
    db_session.add(doc)
    db_session.flush()

    vec = [1.0] + [0.0] * 1023
    legacy_chunk = DocumentChunk(
        document_id=doc.id,
        chunk_index=0,
        page_number=1,
        content="Legacy BGE-M3 embedding vector that must be excluded.",
        character_count=53,
        embedding=vec,
        embedding_model="BAAI/bge-m3",
    )
    current_chunk = DocumentChunk(
        document_id=doc.id,
        chunk_index=1,
        page_number=2,
        content="Cloudflare Qwen3 embedding vector that must match.",
        character_count=50,
        embedding=vec,
        embedding_model="@cf/qwen/qwen3-embedding-0.6b",
    )
    db_session.add_all([legacy_chunk, current_chunk])
    db_session.commit()

    class QwenEmbeddingStub:
        model_name = "@cf/qwen/qwen3-embedding-0.6b"

        def embed_query(self, _query: str) -> list[float]:
            return vec

    monkeypatch.setattr(search_service_module, "get_embedding_service", lambda: QwenEmbeddingStub())
    res = client.post(
        f"/api/v1/projects/{proj_payload['id']}/search",
        json={"query": "matching vector", "limit": 10},
        headers=auth_headers["user_a"],
    )
    assert res.status_code == 200
    data = res.json()
    assert data["total_results"] == 1
    assert data["results"][0]["chunk_id"] == current_chunk.id


def test_search_quota_exhaustion_returns_429(client, auth_headers, monkeypatch):
    from app.modules.search import service as search_service_module

    proj_id = client.post(
        "/api/v1/projects/",
        json={"name": "Quota Search Project"},
        headers=auth_headers["user_a"],
    ).json()["id"]

    class QuotaExhaustedStub:
        model_name = "@cf/qwen/qwen3-embedding-0.6b"

        def embed_query(self, _query: str) -> list[float]:
            raise AIQuotaExhaustedError("Daily neuron cap reached", provider="cloudflare")

    monkeypatch.setattr(search_service_module, "get_embedding_service", lambda: QuotaExhaustedStub())
    res = client.post(
        f"/api/v1/projects/{proj_id}/search",
        json={"query": "quantum"},
        headers=auth_headers["user_a"],
    )
    assert res.status_code == 429
    assert "no paid fallback" in res.json()["detail"].lower()


