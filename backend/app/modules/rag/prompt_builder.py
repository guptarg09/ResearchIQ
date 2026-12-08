from app.ai.llm.base import RagSourceChunk
from app.ai.prompts.research import RAG_SYSTEM_PROMPT, build_rag_user_prompt


def get_rag_system_prompt() -> str:
    """Returns the strict citation-grounding and prompt-injection defense system prompt."""
    return RAG_SYSTEM_PROMPT


def assemble_rag_user_prompt(
    query: str,
    sources: list[RagSourceChunk],
    history: list[tuple[str, str]] | None = None,
) -> str:
    """Builds XML-bounded RAG user prompt combining history, context, and user question."""
    return build_rag_user_prompt(query=query, sources=sources, history=history)
