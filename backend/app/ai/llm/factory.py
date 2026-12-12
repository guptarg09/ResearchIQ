import threading

from app.ai.exceptions import AIConfigurationError, PaidModelDisallowedError
from app.ai.llm.base import LLMClient
from app.ai.llm.local import LocalExtractiveLLMClient
from app.ai.llm.openrouter import OpenRouterLLMClient
from app.core.config import settings

_global_llm_client: LLMClient | None = None
_llm_client_lock = threading.Lock()


def get_llm_client() -> LLMClient:
    """
    Returns the process-wide LLMClient singleton.
    Strictly enforces free-only provider configuration with zero paid or silent fallback.
    """
    global _global_llm_client
    if _global_llm_client is None:
        with _llm_client_lock:
            if _global_llm_client is None:
                if settings.ALLOW_PAID_MODELS:
                    raise PaidModelDisallowedError(
                        "ALLOW_PAID_MODELS must remain false; paid LLM models are prohibited.",
                        provider="llm",
                    )

                provider = (settings.LLM_PROVIDER or "").lower().strip()
                if provider == "mock":
                    _global_llm_client = LocalExtractiveLLMClient()
                elif provider == "openrouter":
                    _global_llm_client = OpenRouterLLMClient(
                        api_key=settings.OPENROUTER_API_KEY,
                        base_url=settings.LLM_BASE_URL,
                        model_name=settings.LLM_MODEL,
                        temperature=settings.LLM_TEMPERATURE,
                        max_tokens=settings.LLM_MAX_TOKENS,
                        timeout_seconds=settings.LLM_TIMEOUT_SECONDS,
                        max_retries=settings.LLM_MAX_RETRIES,
                        max_retry_delay_seconds=settings.LLM_MAX_RETRY_DELAY_SECONDS,
                        allow_paid_models=settings.ALLOW_PAID_MODELS,
                    )
                else:
                    raise AIConfigurationError(
                        f"Unsupported LLM_PROVIDER '{settings.LLM_PROVIDER}'.",
                        provider="llm",
                    )
    return _global_llm_client


def set_llm_client(client: LLMClient | None) -> None:
    """Overrides the global LLM client instance for testing."""
    global _global_llm_client
    with _llm_client_lock:
        _global_llm_client = client
