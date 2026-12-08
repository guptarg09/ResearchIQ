import re

from app.ai.llm.base import (
    DocumentNotes,
    DocumentSummary,
    GroundedRagDraft,
    RagSourceChunk,
    TermDefinition,
)


class LocalExtractiveLLMClient:
    """
    High-fidelity offline extractive NLP engine.
    Runs 100% locally without external network access or paid API keys.
    Extracts structured summary, study notes, and grounded RAG snippets deterministically.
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

        main_topic = "Document Analysis"
        topic_match = re.search(
            r"(?i)(?:this paper|this study|this article|we propose|we present|focuses on|investigates)\s+([^.,;\n]{10,80})",
            cleaned_text,
        )
        if topic_match:
            main_topic = topic_match.group(1).strip().capitalize()
        elif title:
            main_topic = title

        exec_sentences = sentences[:3] if len(sentences) >= 3 else sentences
        executive_summary = " ".join(exec_sentences) if exec_sentences else "Document contains limited text."

        key_findings: list[str] = []
        for s in sentences:
            if re.search(r"(?i)\b(findings?|results?|demonstrate|shows?|observed|reveal|indicate|achieve)\b", s):
                if s not in key_findings and len(s) < 250:
                    key_findings.append(s)
            if len(key_findings) >= 5:
                break
        if not key_findings and len(sentences) > 3:
            key_findings = sentences[3:7]

        key_arguments: list[str] = []
        for s in sentences:
            if re.search(r"(?i)\b(argue|propose|suggest|claim|hypothesis|therefore|furthermore|moreover)\b", s):
                if s not in key_findings and s not in key_arguments and len(s) < 250:
                    key_arguments.append(s)
            if len(key_arguments) >= 4:
                break
        if not key_arguments and len(sentences) > 7:
            key_arguments = sentences[7:10]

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

        lines = [line.strip() for line in cleaned_text.splitlines() if line.strip()]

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

        if not definitions and important_concepts:
            for concept in important_concepts[:3]:
                for sent in re.split(r"(?<=[.!?])\s+", cleaned_text):
                    if concept in sent and len(sent) > 20:
                        definitions.append(TermDefinition(term=concept, definition=sent.strip()))
                        break

        key_points: list[str] = []
        bullet_points = [
            re.sub(r"^[-*•\d+.]\s*", "", line).strip()
            for line in lines
            if re.match(r"^[-*•]\s+", line) and len(line) > 15
        ]
        if bullet_points:
            key_points = bullet_points[:8]
        else:
            for sent in re.split(r"(?<=[.!?])\s+", cleaned_text):
                clean_s = sent.strip()
                if 30 < len(clean_s) < 200 and clean_s not in key_points:
                    key_points.append(clean_s)
                if len(key_points) >= 6:
                    break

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

    def generate_rag_answer(
        self,
        query: str,
        sources: list[RagSourceChunk],
        history: list[tuple[str, str]] | None = None,
    ) -> GroundedRagDraft:
        if not sources:
            return GroundedRagDraft(
                answer="I could not find relevant evidence in this project's processed documents to answer that question.",
                cited_chunk_ids=[],
                grounded=False,
            )

        query_terms = {
            t
            for t in re.findall(r"[a-zA-Z0-9]{3,}", query.lower())
            if t not in {"what", "where", "when", "which", "that", "this", "with", "from", "about", "does", "have", "how"}
        }

        scored: list[tuple[float, RagSourceChunk, str]] = []
        for src in sources:
            sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", src.content.strip()) if s.strip()]
            best_sentence = sentences[0] if sentences else src.content.strip()
            best_overlap = 0
            for sent in sentences:
                sent_terms = set(re.findall(r"[a-zA-Z0-9]{3,}", sent.lower()))
                overlap = len(query_terms & sent_terms)
                if overlap > best_overlap:
                    best_overlap = overlap
                    best_sentence = sent
            rank = (best_overlap * 0.5) + max(0.0, src.similarity_score)
            scored.append((rank, src, best_sentence[:320]))

        scored.sort(key=lambda item: item[0], reverse=True)
        top_similarity = max(src.similarity_score for src in sources)
        has_keyword_overlap = any(
            len(query_terms & set(re.findall(r"[a-zA-Z0-9]{3,}", src.content.lower()))) > 0
            for src in sources
        )

        if not has_keyword_overlap and top_similarity < 0.25:
            return GroundedRagDraft(
                answer="The uploaded papers in this project do not contain sufficient relevant evidence to answer that question.",
                cited_chunk_ids=[],
                grounded=False,
            )

        selected = scored[:3]
        bullet_lines: list[str] = []
        cited_ids: list[int] = []
        for _, src, snippet in selected:
            cite_label = f"{src.document_filename}, p. {src.page_number}" if src.page_number else src.document_filename
            bullet_lines.append(f"- {snippet} [{cite_label}]")
            if src.chunk_id not in cited_ids:
                cited_ids.append(src.chunk_id)

        answer = (
            "Based on the retrieved research passages in this project:\n\n"
            + "\n".join(bullet_lines)
        )
        return GroundedRagDraft(answer=answer, cited_chunk_ids=cited_ids, grounded=True)
