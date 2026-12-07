import io
import logging
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.modules.documents.processors.normalizer import normalize_text

logger = logging.getLogger(__name__)

PDF_MAGIC_BYTES = b"%PDF-"


def is_valid_pdf_signature(file_bytes: bytes) -> bool:
    """
    Validates that the raw byte stream starts with the standard PDF header (%PDF-).
    """
    return file_bytes.startswith(PDF_MAGIC_BYTES)


def extract_pdf_content(file_bytes: bytes) -> tuple[str, int]:
    """
    Extracts text and page count from raw PDF bytes using pypdf.
    Applies text normalization.

    Returns:
        tuple[str, int]: (normalized_text, page_count)

    Raises:
        ValueError: If PDF is corrupted or unreadable.
    """
    try:
        pdf_stream = io.BytesIO(file_bytes)
        reader = PdfReader(pdf_stream)
        page_count = len(reader.pages)
    except (PdfReadError, Exception) as exc:
        logger.warning("Failed to parse PDF stream: %s", exc)
        raise ValueError(f"Corrupted or invalid PDF document: {exc}") from exc

    text_chunks: list[str] = []

    for index, page in enumerate(reader.pages):
        try:
            page_text = page.extract_text() or ""
            if page_text.strip():
                text_chunks.append(page_text)
        except Exception as exc:
            logger.warning("Failed to extract text from page %d: %s", index + 1, exc)

    raw_combined = "\n\n".join(text_chunks)
    normalized = normalize_text(raw_combined)

    return normalized, page_count
