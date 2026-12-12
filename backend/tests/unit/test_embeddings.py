import math
from unittest.mock import MagicMock
import uuid
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.types import SafeVector
from app.db.base import Base
from app.ai.embeddings import CloudflareEmbeddingService, EmbeddingService, get_embedding_service, set_embedding_service
from app.modules.chunks.models import DocumentChunk
from app.modules.documents.models import Document
from app.modules.documents.service import DocumentService
from app.modules.projects.models import Project
from app.modules.users.models import User


class DummyMockEmbeddingService:
    """Deterministic test mock for embedding generation without loading model weights."""

    def __init__(self, dim: int = 1024, should_fail: bool = False):
        self.dim = dim
        self.should_fail = should_fail
        self.calls: list[list[str]] = []

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if self.should_fail:
            raise RuntimeError("Simulated embedding service failure")
        self.calls.append(texts)
        # Return deterministic normalized unit vector: [1.0] + [0.0]*1023
        return [[1.0] + [0.0] * (self.dim - 1) for _ in texts]

    def embed_query(self, query: str) -> list[float]:
        if self.should_fail:
            raise RuntimeError("Simulated embedding service failure")
        return [1.0] + [0.0] * (self.dim - 1)


# -----------------------------------------------------------------------------
# SafeVector Unit Tests
# -----------------------------------------------------------------------------


def test_safe_vector_valid_1024_dims():
    vector_type = SafeVector(1024)
    valid_vec = [float(i) for i in range(1024)]
    validated = vector_type._validate_vector(valid_vec)
    assert len(validated) == 1024
    assert validated[0] == 0.0
    assert validated[1023] == 1023.0


def test_safe_vector_rejects_bool():
    vector_type = SafeVector(1024)
    # Boolean at index 5
    invalid_vec = [1.0] * 1024
    invalid_vec[5] = True  # bool is a subclass of int in Python!
    with pytest.raises(ValueError, match="is a boolean"):
        vector_type._validate_vector(invalid_vec)

    invalid_vec[5] = False
    with pytest.raises(ValueError, match="is a boolean"):
        vector_type._validate_vector(invalid_vec)


def test_safe_vector_dimension_mismatch_rejected():
    vector_type = SafeVector(1024)
    with pytest.raises(ValueError, match="Vector dimension mismatch: expected 1024, got 1023"):
        vector_type._validate_vector([1.0] * 1023)

    with pytest.raises(ValueError, match="Vector dimension mismatch: expected 1024, got 1025"):
        vector_type._validate_vector([1.0] * 1025)


def test_safe_vector_rejects_nan_and_inf():
    vector_type = SafeVector(1024)

    nan_vec = [1.0] * 1024
    nan_vec[10] = float("nan")
    with pytest.raises(ValueError, match="is non-finite"):
        vector_type._validate_vector(nan_vec)

    inf_vec = [1.0] * 1024
    inf_vec[10] = float("inf")
    with pytest.raises(ValueError, match="is non-finite"):
        vector_type._validate_vector(inf_vec)

    neg_inf_vec = [1.0] * 1024
    neg_inf_vec[10] = float("-inf")
    with pytest.raises(ValueError, match="is non-finite"):
        vector_type._validate_vector(neg_inf_vec)


def test_safe_vector_rejects_non_numeric():
    vector_type = SafeVector(1024)
    str_vec = [1.0] * 1024
    str_vec[5] = "not_a_number"
    with pytest.raises(ValueError, match="invalid non-numeric type"):
        vector_type._validate_vector(str_vec)


def test_safe_vector_null_allowed():
    vector_type = SafeVector(1024)
    mock_dialect = MagicMock(spec=Dialect)
    mock_dialect.name = "sqlite"
    assert vector_type.process_bind_param(None, mock_dialect) is None
    assert vector_type.process_result_value(None, mock_dialect) is None


def test_safe_vector_unsupported_dialect_rejected():
    vector_type = SafeVector(1024)
    mock_dialect = MagicMock(spec=Dialect)
    mock_dialect.name = "mysql"
    with pytest.raises(NotImplementedError, match="SafeVector does not support database dialect 'mysql'"):
        vector_type.load_dialect_impl(mock_dialect)

    with pytest.raises(NotImplementedError, match="SafeVector does not support bind processing for dialect 'mysql'"):
        vector_type.process_bind_param([1.0] * 1024, mock_dialect)


def test_safe_vector_sqlite_round_trip():
    """
    Verifies that SafeVector correctly stores and retrieves 1024-dim float vectors
    in an in-memory SQLite database via JSON serialization without data loss.
    """
    engine = create_engine("sqlite:///:memory:", poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    SessionTest = sessionmaker(bind=engine)

    vec = [float(i * 0.001) for i in range(1024)]

    with SessionTest() as session:
        # Create prerequisite user, project, document
        user = User(email="vec_test@example.com", supabase_user_id=uuid.UUID("00000000-0000-0000-0000-000000000001"))
        session.add(user)
        session.flush()

        proj = Project(name="Vector Project", owner_id=user.id)
        session.add(proj)
        session.flush()

        doc = Document(project_id=proj.id, owner_id=user.id, filename="doc.txt", file_type="txt", file_size=10, file_path="/fake")
        session.add(doc)
        session.flush()
        doc_id = doc.id

        chunk = DocumentChunk(
            document_id=doc_id,
            chunk_index=0,
            content="Sample chunk content for vector storage",
            character_count=40,
            embedding=vec,
        )
        session.add(chunk)
        session.commit()

    with SessionTest() as session:
        loaded_chunk = session.scalar(select(DocumentChunk).where(DocumentChunk.document_id == doc_id))
        assert loaded_chunk is not None
        assert loaded_chunk.embedding is not None
        assert len(loaded_chunk.embedding) == 1024
        assert isinstance(loaded_chunk.embedding, list)
        assert isinstance(loaded_chunk.embedding[0], float)
        assert math.isclose(loaded_chunk.embedding[1], 0.001, rel_tol=1e-5)
        assert math.isclose(loaded_chunk.embedding[1023], 1.023, rel_tol=1e-5)


# -----------------------------------------------------------------------------
# Embedding Factory & Consolidation Policy Tests
# -----------------------------------------------------------------------------


def test_embedding_factory_allows_only_cloudflare(monkeypatch):
    from app.ai.exceptions import AIConfigurationError
    from app.core.config import ALLOWED_FREE_EMBEDDING_PROVIDERS, settings, validate_free_embedding_config

    assert ALLOWED_FREE_EMBEDDING_PROVIDERS == {"cloudflare"}

    for legacy_provider in ("local", "bge-m3", "openai", "mock"):
        with pytest.raises(ValueError):
            validate_free_embedding_config(
                provider=legacy_provider,
                model="@cf/qwen/qwen3-embedding-0.6b",
                allow_paid_models=False,
            )

        set_embedding_service(None)
        monkeypatch.setattr(settings, "EMBEDDING_PROVIDER", legacy_provider)
        with pytest.raises(AIConfigurationError):
            get_embedding_service()

    set_embedding_service(None)
    monkeypatch.setattr(settings, "EMBEDDING_PROVIDER", "cloudflare")
    monkeypatch.setattr(settings, "EMBEDDING_MODEL", "@cf/qwen/qwen3-embedding-0.6b")
    monkeypatch.setattr(settings, "EMBEDDING_DIMENSION", 1024)
    monkeypatch.setattr(settings, "CLOUDFLARE_ACCOUNT_ID", "acct-test")
    monkeypatch.setattr(settings, "CLOUDFLARE_API_TOKEN", "tok-test")
    resolved = get_embedding_service()
    assert isinstance(resolved, CloudflareEmbeddingService)
    assert resolved.model_name == "@cf/qwen/qwen3-embedding-0.6b"
    assert resolved.dimension == 1024
    set_embedding_service(None)


# -----------------------------------------------------------------------------
# Document Processing Integration with Embedding Service Injection
# -----------------------------------------------------------------------------


def test_document_processing_with_injected_embedding_service(db_session, tmp_path):
    # Setup test file
    test_file = tmp_path / "academic_paper.txt"
    test_content = (
        "Introduction to Quantum Computing.\n\n"
        "Quantum computing harnesses the phenomena of quantum mechanics.\n\n"
        "Superposition and entanglement are key principles.\n"
    )
    test_file.write_text(test_content, encoding="utf-8")

    user = User(email="author@example.com", supabase_user_id=uuid.UUID("00000000-0000-0000-0000-000000000002"))
    db_session.add(user)
    db_session.flush()

    proj = Project(name="Quantum Study", owner_id=user.id)
    db_session.add(proj)
    db_session.flush()

    doc = Document(
        project_id=proj.id,
        owner_id=user.id,
        filename="academic_paper.txt",
        file_type="txt",
        file_size=len(test_content.encode("utf-8")),
        file_path=str(test_file),
        status="pending",
    )
    db_session.add(doc)
    db_session.commit()

    mock_service = DummyMockEmbeddingService(dim=1024)

    # Execute processing task with explicitly injected mock service
    result_doc = DocumentService.process_document_task(
        document_id=doc.id,
        project_id=proj.id,
        embedding_service=mock_service,
    )

    assert result_doc is not None
    assert result_doc.status == "completed"
    assert len(mock_service.calls) == 1  # Verify embedding inference called exactly once

    # Verify chunks and embeddings were committed
    chunks = list(
        db_session.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == doc.id)
            .order_by(DocumentChunk.chunk_index.asc())
        ).all()
    )
    assert len(chunks) > 0
    for chunk in chunks:
        assert chunk.embedding is not None
        assert len(chunk.embedding) == 1024
        assert chunk.embedding[0] == 1.0
        assert chunk.embedding[1] == 0.0


def test_document_processing_embedding_failure_rolls_back(db_session, tmp_path):
    test_file = tmp_path / "failing_doc.txt"
    test_content = "This document will fail during embedding generation."
    test_file.write_text(test_content, encoding="utf-8")

    user = User(email="failing_author@example.com", supabase_user_id=uuid.UUID("00000000-0000-0000-0000-000000000003"))
    db_session.add(user)
    db_session.flush()

    proj = Project(name="Failing Project", owner_id=user.id)
    db_session.add(proj)
    db_session.flush()

    doc = Document(
        project_id=proj.id,
        owner_id=user.id,
        filename="failing_doc.txt",
        file_type="txt",
        file_size=len(test_content.encode("utf-8")),
        file_path=str(test_file),
        status="pending",
    )
    db_session.add(doc)
    db_session.commit()

    failing_service = DummyMockEmbeddingService(dim=1024, should_fail=True)

    result_doc = DocumentService.process_document_task(
        document_id=doc.id,
        project_id=proj.id,
        embedding_service=failing_service,
    )

    assert result_doc is not None
    assert result_doc.status == "failed"
    assert "Embedding generation failed" in (result_doc.error_message or "")

    # Verify zero chunks were persisted
    chunks = list(
        db_session.scalars(
            select(DocumentChunk).where(DocumentChunk.document_id == doc.id)
        ).all()
    )
    assert len(chunks) == 0


# -----------------------------------------------------------------------------
# Cloudflare Workers AI (@cf/qwen/qwen3-embedding-0.6b) & Free-Only Safeguards
# -----------------------------------------------------------------------------


def _make_fake_httpx_client_cls(handler):
    class _FakeHttpxClient:
        def __init__(self, *args, **kwargs):
            self.kwargs = kwargs

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def post(self, url, headers=None, json=None):
            return handler(url, headers, json)

    return _FakeHttpxClient


def _make_cf_response(status_code: int, body):
    from types import SimpleNamespace

    return SimpleNamespace(
        status_code=status_code,
        json=lambda: body,
    )


def test_cloudflare_embeddings_batch_order_dims_and_preprocessing(monkeypatch):
    from app.ai.embeddings import cloudflare as cf_mod
    from app.ai.embeddings.cloudflare import CloudflareEmbeddingService

    captured_calls = []

    def handler(url, headers, payload):
        captured_calls.append((url, headers, payload))
        texts = payload["text"]
        vectors = []
        for idx, _ in enumerate(texts):
            # Intentionally unnormalized magnitudes (3.0) to verify L2 unit normalization
            vec = [0.0] * 1024
            vec[idx % 1024] = 3.0
            vectors.append(vec)
        return _make_cf_response(
            200,
            {"success": True, "result": {"shape": [len(texts), 1024], "data": vectors}, "errors": []},
        )

    monkeypatch.setattr(cf_mod.httpx, "Client", _make_fake_httpx_client_cls(handler))
    service = CloudflareEmbeddingService(
        account_id="acct-123",
        api_token="cf-token-xyz",
        batch_size=2,
        sleep_fn=lambda _s: None,
    )

    assert service.embed_texts([]) == []
    assert len(captured_calls) == 0

    vectors = service.embed_texts(["  first chunk\x00 ", "second chunk", "third chunk"])
    assert len(captured_calls) == 2
    assert captured_calls[0][2] == {"text": ["first chunk", "second chunk"]}
    assert captured_calls[1][2] == {"text": ["third chunk"]}
    assert captured_calls[0][1]["Authorization"] == "Bearer cf-token-xyz"
    assert len(vectors) == 3
    for i, vec in enumerate(vectors):
        assert len(vec) == 1024
        norm = math.sqrt(sum(v * v for v in vec))
        assert math.isclose(norm, 1.0, abs_tol=1e-6)
        assert math.isclose(vec[i % 2], 1.0, abs_tol=1e-6)

    q_vec = service.embed_query("  ﬁnding query string  ")
    assert len(q_vec) == 1024
    assert captured_calls[-1][2] == {"text": ["finding query string"]}


def test_cloudflare_embeddings_error_classification_and_bounded_retries(monkeypatch):
    import httpx
    from app.ai.embeddings import cloudflare as cf_mod
    from app.ai.embeddings.cloudflare import CloudflareEmbeddingService
    from app.ai.exceptions import (
        AIAuthenticationError,
        AIInvalidResponseError,
        AIProviderTimeoutError,
        AIQuotaExhaustedError,
        AIRateLimitError,
    )

    service = CloudflareEmbeddingService(
        account_id="acct-123",
        api_token="cf-token-xyz",
        max_retries=2,
        sleep_fn=lambda _s: None,
    )

    # 1. Authentication failure (no retries)
    auth_calls = 0

    def auth_handler(_u, _h, _j):
        nonlocal auth_calls
        auth_calls += 1
        return _make_cf_response(401, {"success": False, "errors": [{"code": 10000, "message": "Invalid token"}]})

    monkeypatch.setattr(cf_mod.httpx, "Client", _make_fake_httpx_client_cls(auth_handler))
    with pytest.raises(AIAuthenticationError):
        service.embed_texts(["alpha"])
    assert auth_calls == 1

    # 2. Daily neuron quota exhaustion (no retries, no fallback)
    quota_calls = 0

    def quota_handler(_u, _h, _j):
        nonlocal quota_calls
        quota_calls += 1
        return _make_cf_response(
            400,
            {"success": False, "errors": [{"code": 4006, "message": "Daily free allocation of 10000 neurons exceeded"}]},
        )

    monkeypatch.setattr(cf_mod.httpx, "Client", _make_fake_httpx_client_cls(quota_handler))
    with pytest.raises(AIQuotaExhaustedError):
        service.embed_texts(["alpha"])
    assert quota_calls == 1

    # 3. Rate limit retries cleanly bounded (1 + max_retries = 3 attempts)
    rl_calls = 0

    def rl_handler(_u, _h, _j):
        nonlocal rl_calls
        rl_calls += 1
        return _make_cf_response(429, {"success": False, "errors": [{"message": "Too many requests"}]})

    monkeypatch.setattr(cf_mod.httpx, "Client", _make_fake_httpx_client_cls(rl_handler))
    with pytest.raises(AIRateLimitError):
        service.embed_texts(["alpha"])
    assert rl_calls == 3

    # 4. Timeout bounded retries
    to_calls = 0

    def to_handler(_u, _h, _j):
        nonlocal to_calls
        to_calls += 1
        raise httpx.ReadTimeout("timed out")

    monkeypatch.setattr(cf_mod.httpx, "Client", _make_fake_httpx_client_cls(to_handler))
    with pytest.raises(AIProviderTimeoutError):
        service.embed_texts(["alpha"])
    assert to_calls == 3

    # 5. Invalid dimension / non-finite / bool / malformed payload
    bad_payloads = [
        {"success": False, "errors": [{"message": "Internal failure"}]},
        {"success": True, "result": {"data": [[1.0] * 10]}},
        {"success": True, "result": {"data": [[True] + [0.0] * 1023]}},
        {"success": True, "result": {"data": [[float("nan")] + [0.0] * 1023]}},
        {"success": True, "result": {"data": [[0.0] * 1024]}},
        {"success": True, "result": {"data": [[1.0] * 1024, [1.0] * 1024]}},
    ]
    for bad in bad_payloads:
        monkeypatch.setattr(
            cf_mod.httpx,
            "Client",
            _make_fake_httpx_client_cls(lambda _u, _h, _j, b=bad: _make_cf_response(200, b)),
        )
        with pytest.raises(AIInvalidResponseError):
            service.embed_texts(["alpha"])


def test_cloudflare_free_only_safeguards():
    from app.ai.embeddings.cloudflare import CloudflareEmbeddingService
    from app.ai.exceptions import AIConfigurationError, PaidModelDisallowedError
    from app.core.config import validate_free_embedding_config

    with pytest.raises(PaidModelDisallowedError):
        CloudflareEmbeddingService(
            account_id="acct",
            api_token="tok",
            model_name="text-embedding-3-small",
            allow_paid_models=False,
        )

    with pytest.raises(PaidModelDisallowedError):
        CloudflareEmbeddingService(
            account_id="acct",
            api_token="tok",
            allow_paid_models=True,
        )

    with pytest.raises(AIConfigurationError):
        CloudflareEmbeddingService(account_id="", api_token="")

    with pytest.raises(ValueError):
        validate_free_embedding_config(
            provider="openai",
            model="text-embedding-3-small",
            allow_paid_models=False,
        )


def test_chunk_service_requires_embedding_model_when_embeddings_given(db_session):
    from app.modules.chunks.chunkers.recursive import ChunkData
    from app.modules.chunks.service import ChunkService

    with pytest.raises(ValueError, match="embedding_model"):
        ChunkService.persist_chunks_for_document(
            db_session,
            document_id=1,
            chunk_data_list=[
                ChunkData(
                    chunk_index=0,
                    content="Sample text",
                    character_count=11,
                    start_char_idx=0,
                    end_char_idx=11,
                    metadata={},
                    page_number=1,
                ),
            ],
            embeddings=[[1.0] + [0.0] * 1023],
            embedding_model=None,
        )


