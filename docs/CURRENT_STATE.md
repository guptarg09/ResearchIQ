# ResearchIQ — Current Implementation State

> **Status:** Verified Active State  
> **Last Audit Date:** December 12, 2026  
> **Verification Command:** `.\.venv\Scripts\pytest.exe backend\tests -v` (154 passed in 5.00s across `tests/unit/` and `tests/integration/`)  
> **Frontend Verification:** `npm run lint` (0 warnings, 0 errors across 48 files), `npm run build` (successful Vite production bundle in 1.09s), `node scripts/verify_app_shell.mjs` (39/39 passed)  
> **Related Documents:** [PRODUCT_SPEC.md](PRODUCT_SPEC.md) | [ROADMAP.md](ROADMAP.md) | [TESTING.md](TESTING.md) | [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)

---

## 1. Verified Working Features

The following features have been verified by executing the automated test suite and inspecting active application source code:

### 1.1 Core MVP: Document Summarization & Structured Short Notes
- **Database Persistence & Migrations:**
  - Added nullable `summary` and `structured_notes` JSON columns to `documents` table via Alembic migration `5a335539063f_add_summary_and_notes_to_documents.py`.
  - Preserves transactional atomicity: document chunks, vectors, summary, and structured notes are committed together in a single transaction upon processing completion.
- **AI Intelligence Architecture (`backend/app/ai/`):**
  - `DocumentSummary`: Executive synthesis schema containing `title`, `executive_summary`, `main_topic`, `key_findings`, `key_arguments`, and `conclusions`.
  - `DocumentNotes`: Structured short study notes schema containing `title`, `topic_headings`, `key_points`, `definitions` (`TermDefinition` array), `important_concepts`, and `takeaways`. Strictly differentiated from executive summary.
- **LLM & Embeddings Consolidation (`backend/app/ai/`):**
  - `LLMClient` protocol with `OpenRouterLLMClient` (sole production LLM using `google/gemma-4-26b-a4b-it:free`, `allow_fallbacks: false`, strict `:free` validation) and `LocalExtractiveLLMClient` (strictly restricted to explicit `LLM_PROVIDER=mock` offline test configuration).
  - `EmbeddingService` protocol with `CloudflareEmbeddingService` (sole production embedding provider using `@cf/qwen/qwen3-embedding-0.6b`, 1024-dim normalized vectors). Legacy local `BgeM3EmbeddingService` has been removed.
  - Injectable singleton accessor with `get_llm_client()` and `set_llm_client()` for 100% deterministic test doubles.
  - Domain services: `SummarizationService` ([app/ai/summarizer.py](file:///D:/ResearchIQ/backend/app/ai/summarizer.py)) and `NotesService` ([app/ai/notes.py](file:///D:/ResearchIQ/backend/app/ai/notes.py)).
- **Dedicated & Integrated API Endpoints:**
  - `GET /api/v1/documents/{document_id}`: Returns `DocumentDetailResponse` including metadata, `extracted_text`, `summary`, and `structured_notes`.
  - `GET /api/v1/documents/{document_id}/summary`: Returns validated `DocumentSummarySchema` (returns 409 if in progress, 422 if failed, 404 if not found).
  - `GET /api/v1/documents/{document_id}/notes`: Returns validated `DocumentNotesSchema` (returns 409 if in progress, 422 if failed, 404 if not found).
- **Core Frontend User Workflow (`frontend/src/`):**
  - **Document Detail Page (`DocumentDetailPage.tsx`):**
    - Executive Summary Tab: Highlights narrative overview, primary topic badge, structured key findings, theoretical arguments, and conclusions.
    - Structured Short Notes Tab: Displays important concept tags, glossary of terms and definitions, bulleted key study points, topic outline, and strategic takeaways.
    - Source Content Tab: Raw text viewer with character counter.
    - Live processing state machine with animated indicators, auto-polling, and retry actions.
  - **Documents Management Page (`DocumentsPage.tsx`):**
    - Project switcher dropdown, search filtering by title, and document status indicators.
  - **Upload Flow (`UploadDocumentModal.tsx`):**
    - Drag-and-drop file upload supporting PDF, Markdown, and TXT with instant redirection to document analysis view.
  - **Dashboard Quick Actions (`HomeShellView.tsx`):**
    - Immediate one-click upload and document exploration cards.

### 1.2 Sidebar Feature Integration & Navigation Completion
- **Projects Workspace (`ProjectsPage.tsx`):**
  - List authenticated user's projects with live document counts via `ProjectDocumentCount`.
  - Create new projects via `CreateProjectModal`.
  - Interactive project detail view (`/projects?id=...`) with associated document table, document deletion, and upload shortcuts.
  - In-place project renaming (`EditProjectModal`) wired to `PATCH /api/v1/projects/{project_id}`.
  - Project deletion wired to `DELETE /api/v1/projects/{project_id}` with cascade document removal.
  - Sidebar "Recent Projects" now renders user's live projects dynamically via `useProjects()` instead of hardcoded data.
- **Notes Route (`PlaceholderView`):**
  - The `/notes` route currently mounts `PlaceholderView` (`Upcoming Milestone`). Dedicated `NotesPage.tsx` was rolled back on December 6, 2026; per-document structured short notes remain accessible inside `DocumentDetailPage.tsx`.
- **Semantic Literature Search (`SearchPage.tsx`):**
  - Wired directly to `POST /api/v1/projects/{project_id}/search`.
  - Natural-language query interface with limit control (5, 10, 20, 50).
  - Ranked chunk passage cards with similarity score percentages (`94.2% match`), chunk indexes, character counts, and deep links to source documents.
  - Global `Ctrl+K` keyboard shortcut and search submission in top header.
- **Roadmap Previews (`AIResearchPage.tsx`, `KnowledgeGraphPage.tsx`):**
  - AI Research Assistant and Knowledge Graph navigation links open honest status pages clearly labeled for Milestones 7 & 9, without fake data, and redirect researchers to working Semantic Search and Document Notes.
- **Workspace Settings (`SettingsPage.tsx`):**
  - User identity display (Email, Supabase UUID, PostgreSQL User ID), storage meter, hardware/model specifications, and sign-out controls.

### 1.3 Research Workspace Home View (`HomeShellView.tsx`)
- **Diagnostic Navigation Elimination:**
  - Removed "Diagnostic" navigation link and `/system-status` route from `Header.tsx`, `SettingsPage.tsx`, and `router.tsx`, keeping backend `/health` intact.
- **Simplified Workspace Home (`HomeShellView.tsx`):**
  - Personalized welcome header with quick action triggers (`New Project`, `Upload Document`).
  - Three quick navigation cards for **Research Projects** (`/projects`), **Papers & Summaries** (`/papers`), and **Semantic Search** (`/search`).
  - Live **Your Projects** grid wired to `useProjects()` with empty-state onboarding and direct modals (`CreateProjectModal`, `UploadDocumentModal`).
  - Heavy dashboard stat cards, activity feeds, popular concepts, Theme System / Dark Mode, and `Footer` were rolled back on December 6, 2026 while preserving light-mode tokens (`frontend/src/styles/theme.css`).

### 1.1 Authentication & User Identity (Milestone 1 & ADR-007)
- **JWKS-Based ES256 JWT Verification:** `verify_access_token` in [app/core/security.py](file:///D:/ResearchIQ/backend/app/core/security.py) validates tokens using Supabase's public JWKS endpoint (`{SUPABASE_URL}/auth/v1/.well-known/jwks.json`). Algorithm strictly pinned to `ES256`; rejects `alg:none`, `HS256`, and all other algorithms. Validates signature, expiration (`exp`), issuer (`iss`), audience (`aud`), and subject UUID (`sub`).
- **JWKS Key Caching:** `PyJWKClient` caches JWKS keys for 300 seconds via `@lru_cache`, avoiding a network round-trip on every request.
- **Resilient JWKS Failure Handling:** Network or JWKS connectivity failures return `HTTP 503 Service Unavailable` rather than leaking errors or bypassing verification.
- **Auto-Provisioning Local User:** `get_or_create_user` maps the Supabase UUID to a local integer `User.id` in PostgreSQL.
- **Idempotency & Race Handling:** Repeated requests with the same token reuse the existing local database row. Concurrent creation conflicts are caught via `IntegrityError` rollback and safe user re-querying.
- **Identity Endpoint:** `GET /api/v1/users/me` returns `UserResponse` with `id`, `supabase_user_id`, `email`, and `created_at`.
- **Error Handling:** Unauthenticated requests receive 401; users without email receive 400; internal DB failures receive sanitized 500 without leaking credentials.

### 1.2 Projects Module & Ownership Isolation (Milestone 2)
- **Project CRUD Endpoints:**
  - `POST /api/v1/projects/` creates a project owned by `current_user.id` (201 Created).
  - `GET /api/v1/projects/` returns paginated list of user-owned projects (200 OK).
  - `GET /api/v1/projects/{project_id}` retrieves project details (200 OK).
  - `PATCH /api/v1/projects/{project_id}` updates name/description (200 OK).
  - `DELETE /api/v1/projects/{project_id}` removes project from DB (204 No Content).
- **Tenant Isolation:** A user cannot view, list, update, or delete projects belonging to another user (returns 404 Not Found to prevent existence leakage).
- **Physical Document Cleanup on Project Deletion:** Deleting a project cascades database records and removes all associated physical files from disk with structured warning logs on OSError.
- **Input Validation & Sanitization:** Project names are trimmed of leading/trailing whitespace. Empty or whitespace-only names fail with 422 Unprocessable Entity.

### 1.3 Documents Module & Ingestion Pipeline (Milestone 3 & ADR-008)
- **Upload Endpoint:** `POST /api/v1/projects/{project_id}/documents/upload` accepts `.pdf`, `.txt`, `.md` multipart uploads, saves raw file to `backend/storage/documents/<project_id>/`, creates a DB row with `status: "pending"`, and dispatches background processing via FastAPI `BackgroundTasks`. Returns `201 Created` with `status: "pending"` immediately without blocking client.
- **Upload Guards & Limits:**
  - Bounded chunk streaming enforces a strict size ceiling (`MAX_UPLOAD_SIZE_BYTES`, default 25MB). Files exceeding the limit are rejected immediately with `413 Content Too Large` before buffering into RAM.
  - PDF uploads require valid `%PDF-` magic header signatures; corrupted files or disguised executables are rejected with `400 Bad Request`.
- **Processing Lifecycle & State Machine:**
  - Transition flow: `pending` -> `processing` -> `completed` | `failed`.
  - Atomic task claiming via `DocumentRepository.claim_for_processing` guarantees idempotency and prevents duplicate concurrent execution.
  - Independent database session (`SessionLocal`) in worker task ensures clean separation from the request lifecycle.
- **Extraction & Normalization Pipeline:**
  - PDF extraction via `pypdf`, plain text & Markdown decoding with UTF-8 and Latin-1 fallback.
  - Dedicated text normalization layer in [app/modules/documents/processors/normalizer.py](file:///D:/ResearchIQ/backend/app/modules/documents/processors/normalizer.py): normalizes Unicode (NFKC), unifies line endings to `\n`, strips control characters, collapses excessive blank lines, preserves markdown structure and paragraphs.
  - Empty content detection: validates extracted text and marks documents with no extractable text or non-alphanumeric symbols as `failed` with descriptive `error_message`.
- **Original File Preservation on Failure:** Corrupted documents or extraction failures record user-safe error messages in `Document.error_message`, set `status = "failed"`, and preserve the original physical file on disk for manual inspection or retry.
- **Retry Mechanism:** `POST /api/v1/documents/{document_id}/retry` allows re-triggering processing for failed documents up to a maximum of 3 attempts (`MAX_PROCESSING_RETRIES`). In-progress documents return `409 Conflict`.
- **Document Management Endpoints:**
  - `GET /api/v1/projects/{project_id}/documents/` lists all documents for a project (with deferred `extracted_text`).
  - `GET /api/v1/documents/{document_id}` returns metadata, status, error message, and full extracted text.
  - `GET /api/v1/documents/{document_id}/download` streams raw file from disk (available even if extraction failed).
  - `DELETE /api/v1/documents/{document_id}` deletes DB record and removes physical file from disk.
- **Transactional Consistency:** If database persistence fails during upload, temporary physical files on disk are automatically deleted. Deleting documents purges database records before unlinking physical files.

### 1.4 Architecture Standardization (Pre-Milestone 4)
- **Unified Feature Module Structure:** All three modules (`documents`, `projects`, `users`) adhere strictly to the co-located package structure with `__init__.py`, `models.py`, `schemas.py`, `repository.py`, `service.py`, and `router.py`.
- **Repository Pattern Rollout:**
  - `UserRepository` (`app/modules/users/repository.py`): encapsulates user retrieval by ID, email, and Supabase identity UUID, as well as user entity creation.
  - `ProjectRepository` (`app/modules/projects/repository.py`): encapsulates project creation, tenant-filtered retrieval, user-filtered list, updates, and deletion.
  - `DocumentRepository` (`app/modules/documents/repository.py`): encapsulates document creation, tenant filtering, metadata updates, processing status claims, retry resets (`reset_for_retry`), and retry queries.
- **Service Orchestration Clean Separation:** Services (`UserService`, `ProjectService`, `DocumentService`) no longer execute raw SQLAlchemy queries directly; they delegate all database persistence to repositories while focusing purely on domain logic, validation, file operations, and orchestration.
  - `ProjectService.delete_project`: orchestrates cascading file cleanup, collecting paths from `DocumentRepository`, deleting the DB record, and safely removing physical files.
  - `DocumentService.retry_document_processing`: delegates persistence reset to `DocumentRepository.reset_for_retry`.
- **Model File Standardized:** Replaced legacy singular `model.py` across `projects` and `users` with canonical `models.py`. All callers updated; legacy `model.py` files removed with zero regressions.
- **Security Module Standardized:** Renamed `app/core/auth.py` to `app/core/security.py`, aligning with ADR-007 and target architecture.
- **Repository Hygiene:** Eliminated orphaned horizontal directory `backend/app/schemas/` and moved all diagnostic root scripts to `backend/scripts/`.

### 1.5 Document Chunking Pipeline & Transaction Integrity (Milestones 4 & 4.1)
- **Hierarchical Recursive Text Splitter:** `RecursiveTextSplitter` in [app/modules/chunks/chunkers/recursive.py](file:///D:/ResearchIQ/backend/app/modules/chunks/chunkers/recursive.py) recursively segments normalized text prioritizing paragraph (`\n\n`), line (`\n`), sentence (`. `, `! `, `? `, `; `), and word (` `) boundaries. Default chunk size 1000 characters, overlap 200 characters.
- **Chunk Persistence Model:** `DocumentChunk` entity in [app/modules/chunks/models.py](file:///D:/ResearchIQ/backend/app/modules/chunks/models.py) stores chunks in `document_chunks` table with `chunk_index`, `content`, `character_count`, positional `metadata` (`start_char_idx`, `end_char_idx`), and cascading foreign key to `documents.id`.
- **Unique Constraint & Indexing:** Enforces `UniqueConstraint("document_id", "chunk_index")` and composite index `ix_document_chunks_document_id_chunk_index` guaranteeing deterministic sequential retrieval.
- **Service-Owned Transaction Boundaries (Milestone 4.1):** `ChunkRepository` and `DocumentRepository.update_processing_success` no longer auto-commit. Transaction boundaries are managed at the service layer in `DocumentService.process_document_task`.
- **Atomic Chunk Replacement & Completion:** Chunks are replaced and document status is updated to `completed` within a single atomic database transaction. If chunk insertion fails, the transaction is rolled back, preserving existing chunks without permanent deletion. A document is never marked completed without its corresponding chunks.
- **Clean Failure Isolation:** Failed processing transactions are rolled back completely before failure status is recorded and committed in a separate clean transaction.
- **Cascading Deletion:** Deleting a project or document cascades through PostgreSQL foreign keys and automatically purges all child chunks.

### 1.6 Cloud Free-Tier Embeddings, OpenRouter LLM & pgvector Integration
- **Cloudflare Workers AI Embeddings (`CloudflareEmbeddingService`):** Sole active embedding provider (`EMBEDDING_PROVIDER=cloudflare`, `EMBEDDING_MODEL=@cf/qwen/qwen3-embedding-0.6b`) generating 1024-dimensional L2-normalized dense vectors with identical preprocessing across chunk indexing and query retrieval. Legacy local `BgeM3EmbeddingService` and ML dependencies (`torch`, `transformers`, `sentence-transformers`, `numpy`) have been removed.
- **OpenRouter Free-Tier LLM (`OpenRouterLLMClient`):** Active default (`LLM_PROVIDER=openrouter`, `LLM_MODEL=google/gemma-4-26b-a4b-it:free`, `ALLOW_PAID_MODELS=false`) with `allow_fallbacks=false`, typed HTTP error classification, bounded transient retries, and zero silent fallback to local or paid models. `LocalExtractiveLLMClient` is strictly restricted to explicit `LLM_PROVIDER=mock` test configurations.
- **Embedding Model Isolation & Migrated Live Corpus:** `DocumentChunk.embedding_model` + Search query filtering (`c.embedding_model = :embedding_model`) prevent mixing legacy `BAAI/bge-m3` vectors with `@cf/qwen/qwen3-embedding-0.6b` vectors. Alembic migration `36792ab30053_add_embedding_model_to_document_chunks.py` is **applied (`36792ab30053 (head)`)**, and all `77` existing chunks (`id` 17–93 across `4` documents) have been re-embedded cleanly to `@cf/qwen/qwen3-embedding-0.6b` (`1024` dims) via `backend/scripts/backfill_embeddings.py --reembed`.
- **Dual-Dialect `SafeVector` Type:** [app/db/types.py](file:///D:/ResearchIQ/backend/app/db/types.py) implements `SafeVector(TypeDecorator)`:
  - Under PostgreSQL: Maps to native `pgvector.sqlalchemy.Vector(1024)`.
  - Under SQLite: Serializes `list[float]` transparently to/from JSON for complete in-memory unit test isolation.
  - Strict Validation: Strictly rejects `bool` values (handling Python's `isinstance(True, int)` pitfall), non-finite numbers (`NaN`, `Inf`), overflow values, and incorrect dimensions. Explicitly raises `NotImplementedError` for unsupported database dialects.
- **Pipeline Phase Decoupling:**
  - `ChunkService.prepare_chunks` runs canonical single-pass segmentation once in Phase B.
  - Inference executes in Phase B outside the database transaction, preventing long-running CPU passes from holding open database connections or locks.
  - Chunks, embeddings, extracted text, and completed status commit atomically in Phase C.
  - If inference fails, Phase C is never entered; prior chunks remain untouched and the document is cleanly transitioned to `failed`.
- **Alembic Migration & pgvector Activation:** Migration `9b11144099ae_add_embedding_to_document_chunks.py` added nullable `embedding vector(1024)` to `document_chunks`.
- **Concurrency-Safe Keyset Backfill Utility:** [backend/scripts/backfill_embeddings.py](file:///D:/ResearchIQ/backend/scripts/backfill_embeddings.py) performs bounded batched backfills using disconnected read transactions, out-of-transaction inference, and conditional SQLAlchemy 2.0 `update(DocumentChunk).where(id == chunk_id, embedding.is_(None))`.

### 1.7 Semantic Retrieval Foundation (Milestone 6)
- **Project-Scoped Search Endpoint:** `POST /api/v1/projects/{project_id}/search` in [app/modules/search/router.py](file:///D:/ResearchIQ/backend/app/modules/search/router.py) provides authenticated, project-isolated semantic search across all processed literature in a project workspace.
- **Tenant Ownership Isolation:** Strictly validates project ownership via `ProjectRepository.get_by_id`. Nonexistent projects or projects belonging to other users return `404 Not Found` to prevent resource existence leakage.
- **Input Validation & Result Bounds:**
  - `SearchRequest` schema rejects empty and whitespace-only queries with `422 Unprocessable Entity`.
  - Result `limit` is strictly bounded between 1 and 50 (default 10); invalid bounds return `422 Unprocessable Entity`.
  - `total_results` defined as the count returned within the requested limit (`len(results)`), avoiding expensive full-table sequential counts.
- **Dual-Dialect Semantic Search Engine:** `SearchRepository.search_chunks` in [app/modules/search/repository.py](file:///D:/ResearchIQ/backend/app/modules/search/repository.py):
  - **Native PostgreSQL pgvector:** Executes raw vector similarity query with cosine distance operator `<=>`, secondary deterministic sorting on `c.id ASC`, and chunk filtering (`documents.status = 'completed'`, `c.embedding IS NOT NULL`):
    `ORDER BY (c.embedding <=> :query_vector) ASC, c.id ASC LIMIT :limit`.
  - **SQLite In-Memory Test Equivalence:** Transparently decodes JSON vectors, enforces strict 1024-dimension validation, computes exact vector dot products, and sorts by `(cosine_dist, chunk_id)` for 100% test isolation.
- **Citation-Ready Response Formatting:**
  - Calculates citation similarity score: $\max(0.0, \min(1.0, 1.0 - \text{distance}))$.
  - Each result item returns citation metadata: `document_id`, `document_filename`, `chunk_id`, `chunk_index`, `content`, `character_count`, `metadata`, and `similarity_score`.
  - Raw embedding vectors are excluded from API response payloads.
- **Semantic Verification Script:** [backend/scripts/verify_semantic_search.py](file:///D:/ResearchIQ/backend/scripts/verify_semantic_search.py) exercises `CloudflareEmbeddingService` (`@cf/qwen/qwen3-embedding-0.6b`) against PostgreSQL pgvector with `embedding_model` parity and guaranteed transaction rollback. (Legacy `verify_bge_m3_pgvector.py` has been removed.)

### 1.8 Frontend Foundation & Design System (Frontend Milestone 1)
- **Modern React 19 SPA Architecture:** Initialized SPA at `frontend/` powered by Vite 8 and TypeScript with strict type checking (`strict: true`, `noImplicitAny: true`, `strictNullChecks: true`).
- **Tailwind CSS v4 & Design System Tokens:** Implemented CSS variables and `@theme` tokens in [frontend/src/styles/theme.css](file:///D:/ResearchIQ/frontend/src/styles/theme.css) faithfully reflecting the authoritative visual dashboard reference (primary navy `#172554`, indigo accent `#4F46E5`, surface `#F8FAFC`, background `#FFFFFF`, text `#0F172A`, slate muted `#64748B`, border `#E2E8F0`, rounded radii `10px` to `14px`, and status colors).
- **Vite Proxy & Network Isolation:** Configured dual-proxy routes in [frontend/vite.config.ts](file:///D:/ResearchIQ/frontend/vite.config.ts) forwarding `/api` and `/health` requests to `http://localhost:8000`.
- **API Client & Supabase Client:** Centralized Axios client in [frontend/src/lib/api-client.ts](file:///D:/ResearchIQ/frontend/src/lib/api-client.ts) with bearer token injection, error extraction, and 30-second timeout. Safe Supabase client in [frontend/src/lib/supabase.ts](file:///D:/ResearchIQ/frontend/src/lib/supabase.ts) with validation flags.
- **TanStack Query & State Management:** Configured query client in [frontend/src/app/query-client.ts](file:///D:/ResearchIQ/frontend/src/app/query-client.ts) with 5m `staleTime`, 10m `gcTime`, and 4xx backoff rejection.
- **Base Components & Types:** Implemented foundational UI primitives (`Card`, `Button`, `Badge`) and full TypeScript domain interfaces in [frontend/src/types/index.ts](file:///D:/ResearchIQ/frontend/src/types/index.ts) strictly matching backend FastAPI contracts.
- **Live Diagnostics Foundation View:** Implemented [frontend/src/components/layout/FoundationView.tsx](file:///D:/ResearchIQ/frontend/src/components/layout/FoundationView.tsx) to verify proxy and API connectivity in real time.
- **Verification:** Verified `tsc -b && vite build` builds in 648ms with 0 errors. Verified Vite proxy to FastAPI health endpoint returns `{"status":"healthy"}` and unauthorized endpoints return `401`.

### 1.9 Frontend Authentication & Session Management (Frontend Milestone 2)
- **Supabase Auth Integration & Context Provider:** Implemented `AuthProvider` and `useAuth` hook managing `session`, `user`, `isLoading`, `isAuthenticated`, `error`, `login`, `signup`, `logout`, and profile refresh. Automatically subscribes to `onAuthStateChange` and restores sessions on initial load / page refresh.
- **Dynamic Axios Bearer Token Resolution:** Wires `setAuthTokenResolver` to provide valid JWT access tokens dynamically from Supabase session directly to Axios request headers. Eliminates manual token storage in `localStorage`.
- **Form Validation via Zod & React Hook Form:** Implemented `loginSchema` and `signupSchema` with minimum 8 characters, password confirmation refinement, and custom `createZodResolver` avoiding extra package overhead.
- **Route Guards & Navigation Flow:** Implemented `ProtectedRoute` (redirects unauthenticated users to `/login` with return destination tracking) and `PublicOnlyRoute` (redirects authenticated users away from `/login` and `/signup`).
- **Brand-Aligned UI Pages:** Built `LoginPage` and `SignupPage` with ResearchIQ visual identity tokens, inline field errors, server rejection banners, loading spinners, and email confirmation status handling.
- **Verification & Testing:** Verified 17/17 checks passing in `frontend/scripts/verify_auth_integration.mjs`, 129/129 passing backend tests with zero regressions, and `oxlint` with 0 warnings and 0 errors.

### 1.10 Frontend Application Shell & Responsive Navigation (Frontend Milestone 3)
- **Shared Application Shell:** Implemented `AppLayout` component combining persistent desktop sidebar (`hidden lg:flex lg:w-64`), mobile overlay drawer (`fixed inset-0 z-40 lg:hidden`), top header, and React Router `<Outlet />`.
- **Sidebar Navigation:** Built `Sidebar` mirroring authoritative visual reference with 7 primary navigation links (`Home`, `Projects`, `Papers`, `Search`, `AI Research`, `Knowledge Graph`, `Notes`), active link highlighting, "Recent Projects" list with color dot indicators, upload policy / project count widget (`Max 25 MB / file`), and `Settings` link.
- **Header & Global Controls:** Built `Header` featuring global search bar with `Ctrl + K` badge, notification bell, mobile hamburger menu toggle, and user avatar dropdown displaying initials, user name, local database user ID, and Sign Out action.
- **Route Hierarchy & Diagnostics Decoupling:** Reconfigured `router.tsx` to mount `AppLayout` under `ProtectedRoute` with nested child routes: `/` (`HomeShellView`), `/projects`, `/papers`, `/search`, `/ai-research`, `/knowledge-graph`, `/notes`, `/settings`, and decoupled diagnostic route `/system-status` (`FoundationView`).
- **Automated Verification & Increment 1 Fixes:** Fixed Blob-based authenticated document download in `DocumentDetailPage.tsx` / `features/documents/api.ts`, `ApiError` subclass propagation in `api-client.ts`, `?q=` search auto-execution and `Page X` citation badges in `SearchPage.tsx`, and removal of placeholder storage/profile values. Verified `39/39` checks passing in `frontend/scripts/verify_app_shell.mjs`, `oxlint` with 0 warnings/0 errors, and clean `tsc -b && vite build`.

---

## 2. Incomplete & Planned Features

| Feature Area | Current Status | What Is Missing |
| :--- | :--- | :--- |
| **Document Chunking** | **Implemented (100%)** | Implemented in Milestone 4 and extended with 1-based `page_number` span tracking in revision `c2d7816d2353`. |
| **Vector Embeddings** | **Implemented (100%)** | Consolidated on Cloudflare Workers AI (`CloudflareEmbeddingService`, `@cf/qwen/qwen3-embedding-0.6b`), `SafeVector(1024)`, and `DocumentChunk.embedding_model` isolation. |
| **PostgreSQL `pgvector`**| **Implemented (100%)** | Provisioned with `CREATE EXTENSION IF NOT EXISTS vector`, `VECTOR(1024)` column, and HNSW index `ix_document_chunks_embedding_hnsw` (`vector_cosine_ops`). |
| **Semantic Vector Search**| **Implemented (100%)** | Implemented in Milestone 6 (`POST /api/v1/projects/{project_id}/search`, native pgvector `<=>`, `page_number` + citation metadata formatting). Hybrid lexical-semantic search planned for future. |
| **RAG & Citations** | **Implemented (Increment 2)** | Persistent `conversations` + `conversation_messages` (`7fa8e486a10e`), XML-bounded context assembly (`format_rag_context`), citation guardrail (`RagService`), `/rag/query` + `/conversations` endpoints, and live `AIResearchPage.tsx` chat UI. |
| **Notes & Hybrid Search** | **Planned (Increment 3)** | Auto-generated document study notes work in ingestion; user-authored Notes CRUD (`/notes` uses `PlaceholderView`) and `tsvector` + RRF hybrid search are planned in [ROADMAP.md](ROADMAP.md) Increment 3. |
| **Comparison & Knowledge Graph** | **Planned (Increment 4)** | Paper comparison and concept/entity graph extraction (`KnowledgeGraphPage.tsx` roadmap banner) are planned in [ROADMAP.md](ROADMAP.md) Increment 4. |
| **Asynchronous Workers** | **In-Process (ADR-008)** | PDF extraction, chunking, embedding, and summarization run cleanly via FastAPI `BackgroundTasks` + bounded concurrency semaphore; distributed worker queue deferred to multi-node scaling ([ROADMAP.md](ROADMAP.md) Increment 5). |
| **Frontend UI** | **Core Workspace Live** | Auth, App Shell, Dashboard, Projects, Documents, DocumentDetail (Blob download, Summary, Notes), Semantic Search (`Page X`), and Settings are live; AI Research Chat, Notes CRUD, and Knowledge Graph UIs follow Increments 2–4. |

---

## 3. Known Bugs, Risks & Architectural Debt

### 🔴 High Severity
1. **Test Suite Storage Disk Leakage (Resolved in Remediation Step 1):**
   - Added autouse `isolate_storage` fixture in `backend/tests/conftest.py` using pytest `tmp_path`. Cleaned up 223 residual files in `backend/storage/documents/1/`. Verified zero file leakage.
2. **Network Round-Trip on Every Authenticated Request (Resolved in Remediation Step 5 — ADR-007):**
   - Implemented stateless local HMAC-SHA256 (`HS256`) token signature verification in [backend/app/core/auth.py](file:///D:/ResearchIQ/backend/app/core/auth.py).
   - Reduces verification latency from ~150–350ms to 0.088ms (p50) and removes external Supabase availability dependency.
   - Preserves existing remote verification pipeline as default fallback via `ENABLE_LOCAL_JWT_VERIFICATION` feature flag.
3. **Orphaned Storage Files on Failed Transactions (Resolved in Remediation Step 1):**
   - `DocumentService.upload_document` now wraps repository persistence in `try...except` and automatically deletes physical files if DB insertion fails.

### 🟡 Medium Severity
4. **Requirements Encoding & Incomplete Package List (Resolved in Remediation Step 2):**
   - Converted `backend/requirements.txt` to standard UTF-8. Added pinned declarations for `supabase==2.32.0`, `PyJWT==2.15.1`, `cryptography==50.0.2`, and `email-validator==2.3.0`. Created `backend/requirements-dev.txt` for `pytest==9.1.1` and `httpx==0.28.1`.
5. **Split Settings Configuration & Working Directory Drift (Resolved in Remediation Step 2):**
   - Configured `prepend_sys_path = %(here)s` in `backend/alembic.ini` and normalized `env_file=(".env", "../.env", str(ROOT_ENV_PATH))` in `backend/app/core/config.py`. Created sanitized `.env.example`.
6. **Missing CORS Middleware (Resolved in Remediation Step 3):**
   - Registered `CORSMiddleware` in `backend/app/main.py` using `Settings.CORS_ORIGINS` (defaulting to `http://localhost:5173` and `http://localhost:3000`).
7. **Synchronous File Processing on Event Loop (Resolved in Remediation Step 3):**
   - Refactored `upload_document` to offload CPU-heavy text extraction, disk writes, and database operations to worker thread pools via `run_in_threadpool`.

### 🟢 Low Severity
8. **Deprecated `datetime.utcnow()` Usage (Resolved in Remediation Step 4):**
   - Replaced all deprecated `datetime.utcnow` defaults and `onupdate` hooks across `User`, `Project`, and `Document` models with timezone-aware `lambda: datetime.now(timezone.utc)`. Eliminated 112 deprecation warnings.
9. **Dead Code & Proxy Shims (Resolved in Step 7):**
   - All legacy deprecation bridges and horizontal directories were eliminated.

---

## 4. Test Suite Summary

- **Total Tests:** 129
- **Passed:** 129 (100%)
- **Failed:** 0
- **Warnings:** 1 (Starlette testclient warning)
- **Duration:** 23.66 seconds
- **Test Database:** In-memory SQLite with `StaticPool` (isolated per test function).
- **Test File Storage:** Isolated via temporary pytest directory (`tmp_path`); zero residual disk files.

---

## 5. Repository Checkpoint

- **Git Status:** Workspace `D:\ResearchIQ` is not yet a Git repository (`.git` is absent).
- **Ignored Directory Note:** `details/` is currently unversioned. Ensure `.gitignore` explicitly includes `details/` when `git init` is performed.

---

## 6. Production-Readiness Evaluation & Operational Needs

> [!WARNING]
> **Production Status: NOT Production-Ready.**
> ResearchIQ cannot be marked production-ready merely because it runs locally and passes unit tests. Production readiness requires verified controls across all seven operational dimensions below.

| Operational Dimension | Current Local State | Production Requirement | Status |
| :--- | :--- | :--- | :--- |
| **Testing** | 28 unit/integration tests running in-memory | End-to-end integration tests, load/stress tests, CI automation, test isolation on disk | **Incomplete** |
| **Security** | Auth checked via remote Supabase SDK; basic tenant isolation | Local JWT signature verification, CORS headers, rate limiting, file upload virus scanning, secure cookie handling | **Incomplete** |
| **Configuration** | Distributed `Settings` loading raw `.env` | Centralized `config.py` with environment-specific profiles (dev, test, prod), secrets manager injection | **Incomplete** |
| **Observability** | Standard Uvicorn console printing | Structured JSON logging, Prometheus metrics, distributed tracing (OpenTelemetry), Sentry error reporting | **Missing** |
| **Deployment** | Manual PowerShell `uvicorn` invocation | Docker containerization, multi-stage builds, Gunicorn/Uvicorn process manager, reverse proxy (Nginx/Caddy) | **Missing** |
| **Backups & Recovery** | Local PostgreSQL instance | Automated daily PostgreSQL WAL archiving, point-in-time recovery (PITR), off-site S3 backup replication | **Missing** |
| **Task Execution** | Synchronous file processing in HTTP thread | Out-of-process background worker queue (Celery/Redis) with retries and dead-letter queues | **Missing** |
