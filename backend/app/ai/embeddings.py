import logging
import os
import threading
from typing import Protocol

logger = logging.getLogger(__name__)


class EmbeddingService(Protocol):
    """Protocol defining the embedding service contract for dependency injection."""

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generates normalized dense embeddings for a list of text strings."""
        ...

    def embed_query(self, query: str) -> list[float]:
        """Generates a normalized dense embedding for a single query string."""
        ...


class BgeM3EmbeddingService:
    """
    Offline BGE-M3 embedding generator.
    Loads weights from local disk cache snapshot on CPU.
    Produces L2-normalized 1024-dimensional dense vectors with bounded concurrency.
    """

    def __init__(
        self,
        model_path: str,
        device: str = "cpu",
        max_concurrency: int = 1,
    ) -> None:
        self.model_path = model_path
        self.device = device
        self._model = None
        self._load_lock = threading.Lock()
        self._inference_semaphore = threading.Semaphore(max(1, max_concurrency))

    def _load_model(self):
        if self._model is None:
            with self._load_lock:
                if self._model is None:
                    if not os.path.isdir(self.model_path):
                        raise FileNotFoundError(
                            f"BGE-M3 local model directory not found at '{self.model_path}'. "
                            f"Remote downloads are strictly disabled."
                        )

                    logger.info(
                        "Loading local BGE-M3 model from %s on device=%s...",
                        self.model_path,
                        self.device,
                    )
                    from sentence_transformers import SentenceTransformer

                    self._model = SentenceTransformer(
                        self.model_path,
                        device=self.device,
                        local_files_only=True,
                    )
                    logger.info("BGE-M3 model successfully loaded into memory.")
        return self._model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """
        Embeds a list of texts into normalized 1024-dimensional float vectors.
        Uses a semaphore to bound concurrent CPU inference across threads.
        """
        if not texts:
            return []

        model = self._load_model()

        with self._inference_semaphore:
            embeddings = model.encode(
                texts,
                batch_size=16,
                normalize_embeddings=True,
                show_progress_bar=False,
                convert_to_numpy=True,
            )

        return embeddings.tolist()

    def embed_query(self, query: str) -> list[float]:
        """
        Embeds a single query string into a normalized 1024-dimensional vector.
        """
        results = self.embed_texts([query])
        if not results:
            raise RuntimeError("Embedding generation returned empty result for query.")
        return results[0]


# Injectable singleton accessor with thread-safe lazy loading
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

