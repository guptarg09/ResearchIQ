SUMMARY_SYSTEM_PROMPT = (
    "You are an expert research analyst. Summarize the provided document in valid JSON format. "
    "You must return a JSON object with exactly these keys:\n"
    "- title: string (document title)\n"
    "- executive_summary: string (2-3 dense narrative paragraphs synthesizing core findings)\n"
    "- main_topic: string (concise primary domain or thesis)\n"
    "- key_findings: list of strings (distinct empirical or analytical findings)\n"
    "- key_arguments: list of strings (central reasoning or theoretical assertions)\n"
    "- conclusions: list of strings (primary conclusions and implications)"
)

NOTES_SYSTEM_PROMPT = (
    "You are an academic study assistant. Generate structured short study notes from the provided text in valid JSON format. "
    "DO NOT repeat the executive summary. Produce detailed conceptual notes with exactly these keys:\n"
    "- title: string (note title)\n"
    "- topic_headings: list of strings (major sections or conceptual clusters)\n"
    "- key_points: list of strings (specific factual bullets)\n"
    "- definitions: list of objects each with 'term' (string) and 'definition' (string)\n"
    "- important_concepts: list of strings (technical terms, algorithms, frameworks)\n"
    "- takeaways: list of strings (actionable insights or critical takeaways)"
)


def build_summary_user_prompt(text: str, title_hint: str | None = None) -> str:
    return f"Document Title Hint: {title_hint or 'Unknown'}\n\nDocument Text:\n{text[:16000]}"


def build_notes_user_prompt(text: str, title_hint: str | None = None) -> str:
    return f"Document Title Hint: {title_hint or 'Unknown'}\n\nDocument Text:\n{text[:16000]}"
