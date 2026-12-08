from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field


class TermDefinition(BaseModel):
    """A defined term and its conceptual definition."""
    term: str
    definition: str

    model_config = ConfigDict(from_attributes=True)


class DocumentSummary(BaseModel):
    """
    Structured executive synthesis of a research document.
    Focuses on high-level narrative, main topic, key arguments, and conclusions.
    """
    title: str | None = None
    executive_summary: str
    main_topic: str
    key_findings: list[str] = Field(default_factory=list)
    key_arguments: list[str] = Field(default_factory=list)
    conclusions: list[str] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class DocumentNotes(BaseModel):
    """
    Structured, actionable short study notes extracted from a research document.
    Focuses on key concepts, definitions, bulleted takeaways, and section headings.
    Strictly distinct from executive summary.
    """
    title: str | None = None
    topic_headings: list[str] = Field(default_factory=list)
    key_points: list[str] = Field(default_factory=list)
    definitions: list[TermDefinition] = Field(default_factory=list)
    important_concepts: list[str] = Field(default_factory=list)
    takeaways: list[str] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class RagSourceChunk(BaseModel):
    """Retrieved document chunk passed into grounded RAG synthesis."""
    chunk_id: int
    document_id: int
    document_filename: str
    chunk_index: int
    page_number: int | None = None
    content: str
    similarity_score: float

    model_config = ConfigDict(from_attributes=True)


class GroundedRagDraft(BaseModel):
    """Structured RAG synthesis output prior to repository citation verification."""
    answer: str
    cited_chunk_ids: list[int] = Field(default_factory=list)
    grounded: bool = True

    model_config = ConfigDict(from_attributes=True)


class LLMClient(Protocol):
    """Protocol defining the AI LLM interface for document intelligence."""

    def generate_summary(self, text: str, title_hint: str | None = None) -> DocumentSummary:
        """Generate structured executive summary from document text."""
        ...

    def generate_notes(self, text: str, title_hint: str | None = None) -> DocumentNotes:
        """Generate structured short notes and concept definitions from document text."""
        ...

    def generate_rag_answer(
        self,
        query: str,
        sources: list[RagSourceChunk],
        history: list[tuple[str, str]] | None = None,
    ) -> GroundedRagDraft:
        """Generate a citation-grounded answer strictly from retrieved sources."""
        ...
