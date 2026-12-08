from dataclasses import dataclass
from typing import Any


DEFAULT_CHUNK_SIZE: int = 1000
DEFAULT_CHUNK_OVERLAP: int = 200
DEFAULT_SEPARATORS: list[str] = ["\n\n", "\n", ". ", "! ", "? ", "; ", " ", ""]


@dataclass(frozen=True)
class ChunkData:
    """Represents an extracted chunk of text with its metadata."""

    chunk_index: int
    content: str
    character_count: int
    start_char_idx: int
    end_char_idx: int
    metadata: dict[str, Any]
    page_number: int | None = None


class RecursiveTextSplitter:
    """
    Hierarchical text splitter designed for academic and research documents.

    Splits text recursively prioritizing natural structural boundaries:
    1. Paragraph boundaries (`\n\n`)
    2. Line breaks (`\n`)
    3. Sentence terminators (`. `, `! `, `? `, `; `)
    4. Word boundaries (` `)
    5. Character slicing (`""`) as an absolute fallback

    Guarantees deterministic chunk ordering, preserves semantic cohesion,
    avoids whitespace-only chunks, and enforces strict boundary guards.
    """

    def __init__(
        self,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
        separators: list[str] | None = None,
    ) -> None:
        if chunk_size <= 0:
            raise ValueError(f"chunk_size must be positive, got {chunk_size}")
        if chunk_overlap < 0:
            raise ValueError(f"chunk_overlap must be non-negative, got {chunk_overlap}")
        if chunk_overlap >= chunk_size:
            raise ValueError(
                f"chunk_overlap ({chunk_overlap}) must be strictly less than chunk_size ({chunk_size})"
            )

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators if separators is not None else list(DEFAULT_SEPARATORS)

    def _split_text_recursive(self, text: str, separators: list[str]) -> list[str]:
        """Recursively breaks text down using the current highest-priority separator."""
        if not separators or len(text) <= self.chunk_size:
            return [text] if text else []

        sep = separators[0]
        remaining_seps = separators[1:]

        if sep == "":
            step = max(1, self.chunk_size - self.chunk_overlap)
            return [text[i : i + self.chunk_size] for i in range(0, len(text), step)]

        if sep not in text:
            return self._split_text_recursive(text, remaining_seps)

        parts = text.split(sep)
        splits: list[str] = []
        for i, part in enumerate(parts):
            piece = part if i == len(parts) - 1 else part + sep
            if len(piece) <= self.chunk_size:
                splits.append(piece)
            else:
                splits.extend(self._split_text_recursive(piece, remaining_seps))

        return splits

    def split_text(self, text: str) -> list[str]:
        """
        Splits raw text into a list of cleaned, bounded chunk strings.
        Returns an empty list for empty or whitespace-only inputs.
        """
        if not text or not text.strip():
            return []

        raw_splits = self._split_text_recursive(text, self.separators)

        chunks: list[str] = []
        current_chunk: list[str] = []
        current_len: int = 0

        for split in raw_splits:
            if not split:
                continue

            split_len = len(split)

            if current_len + split_len > self.chunk_size and current_chunk:
                doc_str = "".join(current_chunk).strip()
                if doc_str:
                    chunks.append(doc_str)

                # Keep trailing pieces within chunk_overlap for context continuity
                while current_chunk and current_len > self.chunk_overlap:
                    popped = current_chunk.pop(0)
                    current_len -= len(popped)

                # Ensure adding new split doesn't exceed chunk_size if overlap is too wide
                while current_chunk and (current_len + split_len > self.chunk_size):
                    popped = current_chunk.pop(0)
                    current_len -= len(popped)

            current_chunk.append(split)
            current_len += split_len

        if current_chunk:
            doc_str = "".join(current_chunk).strip()
            if doc_str:
                chunks.append(doc_str)

        return chunks

    @staticmethod
    def _resolve_page_number(
        start_char_idx: int,
        end_char_idx: int,
        page_spans: list[tuple[int, int, int]] | None,
    ) -> int | None:
        """Resolve the primary 1-based page number overlapping [start_char_idx, end_char_idx)."""
        if not page_spans:
            return None

        best_page: int | None = None
        best_overlap = -1
        for page_num, span_start, span_end in page_spans:
            overlap = min(end_char_idx, span_end) - max(start_char_idx, span_start)
            if overlap > best_overlap:
                best_overlap = overlap
                best_page = page_num

        if best_overlap > 0:
            return best_page

        for page_num, span_start, span_end in page_spans:
            if span_start <= start_char_idx <= span_end:
                return page_num
        return page_spans[-1][0]

    def create_chunks(
        self,
        text: str,
        page_spans: list[tuple[int, int, int]] | None = None,
    ) -> list[ChunkData]:
        """
        Splits text and computes positional metadata and page numbers for each chunk.
        """
        chunk_strings = self.split_text(text)
        if not chunk_strings:
            return []

        results: list[ChunkData] = []
        search_cursor = 0

        for idx, chunk_str in enumerate(chunk_strings):
            char_count = len(chunk_str)

            # Search in the source text for positional offsets
            pos = text.find(chunk_str, search_cursor)
            if pos == -1:
                # If exact chunk wasn't found from cursor (e.g. whitespace differences), search first 40 chars
                prefix = chunk_str[: min(40, len(chunk_str))]
                pos = text.find(prefix, search_cursor)
                if pos == -1:
                    pos = text.find(prefix)

            if pos != -1:
                start_char_idx = pos
                end_char_idx = pos + char_count
                search_cursor = max(0, start_char_idx + 1)
            else:
                start_char_idx = search_cursor
                end_char_idx = search_cursor + char_count
                search_cursor = end_char_idx

            page_number = self._resolve_page_number(start_char_idx, end_char_idx, page_spans)

            metadata: dict[str, Any] = {
                "start_char_idx": start_char_idx,
                "end_char_idx": end_char_idx,
            }
            if page_number is not None:
                metadata["page_number"] = page_number

            results.append(
                ChunkData(
                    chunk_index=idx,
                    content=chunk_str,
                    character_count=char_count,
                    start_char_idx=start_char_idx,
                    end_char_idx=end_char_idx,
                    metadata=metadata,
                    page_number=page_number,
                )
            )

        return results

