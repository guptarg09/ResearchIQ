import io
import json
import uuid
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from app.ai.llm import (
    DocumentNotes,
    DocumentSummary,
    LocalExtractiveLLMClient,
    OpenAICompatibleLLMClient,
    TermDefinition,
    get_llm_client,
    set_llm_client,
)
from app.ai.notes import NotesService
from app.ai.summarizer import SummarizationService
from app.api import dependencies
from app.core.security import AuthenticatedUser
from app.modules.documents.service import DocumentService


@pytest.fixture(autouse=True)
def mock_supabase_auth(monkeypatch):
    user_a = AuthenticatedUser(
        id=uuid.UUID("a1111111-1111-4000-8000-111111111111"),
        email="user_a@example.com",
    )
    user_b = AuthenticatedUser(
        id=uuid.UUID("b2222222-2222-4000-8000-222222222222"),
        email="user_b@example.com",
    )

    def mock_verify_access_token(token):
        if token == "token-user-a":
            return user_a
        if token == "token-user-b":
            return user_b
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token",
        )

    monkeypatch.setattr(
        dependencies,
        "verify_access_token",
        mock_verify_access_token,
    )


@pytest.fixture
def auth_user_a():
    return {"Authorization": "Bearer token-user-a"}


@pytest.fixture
def auth_user_b():
    return {"Authorization": "Bearer token-user-b"}


@pytest.fixture
def project_a(client, auth_user_a):
    response = client.post(
        "/api/v1/projects/",
        headers=auth_user_a,
        json={
            "name": "Machine Learning Research",
            "description": "Studies on deep learning and NLP architectures",
        },
    )
    assert response.status_code == 201
    return response.json()


SAMPLE_RESEARCH_TEXT = """
Attention Is All You Need.
Ashish Vaswani, Noam Shazeer, Niki Parmar, Jakob Uszkoreit.

Abstract:
The dominant sequence transduction models are based on complex recurrent or convolutional neural networks.
We propose a new simple network architecture, the Transformer, based solely on attention mechanisms.
Experiments on two machine translation tasks show these models to be superior in quality while being more parallelizable.
Our model achieves 28.4 BLEU on the WMT 2014 English-to-German translation task, improving over existing results.

1. Introduction:
Recurrent models generate a sequence of hidden states. This inherent sequential nature precludes parallelization within training examples.
Attention mechanisms have become an integral part of compelling sequence modeling and transduction models.
The Transformer is defined as a model architecture eschewing recurrence and instead relying entirely on an attention mechanism.

2. Model Architecture:
Self-Attention is defined as an attention mechanism relating different positions of a single sequence in order to compute a representation.
Multi-Head Attention allows the model to jointly attend to information from different representation subspaces.
We argue that self-attention provides significant computational benefits over recurrence.
Therefore, attention mechanisms allow connecting arbitrary positions with minimal operational steps.

3. Results & Findings:
Our results indicate that the Transformer trains significantly faster than architectures based on recurrent or convolutional layers.
The model observed superior translation benchmarks across multiple translation suites.

4. Conclusion:
In conclusion, the Transformer is the first sequence transduction model based entirely on attention.
Future work will investigate applying attention mechanisms to other modalities including audio and image generation.
"""


def test_local_extractive_summary_generation():
    """Verify offline extractive summarization produces valid structured DocumentSummary."""
    client = LocalExtractiveLLMClient()
    summary = client.generate_summary(SAMPLE_RESEARCH_TEXT, title_hint="Attention Is All You Need")

    assert isinstance(summary, DocumentSummary)
    assert summary.title == "Attention Is All You Need"
    assert len(summary.executive_summary) > 20
    assert len(summary.main_topic) > 0
    assert len(summary.key_findings) > 0
    assert len(summary.key_arguments) > 0
    assert len(summary.conclusions) > 0


def test_local_extractive_notes_generation():
    """Verify offline extractive notes generation extracts structured concepts, definitions, and takeaways."""
    client = LocalExtractiveLLMClient()
    notes = client.generate_notes(SAMPLE_RESEARCH_TEXT, title_hint="Attention Is All You Need")

    assert isinstance(notes, DocumentNotes)
    assert notes.title == "Attention Is All You Need"
    assert len(notes.topic_headings) > 0
    assert len(notes.key_points) > 0
    assert len(notes.definitions) > 0
    # Check that definitions have term and definition
    for d in notes.definitions:
        assert isinstance(d, TermDefinition)
        assert len(d.term) > 0
        assert len(d.definition) > 0
    assert len(notes.important_concepts) > 0
    assert len(notes.takeaways) > 0


def test_empty_text_extractive_generation():
    """Verify empty text handles gracefully without exceptions."""
    client = LocalExtractiveLLMClient()
    summary = client.generate_summary("", title_hint="Empty Doc")
    notes = client.generate_notes("", title_hint="Empty Doc")

    assert summary.title == "Empty Doc"
    assert summary.key_findings == []
    assert notes.title == "Empty Doc"
    assert notes.key_points == []


def test_openai_compatible_client_success():
    """Verify OpenAICompatibleLLMClient parses structured responses correctly."""
    mock_payload = {
        "title": "Attention Is All You Need",
        "executive_summary": "Transformers replace recurrence with self-attention.",
        "main_topic": "Deep Learning / Transformers",
        "key_findings": ["Achieves 28.4 BLEU", "Fast training times"],
        "key_arguments": ["Recurrence impedes parallelization", "Self-attention reduces path length"],
        "conclusions": ["Transformers establish state-of-the-art results"],
    }

    client = OpenAICompatibleLLMClient(api_key="test-key")
    with patch.object(client, "_call_chat_completion", return_value=mock_payload):
        summary = client.generate_summary("Some input text", title_hint="Attention")
        assert summary.executive_summary == "Transformers replace recurrence with self-attention."
        assert summary.main_topic == "Deep Learning / Transformers"
        assert len(summary.key_findings) == 2


def test_openai_compatible_client_fallback_on_network_failure():
    """Verify OpenAICompatibleLLMClient falls back to LocalExtractiveLLMClient on network failure."""
    client = OpenAICompatibleLLMClient(api_key="test-key")
    with patch.object(client, "_call_chat_completion", return_value=None):
        summary = client.generate_summary(SAMPLE_RESEARCH_TEXT, title_hint="Attention")
        assert isinstance(summary, DocumentSummary)
        assert len(summary.executive_summary) > 20
        assert len(summary.key_findings) > 0


def test_document_processing_generates_and_persists_summary_and_notes(client, auth_user_a, project_a):
    """
    End-to-end integration test:
    1. Upload document
    2. Background task executes extraction, chunking, embeddings, summarization, notes
    3. Document detail endpoint returns structured summary and notes
    4. Dedicated summary and notes endpoints return structured payloads
    """
    file_bytes = SAMPLE_RESEARCH_TEXT.encode("utf-8")
    file = io.BytesIO(file_bytes)

    upload_res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("transformer_paper.txt", file, "text/plain")},
    )
    assert upload_res.status_code == 201
    doc_id = upload_res.json()["id"]

    # 1. Fetch DocumentDetailResponse
    detail_res = client.get(f"/api/v1/documents/{doc_id}", headers=auth_user_a)
    assert detail_res.status_code == 200
    doc_data = detail_res.json()
    assert doc_data["status"] == "completed"
    assert doc_data["summary"] is not None
    assert doc_data["structured_notes"] is not None

    # Check summary structure
    summary = doc_data["summary"]
    assert "executive_summary" in summary
    assert "main_topic" in summary
    assert isinstance(summary["key_findings"], list)
    assert isinstance(summary["key_arguments"], list)
    assert isinstance(summary["conclusions"], list)
    assert len(summary["key_findings"]) > 0

    # Check notes structure
    notes = doc_data["structured_notes"]
    assert "topic_headings" in notes
    assert "key_points" in notes
    assert "definitions" in notes
    assert "important_concepts" in notes
    assert "takeaways" in notes
    assert len(notes["key_points"]) > 0
    assert len(notes["definitions"]) > 0

    # 2. Fetch dedicated /summary endpoint
    summary_res = client.get(f"/api/v1/documents/{doc_id}/summary", headers=auth_user_a)
    assert summary_res.status_code == 200
    sum_data = summary_res.json()
    assert sum_data["executive_summary"] == summary["executive_summary"]
    assert sum_data["main_topic"] == summary["main_topic"]

    # 3. Fetch dedicated /notes endpoint
    notes_res = client.get(f"/api/v1/documents/{doc_id}/notes", headers=auth_user_a)
    assert notes_res.status_code == 200
    notes_data = notes_res.json()
    assert notes_data["topic_headings"] == notes["topic_headings"]
    assert len(notes_data["definitions"]) == len(notes["definitions"])


def test_tenant_isolation_for_summary_and_notes(client, auth_user_a, auth_user_b, project_a):
    """
    Verify strict tenant isolation:
    User B cannot retrieve User A's document, summary, or notes (returns 404, never 403).
    """
    file_bytes = b"Secret physics paper with unique findings."
    upload_res = client.post(
        f"/api/v1/projects/{project_a['id']}/documents/upload",
        headers=auth_user_a,
        files={"file": ("secret.txt", io.BytesIO(file_bytes), "text/plain")},
    )
    doc_id = upload_res.json()["id"]

    # User B attempts to access User A's document details
    res_doc = client.get(f"/api/v1/documents/{doc_id}", headers=auth_user_b)
    assert res_doc.status_code == 404

    # User B attempts to access User A's summary
    res_sum = client.get(f"/api/v1/documents/{doc_id}/summary", headers=auth_user_b)
    assert res_sum.status_code == 404

    # User B attempts to access User A's notes
    res_notes = client.get(f"/api/v1/documents/{doc_id}/notes", headers=auth_user_b)
    assert res_notes.status_code == 404

