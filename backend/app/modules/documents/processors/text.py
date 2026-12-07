from app.modules.documents.processors.normalizer import normalize_text


def extract_text_content(file_bytes: bytes) -> str:
    """
    Decodes plain text or markdown bytes into a Python string and normalizes it.
    Attempts UTF-8 first, then falls back to Latin-1 with replacement.
    """
    try:
        decoded = file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        decoded = file_bytes.decode("latin-1", errors="replace")

    return normalize_text(decoded)
