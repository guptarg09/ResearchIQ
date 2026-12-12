import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_db
from app.db.base import Base
from app.main import app
# Import models to ensure all tables are registered with Base.metadata
from app.modules.users.models import User  # noqa: F401
from app.modules.projects.models import Project  # noqa: F401
from app.modules.documents.models import Document  # noqa: F401
from app.modules.chunks.models import DocumentChunk  # noqa: F401
from app.modules.conversations.models import Conversation, ConversationMessage  # noqa: F401


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    try:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    except Exception:
        pass


@pytest.fixture(scope="function")
def db_session(monkeypatch):
    """
    Creates an isolated in-memory SQLite database session for each test.
    Guarantees no interaction with the development or production database.
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    # Ensure background worker tasks use the isolated test database
    import app.modules.documents.service as doc_service
    import app.db.session as app_db_session
    monkeypatch.setattr(doc_service, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(app_db_session, "SessionLocal", TestingSessionLocal)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """
    FastAPI TestClient with the database session overridden to the isolated in-memory DB.
    """
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def mock_supabase_user():
    """
    Returns a standard mock Supabase user object with a valid UUID.
    """
    user_id = uuid.UUID("a1b2c3d4-0000-4000-8000-000000000001")
    return SimpleNamespace(
        id=user_id,
        email="researcher@example.com",
    )


@pytest.fixture(autouse=True)
def isolate_storage(tmp_path, monkeypatch):
    """
    Redirects DocumentService storage paths to a temporary pytest directory.
    Guarantees that test uploads do not pollute backend/storage/documents.
    """
    from app.modules.documents import service as doc_service_module
    from app.modules.documents.service import DocumentService

    temp_storage = tmp_path / "storage" / "documents"
    temp_storage.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(doc_service_module, "STORAGE_DIR", temp_storage)

    def mock_get_storage_path(cls, project_id: int):
        target_dir = temp_storage / str(project_id)
        target_dir.mkdir(parents=True, exist_ok=True)
        return target_dir

    monkeypatch.setattr(DocumentService, "get_storage_path", classmethod(mock_get_storage_path))
    yield temp_storage


@pytest.fixture(autouse=True)
def isolate_ai_providers():
    """
    Injects fast offline test doubles for embeddings and LLM clients so ordinary test runs
    never consume real Cloudflare Workers AI or OpenRouter free-tier API quotas.
    Tests validating real cloud adapters override these singletons or instantiate directly.
    """
    from app.ai.embeddings import set_embedding_service
    from app.ai.llm import LocalExtractiveLLMClient, set_llm_client
    from app.core.config import settings

    class _TestMockEmbeddingService:
        model_name = settings.EMBEDDING_MODEL

        def embed_texts(self, texts: list[str]) -> list[list[float]]:
            if not texts:
                return []
            return [[1.0] + [0.0] * (settings.EMBEDDING_DIMENSION - 1) for _ in texts]

        def embed_query(self, query: str) -> list[float]:
            return [1.0] + [0.0] * (settings.EMBEDDING_DIMENSION - 1)

    set_embedding_service(_TestMockEmbeddingService())
    set_llm_client(LocalExtractiveLLMClient())
    try:
        yield
    finally:
        set_embedding_service(None)
        set_llm_client(None)


