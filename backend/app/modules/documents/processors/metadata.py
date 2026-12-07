from pathlib import Path
from app.modules.documents.schemas import DocumentMetadata


SUPPORTED_EXTENSIONS = {
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".md": "text/markdown",
}


def get_file_type(filename: str, content_type: str | None = None) -> str:
    """
    Infers the MIME type from filename extension or content_type header.
    """
    ext = Path(filename).suffix.lower()
    if ext in SUPPORTED_EXTENSIONS:
        return SUPPORTED_EXTENSIONS[ext]
    if content_type and content_type != "application/octet-stream":
        return content_type
    return "application/octet-stream"


def is_supported_file(filename: str) -> bool:
    """
    Checks if the filename has a supported document extension.
    """
    ext = Path(filename).suffix.lower()
    return ext in SUPPORTED_EXTENSIONS


def compute_metadata(
    filename: str,
    file_bytes: bytes,
    extracted_text: str | None = None,
    page_count: int | None = None,
    content_type: str | None = None,
) -> DocumentMetadata:
    """
    Computes summary metadata for an uploaded document.
    """
    file_type = get_file_type(filename, content_type)
    text = extracted_text or ""
    character_count = len(text)
    word_count = len(text.split())

    return DocumentMetadata(
        filename=filename,
        file_type=file_type,
        file_size=len(file_bytes),
        page_count=page_count,
        character_count=character_count,
        word_count=word_count,
    )
