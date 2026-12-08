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


def extract_pdf_pages(file_bytes: bytes) -> tuple[str, int, list[tuple[int, int, int]]]:
    """
    Extracts normalized text, total page count, and 1-based page character spans
    from raw PDF bytes using pypdf.

    Returns:
        tuple[str, int, list[tuple[int, int, int]]]:
            (normalized_text, page_count, [(page_number, start_char, end_char), ...])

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

    normalized_pages: list[tuple[int, str]] = []

    for index, page in enumerate(reader.pages):
        try:
            page_text = page.extract_text() or ""
            norm_page = normalize_text(page_text)
            if norm_page:
                normalized_pages.append((index + 1, norm_page))
        except Exception as exc:
            logger.warning("Failed to extract text from page %d: %s", index + 1, exc)

    parts: list[str] = []
    page_spans: list[tuple[int, int, int]] = []
    cursor = 0

    for idx, (page_num, page_text) in enumerate(normalized_pages):
        if idx > 0:
            parts.append("\n\n")
            cursor += 2
        start = cursor
        end = start + len(page_text)
        parts.append(page_text)
        page_spans.append((page_num, start, end))
        cursor = end

    normalized = "".join(parts)
    return normalized, page_count, page_spans


def extract_pdf_content(file_bytes: bytes) -> tuple[str, int]:
    """
    Extracts text and page count from raw PDF bytes using pypdf.
    Applies text normalization.

    Returns:
        tuple[str, int]: (normalized_text, page_count)

    Raises:
        ValueError: If PDF is corrupted or unreadable.
    """
    normalized, page_count, _ = extract_pdf_pages(file_bytes)
    return normalized, page_count
