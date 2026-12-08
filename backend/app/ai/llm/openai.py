import json
import logging
from typing import Any

import httpx

from app.ai.llm.base import (
    DocumentNotes,
    DocumentSummary,
    GroundedRagDraft,
    RagSourceChunk,
)
from app.ai.llm.local import LocalExtractiveLLMClient
from app.ai.prompts.research import RAG_SYSTEM_PROMPT, build_rag_user_prompt
from app.ai.prompts.summarization import (
    NOTES_SYSTEM_PROMPT,
    SUMMARY_SYSTEM_PROMPT,
    build_notes_user_prompt,
    build_summary_user_prompt,
)

logger = logging.getLogger(__name__)


class OpenAICompatibleLLMClient:
    """
    OpenAI-compatible LLM Client for calling remote model endpoints (OpenAI, Gemini, Ollama, vLLM).
    Falls back gracefully to LocalExtractiveLLMClient if the network request fails or format is invalid.
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = "https://api.openai.com/v1",
        model_name: str = "gpt-4o-mini",
        temperature: float = 0.2,
        max_tokens: int = 2500,
    ) -> None:
        self.api_key = api_key or ""
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        self._fallback_client = LocalExtractiveLLMClient()

    def _call_chat_completion(self, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "response_format": {"type": "json_object"},
        }

        try:
            with httpx.Client(timeout=45.0) as client:
                response = client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                return json.loads(content)
        except Exception as exc:
            logger.warning(
                "Remote LLM completion failed (%s). Falling back to local extractive engine: %s",
                type(exc).__name__,
                exc,
            )
            return None

    def generate_summary(self, text: str, title_hint: str | None = None) -> DocumentSummary:
        if not self.api_key:
            return self._fallback_client.generate_summary(text, title_hint)

        parsed_json = self._call_chat_completion(
            SUMMARY_SYSTEM_PROMPT,
            build_summary_user_prompt(text, title_hint),
        )
        if parsed_json:
            try:
                return DocumentSummary.model_validate(parsed_json)
            except Exception as val_exc:
                logger.warning("Failed to validate remote summary JSON: %s. Using local fallback.", val_exc)

        return self._fallback_client.generate_summary(text, title_hint)

    def generate_notes(self, text: str, title_hint: str | None = None) -> DocumentNotes:
        if not self.api_key:
            return self._fallback_client.generate_notes(text, title_hint)

        parsed_json = self._call_chat_completion(
            NOTES_SYSTEM_PROMPT,
            build_notes_user_prompt(text, title_hint),
        )
        if parsed_json:
            try:
                return DocumentNotes.model_validate(parsed_json)
            except Exception as val_exc:
                logger.warning("Failed to validate remote notes JSON: %s. Using local fallback.", val_exc)

        return self._fallback_client.generate_notes(text, title_hint)

    def generate_rag_answer(
        self,
        query: str,
        sources: list[RagSourceChunk],
        history: list[tuple[str, str]] | None = None,
    ) -> GroundedRagDraft:
        if not sources or not self.api_key:
            return self._fallback_client.generate_rag_answer(query, sources, history)

        parsed_json = self._call_chat_completion(
            RAG_SYSTEM_PROMPT,
            build_rag_user_prompt(query, sources, history),
        )
        if parsed_json:
            try:
                return GroundedRagDraft.model_validate(parsed_json)
            except Exception as val_exc:
                logger.warning("Failed to validate remote RAG JSON: %s. Using local fallback.", val_exc)

        return self._fallback_client.generate_rag_answer(query, sources, history)
