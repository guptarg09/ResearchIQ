# Package marker for AI & embedding modules
from app.ai.embeddings import EmbeddingService, get_embedding_service, set_embedding_service
from app.ai.llm import DocumentNotes, DocumentSummary, LLMClient, TermDefinition, get_llm_client, set_llm_client
from app.ai.notes import NotesService
from app.ai.summarizer import SummarizationService

__all__ = [
    "EmbeddingService",
    "get_embedding_service",
    "set_embedding_service",
    "DocumentSummary",
    "DocumentNotes",
    "TermDefinition",
    "LLMClient",
    "get_llm_client",
    "set_llm_client",
    "SummarizationService",
    "NotesService",
]

