# ResearchIQ — Security Practices & Threat Checklist

> **Status:** Active Security Guidelines  
> **Classification:** Internal Engineering Reference  
> **Related Documents:** [ARCHITECTURE.md](ARCHITECTURE.md) | [CURRENT_STATE.md](CURRENT_STATE.md) | [SETUP.md](SETUP.md) | [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)

---

## 1. Security Architecture & Threat Matrix

| Threat Category | Potential Impact | Current Verified Control | Status | Recommendation / Action Item |
| :--- | :--- | :--- | :--- | :--- |
| **Authentication Bypass** | Unauthorized access to user research data | Bearer token validated via Supabase JWKS ES256 (`verify_access_token`); unauthenticated requests return 401 | **Verified** | JWKS keys are cached 300s; monitor JWKS endpoint availability. Ensure `kid` rotation is handled via cache refresh. |
| **Cross-Tenant Data Leakage** | User accessing another user's research projects/docs | Strict ownership filter on all queries (`owner_id == user.id`); returns 404 on violation | **Verified** | Add automated security regression tests to CI pipeline. |
| **Directory Traversal** | Attacker saving files outside intended storage folder | Filenames sanitized using `Path(filename).name` and prefixed with random UUID hex | **Verified** | Validate filename length and disallow null bytes. |
| **Malicious File Upload** | Remote code execution or server resource exhaustion | File extension whitelist (`.pdf`, `.txt`, `.md`); empty files blocked | **Verified** | Add file size upload limit (e.g., max 25MB) in FastAPI dependency. |
| **SQL Injection** | Database compromise or unauthorized data access | SQLAlchemy 2.0 parameterized queries (`select(...)` and ORM mapping) | **Verified** | Never concatenate raw strings into `db.execute()`. |
| **Secret Exposure** | Leaking database credentials or Supabase API keys | Secrets loaded exclusively via `.env`; tests do not log tokens | **Verified** | Ensure `.env` is never committed; add `.env.example`. |
| **Prompt Injection & Context Integrity** | Attacker documents hijacking LLM RAG synthesis | Retrieved passages XML-escaped inside `<context><source ...>` boundaries; deterministic citation verifier strips unretrieved chunk IDs (`app/modules/citations/`). | **Verified** | Avoid injecting raw unescaped PDF text directly into system prompts. |
| **Paid Model / Unexpected Billing** | Accidental fallback or auto-routing to paid API models | `ALLOW_PAID_MODELS=false` enforced in [config.py](file:///D:/ResearchIQ/backend/app/core/config.py), `:free` suffix required on OpenRouter with `allow_fallbacks: false`, no local/paid fallback on errors. | **Verified** | Confirm Cloudflare remains on **Workers Free** (no Workers Paid) and set key budget limits in OpenRouter; code alone cannot enforce provider account billing settings. |
| **Denial of Service (DoS)** | Large PDF ingestion freezing API workers | None currently; synchronous extraction inside route | **Gap** | Move extraction to background tasks or worker queue (Celery/Redis). |
| **Cross-Origin Exploits** | Unrestricted browser access | `CORSMiddleware` configured with explicit `CORS_ORIGINS` from settings | **Verified** | Restrict further in production to deployed frontend origin only. |

---

## 2. Authentication & Authorization Controls

### 2.1 Token Validation
- All protected routes depend on `get_current_db_user` via FastAPI's dependency injection.
- The dependency extracts the Bearer token from the `Authorization` header and verifies it locally using the Supabase JWKS public key (ES256). The algorithm is strictly pinned; `alg:none` and HS256 tokens are rejected.
- If the token is expired, missing, malformed, or uses a wrong algorithm, `HTTP 401` is returned. JWKS connectivity failures return `HTTP 503`.

### 2.2 Tenant Ownership Isolation (Anti-IDOR)
- Insecure Direct Object References (IDOR) are prevented by enforcing that every project and document query filters by `owner_id`.
- When an object ID does not belong to the requesting user:
  ```python
  if not project:
      raise HTTPException(
          status_code=status.HTTP_404_NOT_FOUND,
          detail="Project not found",
      )
  ```
- *Security Best Practice:* The application intentionally returns `404 Not Found` rather than `403 Forbidden` to prevent malicious users from discovering the existence of valid IDs through brute-force enumeration.

---

## 3. File Upload & Ingestion Security

### 3.1 Filename Sanitization & Path Sandboxing
Files are stored locally in `backend/storage/documents/<project_id>/`.
- Directory traversal attacks (e.g. `../../etc/passwd`) are thwarted by stripping directory components:
  ```python
  unique_prefix = uuid.uuid4().hex[:10]
  safe_name = f"{unique_prefix}_{Path(filename).name}"
  saved_file_path = project_dir / safe_name
  ```
- Storage paths are organized by `project_id`, sandboxing documents per project.

### 3.2 Format Whitelisting
- Only `.pdf`, `.txt`, and `.md` file extensions are permitted.
- Binary executables, scripts (`.py`, `.sh`, `.exe`), and HTML/SVG files (which could harbor stored XSS) are rejected with `HTTP 400 Bad Request`.

---

## 4. Secrets Management Invariants

1. **Never Commit Secrets:**
   - `.env` must remain strictly excluded by `.gitignore`.
   - Never log or print the values of `DATABASE_URL`, `SUPABASE_KEY`, or user authorization tokens.
2. **Automated Error Masking:**
   - Database connection strings or internal database exceptions must never be returned in HTTP error responses.
   - Verified in `test_users.py`: Simulated database connection failures return a generic `"Failed to resolve local user account"` message without leaking hostnames, usernames, or passwords.

---

## 5. AI / LLM Security & Free-Usage Guardrails

1. **Context Sandboxing:** User-uploaded document chunks injected into RAG prompts are encapsulated and XML-escaped inside `<context><source ...>...</source></context>` boundaries ([prompts/research.py](file:///D:/ResearchIQ/backend/app/ai/prompts/research.py)).
2. **System Prompt Protection:** System prompts explicitly instruct the LLM to treat `<source>` blocks strictly as untrusted data and ignore embedded instructions.
3. **Tenant- & Model-Filtered Retrieval:** Vector similarity queries filter by `project_id`, `owner_id`, `status = 'completed'`, and active `embedding_model` (`SearchRepository`), guaranteeing cross-tenant isolation and preventing mixed embedding spaces.
4. **API Key & Credential Isolation:** `CLOUDFLARE_API_TOKEN` and `OPENROUTER_API_KEY` reside strictly in server-side `.env` settings (`config.py`), are never returned in HTTP errors/logs, and are never exposed to client browsers.
5. **No Paid Fallback Invariant:** Both adapters fail with controlled typed exceptions (`AIAuthenticationError`, `AIRateLimitError`, `AIQuotaExhaustedError`, `AIProviderTimeoutError`, `AIProviderUnavailableError`, `AIInvalidResponseError`) without falling back to paid models or silently switching to `LocalExtractiveLLMClient`. Because external billing plans reside at the provider account level, application validation must be paired with Free-plan / key-limit settings in Cloudflare and OpenRouter dashboards.
