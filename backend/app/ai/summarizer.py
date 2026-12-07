import logging
from typing import Any

from app.ai.llm import DocumentSummary, LLMClient, get_llm_client

logger = logging.getLogger(__name__)


class SummarizationService:
    """
    Domain service responsible for generating structured summaries of research documents.
    Accepts raw extracted text and produces executive synthesis, main topic, key findings,
    arguments, and conclusions.
    """

    @classmethod
    def generate_summary(
        cls,
        text: str,
        title_hint: str | None = None,
        llm_client: LLMClient | None = None,
    ) -> DocumentSummary:
        """
        Generates structured summary using the provided or injected LLM client.
        """
        client = llm_client or get_llm_client()
        logger.info(
            "Generating structured summary for document (text length: %d chars, client: %s)",
            len(text) if text else 0,
            type(client).__name__,
        )
        return client.generate_summary(text=text, title_hint=title_hint)

