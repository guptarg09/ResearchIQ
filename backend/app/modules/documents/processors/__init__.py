"""
Document processing sub-package for ResearchIQ.
Provides content extraction, text normalization, and metadata computation
for supported research documents (.pdf, .txt, .md).
"""

from app.modules.documents.processors.extraction import (
    ExtractionResult,
    process_document_content,
)
from app.modules.documents.processors.metadata import (
    SUPPORTED_EXTENSIONS,
    compute_metadata,
    get_file_type,
    is_supported_file,
)
from app.modules.documents.processors.normalizer import (
    normalize_text,
    validate_extracted_content,
)
from app.modules.documents.processors.pdf import (
    extract_pdf_content,
    is_valid_pdf_signature,
)
from app.modules.documents.processors.text import extract_text_content

__all__ = [
    "ExtractionResult",
    "process_document_content",
    "extract_pdf_content",
    "extract_text_content",
    "compute_metadata",
    "get_file_type",
    "is_supported_file",
    "is_valid_pdf_signature",
    "normalize_text",
    "validate_extracted_content",
    "SUPPORTED_EXTENSIONS",
]
