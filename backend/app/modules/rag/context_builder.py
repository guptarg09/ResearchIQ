from app.ai.llm.base import RagSourceChunk
from app.ai.prompts.research import format_rag_context
from app.modules.conversations.models import ConversationMessage


def build_context_xml(sources: list[RagSourceChunk], max_chars: int = 12000) -> str:
    """Formats retrieved sources into XML-escaped context blocks."""
    return format_rag_context(sources, max_chars=max_chars)


def extract_history_turns(messages: list[ConversationMessage]) -> list[tuple[str, str]]:
    """Extracts ordered `(role, content)` tuples from persisted conversation messages."""
    return [(msg.role, msg.content) for msg in messages]
