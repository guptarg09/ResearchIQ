"""
Document content extraction and dispatching module for ResearchIQ.
Extracts content based on file type, applies text normalization,
validates extracted text, and returns structured ExtractionResult.
"""

from dataclasses import dataclass
import logging
from pathlib import Path

from app.modules.documents.processors.metadata import (
    SUPPORTED_EXTENSIONS,
    compute_metadata,
)
from app.modules.documents.processors.normalizer import (
    normalize_text,
    validate_extracted_content,
)
from app.modules.documents.processors import pdf as pdf_processor
from app.modules.documents.processors import text as text_processor
from app.modules.documents.schemas import DocumentMetadata

logger = logging.getLogger(__name__)


@dataclass
class ExtractionResult:
    """
    Structured result of document text extraction and normalization.
    Supports 2-element tuple unpacking (text, metadata) for backward compatibility.
    """
    text: str
    page_count: int | None
    metadata: DocumentMetadata
    is_success: bool = True
    error_message: str | None = None

    def __iter__(self):
        return iter((self.text, self.metadata))


def process_document_content(
    file_bytes: bytes,
    filename: str,
    content_type: str | None = None,
) -> ExtractionResult:
    """
    Parses raw document bytes according to file extension, normalizes text,
    validates usability, and returns a structured ExtractionResult.

    Rejects unsupported file formats with is_success=False and descriptive error.
    """
    ext = Path(filename).suffix.lower()
    page_count: int | None = None
    extracted_text = ""
    error_message: str | None = None
    is_success = True

    try:
        if ext == ".pdf":
            raw_text, page_count = pdf_processor.extract_pdf_content(file_bytes)
        elif ext in {".txt", ".md"}:
            raw_text = text_processor.extract_text_content(file_bytes)
            page_count = 1
        else:
            supported = ", ".join(sorted(SUPPORTED_EXTENSIONS.keys()))
            raise ValueError(
                f"Unsupported file format '{ext}' for file '{filename}'. "
                f"Allowed formats: {supported}"
            )

        # Ensure text normalization occurs before extracted-content validation
        extracted_text = normalize_text(raw_text)

        # Validate extracted content
        is_valid, validation_error = validate_extracted_content(extracted_text)
        if not is_valid:
            is_success = False
            error_message = validation_error
            logger.info(
                "Document extraction yielded invalid content for '%s': %s",
                filename,
                validation_error,
            )

    except ValueError as val_err:
        is_success = False
        error_message = str(val_err)
        logger.warning("Extraction validation error for '%s': %s", filename, val_err)
    except Exception as exc:
        is_success = False
        error_message = f"Failed to extract document content: {exc}"
        logger.exception("Unexpected error extracting content from '%s': %s", filename, exc)

    metadata = compute_metadata(
        filename=filename,
        file_bytes=file_bytes,
        extracted_text=extracted_text if is_success else "",
        page_count=page_count,
        content_type=content_type,
    )

    return ExtractionResult(
        text=extracted_text if is_success else "",
        page_count=page_count,
        metadata=metadata,
        is_success=is_success,
        error_message=error_message,
    )


__all__ = [
    "ExtractionResult",
    "process_document_content",
]
