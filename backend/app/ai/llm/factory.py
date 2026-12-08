import threading

from app.ai.llm.base import LLMClient
from app.ai.llm.local import LocalExtractiveLLMClient
from app.ai.llm.openai import OpenAICompatibleLLMClient
from app.core.config import settings

_global_llm_client: LLMClient | None = None
_llm_client_lock = threading.Lock()


def get_llm_client() -> LLMClient:
    """Returns the process-wide LLMClient singleton."""
    global _global_llm_client
    if _global_llm_client is None:
        with _llm_client_lock:
            if _global_llm_client is None:
                provider = (settings.LLM_PROVIDER or "").lower().strip()
                if provider == "mock" or (provider == "auto" and not settings.LLM_API_KEY):
                    _global_llm_client = LocalExtractiveLLMClient()
                else:
                    _global_llm_client = OpenAICompatibleLLMClient(
                        api_key=settings.LLM_API_KEY,
                        base_url=settings.LLM_BASE_URL,
                        model_name=settings.LLM_MODEL_NAME,
                        temperature=settings.LLM_TEMPERATURE,
                        max_tokens=settings.LLM_MAX_TOKENS,
                    )
    return _global_llm_client


def set_llm_client(client: LLMClient | None) -> None:
    """Overrides the global LLM client instance for testing."""
    global _global_llm_client
    with _llm_client_lock:
        _global_llm_client = client
