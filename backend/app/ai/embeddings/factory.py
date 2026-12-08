import threading

from app.ai.embeddings.base import EmbeddingService
from app.ai.embeddings.bge_m3 import BgeM3EmbeddingService

_global_embedding_service: EmbeddingService | None = None
_service_lock = threading.Lock()


def get_embedding_service() -> EmbeddingService:
    """
    Returns the process-wide EmbeddingService singleton.
    Lazy-loads configuration and model on first invocation.
    """
    global _global_embedding_service
    if _global_embedding_service is None:
        with _service_lock:
            if _global_embedding_service is None:
                from app.core.config import settings

                _global_embedding_service = BgeM3EmbeddingService(
                    model_path=settings.BGE_M3_MODEL_PATH,
                    device=settings.EMBEDDING_DEVICE,
                    max_concurrency=settings.EMBEDDING_MAX_CONCURRENCY,
                )
    return _global_embedding_service


def set_embedding_service(service: EmbeddingService | None) -> None:
    """
    Overrides the global embedding service instance.
    Used by test fixtures to inject mocks or lightweight test doubles.
    """
    global _global_embedding_service
    with _service_lock:
        _global_embedding_service = service
