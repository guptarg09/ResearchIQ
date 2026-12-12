import threading

from app.ai.embeddings.base import EmbeddingService
from app.ai.embeddings.cloudflare import CloudflareEmbeddingService
from app.ai.exceptions import AIConfigurationError, PaidModelDisallowedError

_global_embedding_service: EmbeddingService | None = None
_service_lock = threading.Lock()


def get_embedding_service() -> EmbeddingService:
    """
    Returns the process-wide EmbeddingService singleton configured in core.config.settings.
    Enforces strict free-only provider selection with zero paid fallback.
    """
    global _global_embedding_service
    if _global_embedding_service is None:
        with _service_lock:
            if _global_embedding_service is None:
                from app.core.config import settings

                if settings.ALLOW_PAID_MODELS:
                    raise PaidModelDisallowedError(
                        "ALLOW_PAID_MODELS must remain false; paid embedding models are prohibited.",
                        provider="embedding",
                    )

                provider = (settings.EMBEDDING_PROVIDER or "").strip().lower()
                if provider == "cloudflare":
                    _global_embedding_service = CloudflareEmbeddingService(
                        account_id=settings.CLOUDFLARE_ACCOUNT_ID,
                        api_token=settings.CLOUDFLARE_API_TOKEN,
                        model_name=settings.EMBEDDING_MODEL,
                        dimension=settings.EMBEDDING_DIMENSION,
                        batch_size=settings.EMBEDDING_BATCH_SIZE,
                        timeout_seconds=settings.EMBEDDING_TIMEOUT_SECONDS,
                        max_retries=settings.EMBEDDING_MAX_RETRIES,
                        allow_paid_models=settings.ALLOW_PAID_MODELS,
                    )
                else:
                    raise AIConfigurationError(
                        f"Unsupported EMBEDDING_PROVIDER '{settings.EMBEDDING_PROVIDER}'. "
                        "Only 'cloudflare' is supported in production.",
                        provider="embedding",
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
