import io
import json
import uuid
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from app.ai.exceptions import (
    AIAuthenticationError,
    AIInvalidResponseError,
    AIProviderTimeoutError,
    AIProviderUnavailableError,
    AIQuotaExhaustedError,
    AIRateLimitError,
    PaidModelDisallowedError,
)
from app.ai.llm import (
    DocumentNotes,
    DocumentSummary,
    LocalExtractiveLLMClient,
    OpenRouterLLMClient,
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


def _make_openrouter_response(status_code: int, body, headers: dict[str, str] | None = None):
    import httpx

    return httpx.Response(
        status_code=status_code,
        json=body,
        headers=headers or {},
        request=httpx.Request("POST", "https://openrouter.ai/api/v1/chat/completions"),
    )


def _fake_or_client(handler):
    class _FakeHttpxClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def post(self, url, headers=None, json=None):
            return handler(url, headers, json)

    return _FakeHttpxClient


def test_openrouter_client_success_and_markdown_fence_parsing(monkeypatch):
    """Verify OpenRouterLLMClient parses JSON responses, enforces :free, and disables provider fallbacks."""
    from app.ai.llm import openrouter as or_mod

    mock_payload = {
        "title": "Attention Is All You Need",
        "executive_summary": "Transformers replace recurrence with self-attention.",
        "main_topic": "Deep Learning / Transformers",
        "key_findings": ["Achieves 28.4 BLEU", "Fast training times"],
        "key_arguments": ["Recurrence impedes parallelization", "Self-attention reduces path length"],
        "conclusions": ["Transformers establish state-of-the-art results"],
    }
    captured_requests = []

    def handler(url, headers, payload):
        captured_requests.append((url, headers, payload))
        return _make_openrouter_response(
            200,
            {"choices": [{"message": {"content": f"```json\n{json.dumps(mock_payload)}\n```"}}]},
        )

    monkeypatch.setattr(or_mod.httpx, "Client", _fake_or_client(handler))
    client = OpenRouterLLMClient(api_key="or-test-key", sleep_fn=lambda _s: None)
    summary = client.generate_summary("Some input text", title_hint="Attention")

    assert summary.executive_summary == "Transformers replace recurrence with self-attention."
    assert summary.main_topic == "Deep Learning / Transformers"
    assert len(summary.key_findings) == 2
    assert captured_requests[0][0] == "https://openrouter.ai/api/v1/chat/completions"
    sent_payload = captured_requests[0][2]
    assert sent_payload["model"] == "google/gemma-4-26b-a4b-it:free"
    assert sent_payload["provider"] == {"allow_fallbacks": False}
    assert "models" not in sent_payload


def test_openrouter_client_no_fallback_on_errors_and_malformed_responses(monkeypatch):
    """Verify OpenRouterLLMClient raises typed errors without falling back to LocalExtractiveLLMClient."""
    import httpx
    from app.ai.llm import openrouter as or_mod

    client = OpenRouterLLMClient(api_key="or-test-key", max_retries=2, sleep_fn=lambda _s: None)

    # 1. Authentication failure (no retries)
    monkeypatch.setattr(
        or_mod.httpx,
        "Client",
        _fake_or_client(lambda _u, _h, _p: _make_openrouter_response(401, {"error": {"message": "Invalid key"}})),
    )
    with pytest.raises(AIAuthenticationError):
        client.generate_summary(SAMPLE_RESEARCH_TEXT, title_hint="Attention")

    # 2. Quota / balance exhausted (402, no retries, no paid/local fallback)
    quota_calls = 0

    def quota_handler(_u, _h, _p):
        nonlocal quota_calls
        quota_calls += 1
        return _make_openrouter_response(402, {"error": {"message": "Insufficient credits"}})

    monkeypatch.setattr(or_mod.httpx, "Client", _fake_or_client(quota_handler))
    with pytest.raises(AIQuotaExhaustedError):
        client.generate_summary(SAMPLE_RESEARCH_TEXT, title_hint="Attention")
    assert quota_calls == 1

    # 3. Rate limit bounded retries
    rl_calls = 0

    def rl_handler(_u, _h, _p):
        nonlocal rl_calls
        rl_calls += 1
        return _make_openrouter_response(429, {"error": {"message": "Rate limit exceeded"}})

    monkeypatch.setattr(or_mod.httpx, "Client", _fake_or_client(rl_handler))
    with pytest.raises(AIRateLimitError):
        client.generate_summary(SAMPLE_RESEARCH_TEXT, title_hint="Attention")
    assert rl_calls == 3

    # 4. Timeout bounded retries (never falls back to LocalExtractiveLLMClient)
    to_calls = 0

    def timeout_handler(_u, _h, _p):
        nonlocal to_calls
        to_calls += 1
        raise httpx.ReadTimeout("timeout")

    monkeypatch.setattr(or_mod.httpx, "Client", _fake_or_client(timeout_handler))
    with pytest.raises(AIProviderTimeoutError):
        client.generate_summary(SAMPLE_RESEARCH_TEXT, title_hint="Attention")
    assert to_calls == 3

    # 5. Empty, structural, primitive, multi-element, or malformed JSON responses raise AIInvalidResponseError
    invalid_bodies = [
        "not-a-dict",
        {},
        {"choices": []},
        {"choices": ["not-a-dict"]},
        {"choices": [{"message": {}}]},
        {"choices": [{"message": {"content": None}}]},
        {"choices": [{"message": {"content": ""}}]},
        {"choices": [{"message": {"content": "not valid json"}}]},
        {"choices": [{"message": {"content": json.dumps("primitive-string")}}]},
        {"choices": [{"message": {"content": json.dumps(123)}}]},
        {"choices": [{"message": {"content": json.dumps(True)}}]},
        {"choices": [{"message": {"content": json.dumps(None)}}]},
        {"choices": [{"message": {"content": json.dumps([])}}]},
        {"choices": [{"message": {"content": json.dumps([{"wrong_field": 123}])}}]},
        {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            [
                                {
                                    "title": "A",
                                    "executive_summary": "Summary A",
                                    "main_topic": "Topic A",
                                },
                                {
                                    "title": "B",
                                    "executive_summary": "Summary B",
                                    "main_topic": "Topic B",
                                },
                            ]
                        )
                    }
                }
            ]
        },
        {"choices": [{"message": {"content": json.dumps({"wrong_field": 123})}}]},
    ]
    for bad in invalid_bodies:
        monkeypatch.setattr(
            or_mod.httpx,
            "Client",
            _fake_or_client(lambda _u, _h, _p, b=bad: _make_openrouter_response(200, b)),
        )
        with pytest.raises(AIInvalidResponseError):
            client.generate_summary(SAMPLE_RESEARCH_TEXT, title_hint="Attention")

    # 6. Provider unavailable (503) retries bounded times and raises AIProviderUnavailableError
    unavail_calls = 0

    def unavail_handler(_u, _h, _p):
        nonlocal unavail_calls
        unavail_calls += 1
        return _make_openrouter_response(503, {"error": {"message": "Upstream service unavailable"}})

    monkeypatch.setattr(or_mod.httpx, "Client", _fake_or_client(unavail_handler))
    with pytest.raises(AIProviderUnavailableError):
        client.generate_summary(SAMPLE_RESEARCH_TEXT, title_hint="Attention")
    assert unavail_calls == 3


def test_openrouter_single_element_array_and_rate_limit_backoff(monkeypatch):
    """Verify single-object array unwrapping (schema-validated), Retry-After handling, and 429 distinction."""
    from app.ai.llm import openrouter as or_mod

    valid_summary = {
        "title": "Dense Retrieval Study",
        "executive_summary": "Dense retrieval grounds scientific QA.",
        "main_topic": "Information Retrieval",
        "key_findings": ["Chunk isolation prevents drift"],
        "key_arguments": ["Explicit citations reduce hallucinations"],
        "conclusions": ["Typed errors ensure reliable pipelines"],
    }

    # 1. Single-element array containing a valid schema object succeeds after bounded Retry-After retry
    sleeps: list[float] = []
    attempts = 0

    def retry_then_array_handler(_u, _h, _p):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return _make_openrouter_response(
                429,
                {
                    "error": {
                        "code": 429,
                        "message": "Provider returned error",
                        "metadata": {
                            "provider_name": "Google AI Studio",
                            "limit_source": "upstream_provider_shared_pool",
                            "raw": "temporarily rate-limited upstream",
                        },
                    }
                },
                headers={"Retry-After": "2"},
            )
        return _make_openrouter_response(
            200,
            {"choices": [{"message": {"content": json.dumps([valid_summary])}}]},
        )

    monkeypatch.setattr(or_mod.httpx, "Client", _fake_or_client(retry_then_array_handler))
    client = OpenRouterLLMClient(
        api_key="or-test-key",
        max_retries=2,
        max_retry_delay_seconds=5.0,
        sleep_fn=sleeps.append,
    )
    summary = client.generate_summary(SAMPLE_RESEARCH_TEXT, title_hint="Dense Retrieval")
    assert summary.title == "Dense Retrieval Study"
    assert summary.main_topic == "Information Retrieval"
    assert attempts == 2
    assert sleeps == [2.0]

    # 2. HTTP 429 without Retry-After uses bounded exponential backoff (0.5s, 1.0s)
    exp_sleeps: list[float] = []
    exp_attempts = 0

    def always_429_no_header(_u, _h, _p):
        nonlocal exp_attempts
        exp_attempts += 1
        return _make_openrouter_response(
            429,
            {
                "error": {
                    "code": 429,
                    "message": "Provider returned error",
                    "metadata": {
                        "provider_name": "Google AI Studio",
                        "limit_source": "upstream_provider_shared_pool",
                        "raw": "temporarily rate-limited upstream",
                    },
                }
            },
        )

    monkeypatch.setattr(or_mod.httpx, "Client", _fake_or_client(always_429_no_header))
    exp_client = OpenRouterLLMClient(
        api_key="or-test-key",
        max_retries=2,
        max_retry_delay_seconds=5.0,
        sleep_fn=exp_sleeps.append,
    )
    with pytest.raises(AIRateLimitError) as rl_err:
        exp_client.generate_summary(SAMPLE_RESEARCH_TEXT, title_hint="Dense Retrieval")
    assert exp_attempts == 3
    assert exp_sleeps == [0.5, 1.0]
    assert "Google AI Studio" in str(rl_err.value)

    # 3. Large Retry-After exceeding max_retry_delay_seconds fails fast without blocking
    long_sleeps: list[float] = []
    long_attempts = 0

    def long_retry_after(_u, _h, _p):
        nonlocal long_attempts
        long_attempts += 1
        return _make_openrouter_response(
            429,
            {"error": {"message": "Rate limited"}},
            headers={"Retry-After": "120"},
        )

    monkeypatch.setattr(or_mod.httpx, "Client", _fake_or_client(long_retry_after))
    fast_client = OpenRouterLLMClient(
        api_key="or-test-key",
        max_retries=2,
        max_retry_delay_seconds=5.0,
        sleep_fn=long_sleeps.append,
    )
    with pytest.raises(AIRateLimitError):
        fast_client.generate_summary(SAMPLE_RESEARCH_TEXT, title_hint="Dense Retrieval")
    assert long_attempts == 1
    assert long_sleeps == []

    # 4. Account-level daily quota exhaustion on 429 raises AIQuotaExhaustedError immediately (no retries)
    acct_attempts = 0

    def quota_429(_u, _h, _p):
        nonlocal acct_attempts
        acct_attempts += 1
        return _make_openrouter_response(
            429,
            {"error": {"message": "Rate limit exceeded: free-models-per-day quota exhausted."}},
        )

    monkeypatch.setattr(or_mod.httpx, "Client", _fake_or_client(quota_429))
    with pytest.raises(AIQuotaExhaustedError):
        exp_client.generate_summary(SAMPLE_RESEARCH_TEXT, title_hint="Dense Retrieval")
    assert acct_attempts == 1


def test_openrouter_free_model_policy_guards(monkeypatch):
    from app.ai.exceptions import AIConfigurationError
    from app.core.config import ALLOWED_FREE_LLM_PROVIDERS, settings, validate_free_llm_config

    assert ALLOWED_FREE_LLM_PROVIDERS == {"openrouter", "mock"}

    for bad_model in ("google/gemma-4-26b-a4b-it", "openrouter/auto", "openai/gpt-4o-mini"):
        with pytest.raises(PaidModelDisallowedError):
            OpenRouterLLMClient(api_key="or-test-key", model_name=bad_model)

    with pytest.raises(PaidModelDisallowedError):
        OpenRouterLLMClient(api_key="or-test-key", allow_paid_models=True)

    for legacy_provider in ("openai", "local", "anthropic"):
        with pytest.raises(ValueError):
            validate_free_llm_config(
                provider=legacy_provider,
                model="google/gemma-4-26b-a4b-it:free",
                base_url="https://openrouter.ai/api/v1",
                allow_paid_models=False,
            )
        set_llm_client(None)
        monkeypatch.setattr(settings, "LLM_PROVIDER", legacy_provider)
        with pytest.raises(AIConfigurationError):
            get_llm_client()

    # OpenRouter resolves cleanly with explicit free config
    set_llm_client(None)
    monkeypatch.setattr(settings, "LLM_PROVIDER", "openrouter")
    monkeypatch.setattr(settings, "LLM_MODEL", "google/gemma-4-26b-a4b-it:free")
    monkeypatch.setattr(settings, "LLM_BASE_URL", "https://openrouter.ai/api/v1")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "or-test-key")
    assert isinstance(get_llm_client(), OpenRouterLLMClient)

    # Explicit 'mock' configuration resolves to LocalExtractiveLLMClient
    set_llm_client(None)
    monkeypatch.setattr(settings, "LLM_PROVIDER", "mock")
    assert isinstance(get_llm_client(), LocalExtractiveLLMClient)
    set_llm_client(None)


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

