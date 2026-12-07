import logging
from typing import Any

from app.ai.llm import DocumentNotes, LLMClient, get_llm_client

logger = logging.getLogger(__name__)


class NotesService:
    """
    Domain service responsible for generating structured short study notes from research documents.
    Extracts key concepts, terms & definitions, bulleted key points, topic headings, and takeaways.
    Strictly distinct from executive summary.
    """

    @classmethod
    def generate_notes(
        cls,
        text: str,
        title_hint: str | None = None,
        llm_client: LLMClient | None = None,
    ) -> DocumentNotes:
        """
        Generates structured notes using the provided or injected LLM client.
        """
        client = llm_client or get_llm_client()
        logger.info(
            "Generating structured notes for document (text length: %d chars, client: %s)",
            len(text) if text else 0,
            type(client).__name__,
        )
        return client.generate_notes(text=text, title_hint=title_hint)

