import math
from unittest.mock import MagicMock
import uuid
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.types import SafeVector
from app.db.base import Base
from app.ai.embeddings import BgeM3EmbeddingService, EmbeddingService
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
# Offline Embedding Service Tests
# -----------------------------------------------------------------------------


def test_offline_model_loading_missing_path_fails():
    service = BgeM3EmbeddingService(model_path="C:\\NonExistent\\Model\\Path\\12345", device="cpu")
    with pytest.raises(FileNotFoundError, match="BGE-M3 local model directory not found"):
        service._load_model()


def test_embedding_service_bounded_concurrency():
    service = BgeM3EmbeddingService(model_path="fake_path", device="cpu", max_concurrency=2)
    assert service._inference_semaphore._value == 2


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

