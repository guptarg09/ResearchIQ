# ResearchIQ — Testing Strategy & Test Suite Guide

> **Status:** Active Reference Document  
> **Last Test Run: November 2, 2026 (108 passed, 1 warning in 5.90s)  
> **Related Documents:** [CURRENT_STATE.md](CURRENT_STATE.md) | [ARCHITECTURE.md](ARCHITECTURE.md) | [SETUP.md](SETUP.md) | [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)

---

## 1. Test Architecture & Framework

The automated test suite uses:
- **Test Runner:** `pytest` (v9.1.1)
- **API Client:** FastAPI `TestClient` (Starlette / HTTPX)
- **Database Isolation:** In-memory SQLite with `StaticPool` (SessionLocal monkeypatched)
- **Authentication Isolation:** Fixture monkeypatching of `supabase.auth.get_user`

### Isolation Guarantees
- **Database:** Each test receives a clean in-memory SQLite database session created in [backend/tests/conftest.py](file:///d:/ResearchIQ/backend/tests/conftest.py). Background worker tasks execute against the same in-memory `StaticPool` session. Tests **never** read from or write to the live development PostgreSQL database.
- **Authentication:** Tests bypass live Supabase network calls by monkeypatching `supabase.auth.get_user` to return mock `SimpleNamespace` user objects with deterministic UUIDs.

---

## 2. Test Suite Organization

```text
backend/tests/
├── __init__.py
├── conftest.py             # Global fixtures: db_session, client, mock_supabase_user, isolate_storage
├── test_auth_jwt.py        # 21 tests: ES256 JWT verification, JWKS failure, token attack surface
├── test_chunks.py          # 21 tests: Recursive chunker, boundaries, persistence, cascading, tx integrity
├── test_projects.py        # 15 tests: Project CRUD, validation, tenant ownership isolation, file cleanup
├── test_documents.py       # 43 tests: Ingestion lifecycle, extraction, normalization, retry, failures
└── test_users.py           # 8 tests: Authentication guards, user auto-provisioning, idempotency
```

---

## 3. Verified Runnable Test Commands

All test commands should be run using the virtual environment python/pytest executable from the project root:

```powershell
# 1. Run the entire test suite from the repository root
.\.venv\Scripts\pytest.exe backend\tests -v

# 2. Run with standard output capture disabled (view print statements / logs)
.\.venv\Scripts\pytest.exe backend\tests -v -s

# 3. Run a specific test module
.\.venv\Scripts\pytest.exe backend\tests\test_documents.py -v

# 4. Run a single specific test function
.\.venv\Scripts\pytest.exe backend\tests\test_projects.py -k "test_project_ownership_isolation" -v

# 5. Run tests from within the backend directory
cd backend
..\.venv\Scripts\pytest.exe tests -v
```

---

## 4. Test Coverage Breakdown

### `test_users.py` (8 Tests)
- `test_get_me_without_token_returns_401`: Verifies unauthenticated requests to `/api/v1/users/me` are rejected with HTTP 401.
- `test_get_me_with_invalid_token_returns_401`: Verifies tampered or rejected tokens return 401.
- `test_valid_supabase_identity_resolves_to_local_user`: Verifies `get_or_create_user()` creates a row in PostgreSQL with integer `id`.
- `test_get_me_with_valid_token_returns_user_response`: Verifies serialized response matches `UserResponse` schema.
- `test_repeated_resolution_does_not_create_duplicate_user`: Confirms idempotency; calling `/me` multiple times reuses the same database record.
- `test_db_provisioning_error_handled_safely`: Verifies internal DB errors return 500 without leaking connection strings or stack traces.
- `test_user_without_email_rejected_safely`: Verifies users without email addresses are rejected with 400 Bad Request.

### `test_projects.py` (12 Tests)
- `test_project_routes_require_authentication`: Confirms all project endpoints (`GET`, `POST`, `PATCH`, `DELETE`) require Bearer tokens.
- `test_create_project_success`: Verifies project creation with name and description.
- `test_create_project_validation_failure`: Verifies empty name returns 422 Unprocessable Entity.
- `test_list_projects`: Verifies pagination and listing of user's own projects.
- `test_get_project_by_id`: Verifies single project retrieval.
- `test_get_nonexistent_project_returns_404`: Verifies requesting non-existent ID returns 404.
- `test_update_project`: Verifies updating name and description via `PATCH`.
- `test_delete_project`: Verifies project deletion returns 204.
- `test_project_ownership_isolation`: **Critical Security Test** — Verifies that User B cannot read, list, update, or delete User A's project (returns 404).

### `test_documents.py` (21 Tests)
- `test_upload_text_document_success`: Verifies `.txt` upload, text extraction, page count = 1.
- `test_upload_markdown_document_success`: Verifies `.md` upload and markdown text extraction.
- `test_upload_empty_file_fails`: Verifies empty files are rejected with 400 Bad Request.
- `test_upload_unsupported_file_fails`: Verifies `.exe` and unsupported formats are rejected with 400.
- `test_upload_to_nonexistent_project_fails`: Verifies uploading to missing project returns 404.
- `test_upload_to_other_users_project_forbidden`: Verifies User B cannot upload documents into User A's project.
- `test_list_documents`: Verifies listing all documents within a project.
- `test_list_documents_other_user_forbidden`: Verifies User B cannot list User A's project documents.
- `test_get_document_detail_with_extracted_text`: Verifies retrieval of full extracted text.
- `test_get_other_users_document_forbidden`: Verifies User B cannot view User A's document details.
- `test_download_document_success`: Verifies file download streams byte-for-byte identical content.
- `test_delete_document_success`: Verifies document deletion removes database row and physical file.

---

## 5. Identified Testing Gaps & Action Items

1. **Storage Path Pollution (High Priority):**
   - *Problem:* `test_documents.py` executes `upload_document()` which writes real files into `backend/storage/documents/1/` on the developer's machine during test runs (55 files accumulated).
   - *Remedy (Milestone 0):* Add a `tmp_path` fixture in `conftest.py` that overrides `DocumentService.get_storage_path` during testing.
2. **Untested Root and Health Endpoints:**
   - `GET /` and `GET /health` in `app/main.py` currently have no automated tests. Add smoke tests in `test_main.py`.
3. **Real PDF Ingestion Testing:**
   - Current tests exercise plain text and markdown bytes. A fixture with a minimal valid multi-page PDF byte payload should be added to verify `extract_pdf_content()` in automated test runs.
4. **Deprecation Warnings:**
   - Pytest currently outputs 80 warnings regarding `datetime.datetime.utcnow()`. Models should be updated to `datetime.datetime.now(datetime.UTC)` to achieve a 0-warning baseline.

---

## 6. Mandatory Agent Testing Protocol

All AI coding agents working on ResearchIQ must observe the following testing invariants:

1. **Test-First or Test-With Behavior:** Every code change affecting an endpoint, service, repository, or schema must include new or updated tests.
2. **Empirical Reporting:** When running tests, agents must execute the exact command (`.\.venv\Scripts\pytest.exe backend\tests -v`) and provide the real output. Never fabricate test results or suppress failures.
3. **Disclosure of Unrunnable Tests:** If an integration test requires live external services (e.g. live Supabase instance or paid LLM APIs) and cannot be executed, explicitly state: *"This test could not be run locally because it requires live cloud credentials."* Never claim unverified tests pass.
4. **Complete Test Isolation:** Automated tests must never write persistent files to `backend/storage/` or interact with the live PostgreSQL database. All state must be discarded upon test completion.
