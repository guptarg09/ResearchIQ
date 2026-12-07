"""
Text normalization layer for ResearchIQ document ingestion.
Handles line-ending normalization, whitespace cleanup, control character stripping,
and paragraph structure preservation.
"""

import re
import unicodedata

# Matches control characters except newline (\n), carriage return (\r), and tab (\t)
_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")

# Matches 3 or more consecutive newlines
_EXCESSIVE_NEWLINES_RE = re.compile(r"\n{3,}")


def normalize_text(raw_text: str | None) -> str:
    """
    Normalizes raw extracted text:
    - Normalizes Unicode representations (NFKC).
    - Unifies line endings to '\n' (replacing '\r\n' and '\r').
    - Removes non-printable control characters.
    - Trims trailing whitespace from individual lines.
    - Collapses excessive blank lines (3+ consecutive newlines -> 2 newlines),
      preserving meaningful paragraph boundaries and Markdown structure.
    - Strips leading and trailing overall whitespace.
    """
    if not raw_text:
        return ""

    # 1. Unicode normalization (compatibility composition)
    text = unicodedata.normalize("NFKC", raw_text)

    # 2. Line ending unification
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # 3. Strip non-printable control characters (preserves \n and \t)
    text = _CONTROL_CHAR_RE.sub("", text)

    # 4. Strip trailing whitespace per line while preserving indentation
    lines = [line.rstrip() for line in text.split("\n")]
    text = "\n".join(lines)

    # 5. Collapse excessive blank lines (keep at most 2 newlines = 1 blank line between paragraphs)
    text = _EXCESSIVE_NEWLINES_RE.sub("\n\n", text)

    # 6. Strip overall boundaries
    return text.strip()


def validate_extracted_content(normalized_text: str) -> tuple[bool, str | None]:
    """
    Validates whether the normalized extracted text is usable.
    Returns (is_valid, failure_reason).
    """
    if not normalized_text or not normalized_text.strip():
        return False, "Document contains no extractable text"

    # Check if text contains any alphanumeric characters
    has_alphanumeric = any(c.isalnum() for c in normalized_text)
    if not has_alphanumeric:
        return False, "Document text contains no alphanumeric characters"

    return True, None
