from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DocumentMetadata(BaseModel):
    """
    Metadata extracted from an uploaded document.
    """
    filename: str
    file_type: str
    file_size: int
    page_count: int | None = None
    character_count: int = 0
    word_count: int = 0


class DocumentResponse(BaseModel):
    """
    Standard response schema representing a summary of an uploaded document.
    """
    id: int
    project_id: int
    owner_id: int
    filename: str
    file_type: str
    file_size: int
    page_count: int | None
    status: str
    error_message: str | None = None
    processing_attempts: int = 0
    last_processed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TermDefinitionSchema(BaseModel):
    """
    Structured definition of a domain-specific or technical term.
    """
    term: str
    definition: str

    model_config = ConfigDict(from_attributes=True)


class DocumentSummarySchema(BaseModel):
    """
    Structured executive summary schema.
    """
    title: str | None = None
    executive_summary: str
    main_topic: str
    key_findings: list[str] = Field(default_factory=list)
    key_arguments: list[str] = Field(default_factory=list)
    conclusions: list[str] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class DocumentNotesSchema(BaseModel):
    """
    Structured short study notes schema.
    """
    title: str | None = None
    topic_headings: list[str] = Field(default_factory=list)
    key_points: list[str] = Field(default_factory=list)
    definitions: list[TermDefinitionSchema] = Field(default_factory=list)
    important_concepts: list[str] = Field(default_factory=list)
    takeaways: list[str] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class DocumentDetailResponse(DocumentResponse):
    """
    Detailed document response including full extracted text content,
    structured executive summary, and short study notes.
    """
    extracted_text: str | None = None
    summary: DocumentSummarySchema | None = None
    structured_notes: DocumentNotesSchema | None = None
