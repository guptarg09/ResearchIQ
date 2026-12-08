from app.ai.llm.base import RagSourceChunk
from app.modules.citations.schemas import RagCitation


def verify_citations(
    cited_chunk_ids: list[int],
    source_map: dict[int, RagSourceChunk],
) -> list[RagCitation]:
    """
    Deterministic citation guardrail: only permits chunk IDs actually retrieved
    for the current user's project, preserving citation order without duplicates.
    """
    verified: list[RagCitation] = []
    seen: set[int] = set()
    for chunk_id in cited_chunk_ids:
        if chunk_id in seen:
            continue
        source = source_map.get(chunk_id)
        if source is None:
            continue
        seen.add(chunk_id)
        snippet = source.content.strip()
        if len(snippet) > 220:
            snippet = snippet[:217].rstrip() + "..."
        verified.append(
            RagCitation(
                document_id=source.document_id,
                document_filename=source.document_filename,
                chunk_id=source.chunk_id,
                chunk_index=source.chunk_index,
                page_number=source.page_number,
                similarity_score=source.similarity_score,
                excerpt=snippet,
            )
        )
    return verified
