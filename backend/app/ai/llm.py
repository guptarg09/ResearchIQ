import json
import logging
import re
import threading
from typing import Any, Protocol

import httpx
from pydantic import BaseModel, ConfigDict, Field

from app.core.config import settings

logger = logging.getLogger(__name__)


class TermDefinition(BaseModel):
    """A defined term and its conceptual definition."""
    term: str
    definition: str

    model_config = ConfigDict(from_attributes=True)


class DocumentSummary(BaseModel):
    """
    Structured executive synthesis of a research document.
    Focuses on high-level narrative, main topic, key arguments, and conclusions.
    """
    title: str | None = None
    executive_summary: str
    main_topic: str
    key_findings: list[str] = Field(default_factory=list)
    key_arguments: list[str] = Field(default_factory=list)
    conclusions: list[str] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class DocumentNotes(BaseModel):
    """
    Structured, actionable short study notes extracted from a research document.
    Focuses on key concepts, definitions, bulleted takeaways, and section headings.
    Strictly distinct from executive summary.
    """
    title: str | None = None
    topic_headings: list[str] = Field(default_factory=list)
    key_points: list[str] = Field(default_factory=list)
    definitions: list[TermDefinition] = Field(default_factory=list)
    important_concepts: list[str] = Field(default_factory=list)
    takeaways: list[str] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class LLMClient(Protocol):
    """Protocol defining the AI LLM interface for document intelligence."""

    def generate_summary(self, text: str, title_hint: str | None = None) -> DocumentSummary:
        """Generate structured executive summary from document text."""
        ...

    def generate_notes(self, text: str, title_hint: str | None = None) -> DocumentNotes:
        """Generate structured short notes and concept definitions from document text."""
        ...


class LocalExtractiveLLMClient:
    """
    High-fidelity offline extractive NLP engine.
    Runs 100% locally without external network access or paid API keys.
    Extracts structured summary and notes deterministically using linguistic signals.
    """

    def generate_summary(self, text: str, title_hint: str | None = None) -> DocumentSummary:
        cleaned_text = (text or "").strip()
        if not cleaned_text:
            return DocumentSummary(
                title=title_hint or "Untitled Document",
                executive_summary="No textual content was available to generate a summary.",
                main_topic="General Research",
                key_findings=[],
                key_arguments=[],
                conclusions=[],
            )

        # Split into paragraphs and sentences
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", cleaned_text) if p.strip()]
        sentences = [
            s.strip()
            for s in re.split(r"(?<=[.!?])\s+", cleaned_text)
            if len(s.strip()) > 20
        ]

        title = title_hint
        if not title and paragraphs:
            first_line = paragraphs[0].split("\n")[0].strip()
            if len(first_line) < 120:
                title = first_line

        # Main topic inference
        main_topic = "Document Analysis"
        topic_match = re.search(
            r"(?i)(?:this paper|this study|this article|we propose|we present|focuses on|investigates)\s+([^.,;\n]{10,80})",
            cleaned_text,
        )
        if topic_match:
            main_topic = topic_match.group(1).strip().capitalize()
        elif title:
            main_topic = title

        # Executive summary synthesis (first 2-3 prominent sentences)
        exec_sentences = sentences[:3] if len(sentences) >= 3 else sentences
        executive_summary = " ".join(exec_sentences) if exec_sentences else "Document contains limited text."

        # Key findings identification
        key_findings: list[str] = []
        for s in sentences:
            if re.search(r"(?i)\b(findings?|results?|demonstrate|shows?|observed|reveal|indicate|achieve)\b", s):
                if s not in key_findings and len(s) < 250:
                    key_findings.append(s)
            if len(key_findings) >= 5:
                break
        if not key_findings and len(sentences) > 3:
            key_findings = sentences[3:7]

        # Key arguments identification
        key_arguments: list[str] = []
        for s in sentences:
            if re.search(r"(?i)\b(argue|propose|suggest|claim|hypothesis|therefore|furthermore|moreover)\b", s):
                if s not in key_findings and s not in key_arguments and len(s) < 250:
                    key_arguments.append(s)
            if len(key_arguments) >= 4:
                break
        if not key_arguments and len(sentences) > 7:
            key_arguments = sentences[7:10]

        # Conclusions identification
        conclusions: list[str] = []
        for s in reversed(sentences):
            if re.search(r"(?i)\b(conclude|conclusion|summary|future work|in summary|overall)\b", s):
                if s not in conclusions and len(s) < 250:
                    conclusions.append(s)
            if len(conclusions) >= 3:
                break
        if not conclusions and len(sentences) > 1:
            conclusions = [sentences[-1]]

        return DocumentSummary(
            title=title or "Document Overview",
            executive_summary=executive_summary,
            main_topic=main_topic,
            key_findings=key_findings,
            key_arguments=key_arguments,
            conclusions=conclusions,
        )

    def generate_notes(self, text: str, title_hint: str | None = None) -> DocumentNotes:
        cleaned_text = (text or "").strip()
        if not cleaned_text:
            return DocumentNotes(
                title=title_hint or "Untitled Document",
                topic_headings=[],
                key_points=[],
                definitions=[],
                important_concepts=[],
                takeaways=[],
            )

        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", cleaned_text) if p.strip()]
        lines = [line.strip() for line in cleaned_text.splitlines() if line.strip()]

        # 1. Topic Headings
        topic_headings: list[str] = []
        for line in lines:
            if (
                re.match(r"^(?:#{1,4}\s+|[0-9]+(?:\.[0-9]+)*\s+[A-Z]|[A-Z\s]{4,40}$)", line)
                or (len(line) < 60 and line.endswith(":"))
            ):
                clean_heading = re.sub(r"^#+\s*", "", line).rstrip(":")
                if clean_heading and clean_heading not in topic_headings and len(clean_heading) > 3:
                    topic_headings.append(clean_heading)
            if len(topic_headings) >= 6:
                break

        if not topic_headings:
            topic_headings = ["Overview", "Key Concepts", "Analysis & Methodology", "Key Takeaways"]

        # 2. Key Concepts (N-grams and capitalized technical terms)
        concept_candidates = re.findall(r"\b[A-Z][a-zA-Z0-9_-]{2,20}(?:\s+[A-Z][a-zA-Z0-9_-]{2,20})*\b", cleaned_text)
        stopwords = {
            "The", "This", "That", "These", "Those", "There", "When", "Where", "What", "Which", "Why", "How",
            "In", "On", "At", "By", "For", "With", "About", "Against", "Between", "Into", "Through", "During",
            "Before", "After", "Above", "Below", "To", "From", "Up", "Down", "It", "Its", "We", "They", "Our",
            "Figure", "Table", "Section", "Page", "Author", "University", "Department",
        }
        important_concepts: list[str] = []
        for c in concept_candidates:
            if c not in stopwords and len(c) > 3 and c not in important_concepts:
                important_concepts.append(c)
            if len(important_concepts) >= 8:
                break

        # 3. Definitions (Term -> Definition)
        definitions: list[TermDefinition] = []
        def_patterns = [
            r"(?i)\b([A-Z][a-zA-Z0-9\s-]{2,30})\s+(?:is defined as|refers to|means|is described as)\s+([^.]{10,250})\.",
            r"(?i)\b([A-Z][a-zA-Z0-9\s-]{2,30})\s*:\s*([^.\n]{15,250})\.",
            r"(?i)\b([A-Z][a-zA-Z0-9\s-]{2,30})\s+(?:is a|is an)\s+([^.]{15,200})\.",
        ]
        for pattern in def_patterns:
            for match in re.finditer(pattern, cleaned_text):
                term = match.group(1).strip()
                defn = match.group(2).strip()
                if (
                    term.lower() not in stopwords
                    and len(term) < 40
                    and len(defn) > 15
                    and not any(d.term.lower() == term.lower() for d in definitions)
                ):
                    definitions.append(TermDefinition(term=term, definition=defn))
                if len(definitions) >= 6:
                    break
            if len(definitions) >= 6:
                break

        # Fallback definitions from important concepts if none detected
        if not definitions and important_concepts:
            for concept in important_concepts[:3]:
                # find first sentence mentioning concept
                for sent in re.split(r"(?<=[.!?])\s+", cleaned_text):
                    if concept in sent and len(sent) > 20:
                        definitions.append(TermDefinition(term=concept, definition=sent.strip()))
                        break

        # 4. Key Points
        key_points: list[str] = []
        # Check for bullet points first
        bullet_points = [
            re.sub(r"^[-*•\d+.]\s*", "", line).strip()
            for line in lines
            if re.match(r"^[-*•]\s+", line) and len(line) > 15
        ]
        if bullet_points:
            key_points = bullet_points[:8]
        else:
            # Extract distinctive informational sentences
            for sent in re.split(r"(?<=[.!?])\s+", cleaned_text):
                clean_s = sent.strip()
                if 30 < len(clean_s) < 200 and clean_s not in key_points:
                    key_points.append(clean_s)
                if len(key_points) >= 6:
                    break

        # 5. Takeaways
        takeaways: list[str] = []
        for sent in reversed(re.split(r"(?<=[.!?])\s+", cleaned_text)):
            clean_s = sent.strip()
            if 30 < len(clean_s) < 220 and clean_s not in takeaways and clean_s not in key_points:
                takeaways.append(clean_s)
            if len(takeaways) >= 4:
                break

        return DocumentNotes(
            title=title_hint or "Document Study Notes",
            topic_headings=topic_headings,
            key_points=key_points,
            definitions=definitions,
            important_concepts=important_concepts,
            takeaways=takeaways,
        )


class OpenAICompatibleLLMClient:
    """
    OpenAI-compatible LLM Client for calling remote model endpoints (OpenAI, Gemini, Ollama, vLLM).
    Falls back gracefully to LocalExtractiveLLMClient if the network request fails or format is invalid.
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = "https://api.openai.com/v1",
        model_name: str = "gpt-4o-mini",
        temperature: float = 0.2,
        max_tokens: int = 2500,
    ) -> None:
        self.api_key = api_key or ""
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        self._fallback_client = LocalExtractiveLLMClient()

    def _call_chat_completion(self, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "response_format": {"type": "json_object"},
        }

        try:
            with httpx.Client(timeout=45.0) as client:
                response = client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                return json.loads(content)
        except Exception as exc:
            logger.warning(
                "Remote LLM completion failed (%s). Falling back to local extractive engine: %s",
                type(exc).__name__,
                exc,
            )
            return None

    def generate_summary(self, text: str, title_hint: str | None = None) -> DocumentSummary:
        if not self.api_key:
            return self._fallback_client.generate_summary(text, title_hint)

        system_prompt = (
            "You are an expert research analyst. Summarize the provided document in valid JSON format. "
            "You must return a JSON object with exactly these keys:\n"
            "- title: string (document title)\n"
            "- executive_summary: string (2-3 dense narrative paragraphs synthesizing core findings)\n"
            "- main_topic: string (concise primary domain or thesis)\n"
            "- key_findings: list of strings (distinct empirical or analytical findings)\n"
            "- key_arguments: list of strings (central reasoning or theoretical assertions)\n"
            "- conclusions: list of strings (primary conclusions and implications)"
        )
        user_prompt = f"Document Title Hint: {title_hint or 'Unknown'}\n\nDocument Text:\n{text[:16000]}"

        parsed_json = self._call_chat_completion(system_prompt, user_prompt)
        if parsed_json:
            try:
                return DocumentSummary.model_validate(parsed_json)
            except Exception as val_exc:
                logger.warning("Failed to validate remote summary JSON: %s. Using local fallback.", val_exc)

        return self._fallback_client.generate_summary(text, title_hint)

    def generate_notes(self, text: str, title_hint: str | None = None) -> DocumentNotes:
        if not self.api_key:
            return self._fallback_client.generate_notes(text, title_hint)

        system_prompt = (
            "You are an academic study assistant. Generate structured short study notes from the provided text in valid JSON format. "
            "DO NOT repeat the executive summary. Produce detailed conceptual notes with exactly these keys:\n"
            "- title: string (note title)\n"
            "- topic_headings: list of strings (major sections or conceptual clusters)\n"
            "- key_points: list of strings (specific factual bullets)\n"
            "- definitions: list of objects each with 'term' (string) and 'definition' (string)\n"
            "- important_concepts: list of strings (technical terms, algorithms, frameworks)\n"
            "- takeaways: list of strings (actionable insights or critical takeaways)"
        )
        user_prompt = f"Document Title Hint: {title_hint or 'Unknown'}\n\nDocument Text:\n{text[:16000]}"

        parsed_json = self._call_chat_completion(system_prompt, user_prompt)
        if parsed_json:
            try:
                return DocumentNotes.model_validate(parsed_json)
            except Exception as val_exc:
                logger.warning("Failed to validate remote notes JSON: %s. Using local fallback.", val_exc)

        return self._fallback_client.generate_notes(text, title_hint)


# Injectable Singleton Accessor
_global_llm_client: LLMClient | None = None
_llm_client_lock = threading.Lock()


def get_llm_client() -> LLMClient:
    """Returns the process-wide LLMClient singleton."""
    global _global_llm_client
    if _global_llm_client is None:
        with _llm_client_lock:
            if _global_llm_client is None:
                provider = (settings.LLM_PROVIDER or "").lower().strip()
                if provider == "mock" or (provider == "auto" and not settings.LLM_API_KEY):
                    _global_llm_client = LocalExtractiveLLMClient()
                else:
                    _global_llm_client = OpenAICompatibleLLMClient(
                        api_key=settings.LLM_API_KEY,
                        base_url=settings.LLM_BASE_URL,
                        model_name=settings.LLM_MODEL_NAME,
                        temperature=settings.LLM_TEMPERATURE,
                        max_tokens=settings.LLM_MAX_TOKENS,
                    )
    return _global_llm_client


def set_llm_client(client: LLMClient | None) -> None:
    """Overrides the global LLM client instance for testing."""
    global _global_llm_client
    with _llm_client_lock:
        _global_llm_client = client

