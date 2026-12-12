# ResearchIQ — Changelog

All notable changes to the ResearchIQ project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Planned
- Hybrid lexical + vector search (`tsvector` + RRF) and personal Research Notes CRUD (Increment 3).
- Multi-paper comparison and Knowledge Graph exploration (Increment 4).

## [0.18.2] - 2026-12-12 — OpenRouter JSON Array Parsing & Rate-Limit Reliability

### Fixed
- **OpenRouter Single-Object Array Unwrapping (`backend/app/ai/llm/openrouter.py`):** Safely supports unwrapping a 1-element JSON list (`[{...}]`) returned by `google/gemma-4-26b-a4b-it:free` via Google AI Studio only when `len(parsed) == 1 and isinstance(parsed[0], dict)` and immediately schema-validated against Pydantic (`DocumentSummary`, `DocumentNotes`, `GroundedRagDraft`); multi-element arrays, empty arrays, primitives, and malformed JSON continue raising `AIInvalidResponseError`.
- **Bounded Rate-Limit & `Retry-After` Handling:** Added HTTP `Retry-After` parsing (seconds and HTTP-date), strict bounded retry delay (`LLM_MAX_RETRY_DELAY_SECONDS=5.0` failing fast without blocking if exceeded), retry count cap (`max_retries <= 5`), and explicit distinction between upstream shared-pool 429 limits (`AIRateLimitError`) and account-level quota exhaustion (`AIQuotaExhaustedError`).

### Verified
- Live OpenRouter HTTP `200 OK` check succeeded with `google/gemma-4-26b-a4b-it:free` (`Google AI Studio`, `cost: 0`, `allow_fallbacks: false`), returning a schema-validated `DocumentSummary` (`154` backend tests passing in `5.00s`).

## [0.18.1] - 2026-12-12 — AI Provider Consolidation & Legacy Cleanup

### Removed
- **Legacy BGE-M3 Implementation & Heavy ML Dependencies:** Removed `backend/app/ai/embeddings/bge_m3.py`, legacy `verify_bge_m3_pgvector.py`, `"local"` embedding factory branch, `BGE_M3_MODEL_PATH`/`EMBEDDING_DEVICE`/`EMBEDDING_MAX_CONCURRENCY`, legacy `LLM_MODEL_NAME`/`LLM_API_KEY` config aliases, and unused ML dependencies (`numpy`, `torch`, `transformers`, `sentence-transformers`, `tokenizers`, `safetensors`) from `backend/requirements.txt`.

### Changed
- **Strict Provider Consolidation:** Restricted `ALLOWED_FREE_EMBEDDING_PROVIDERS` to `{"cloudflare"}` (`@cf/qwen/qwen3-embedding-0.6b`, 1024 dims) and consolidated generative LLM production routing on `OpenRouterLLMClient` (`google/gemma-4-26b-a4b-it:free`, `allow_fallbacks: false`), retaining `LocalExtractiveLLMClient` solely for explicit `LLM_PROVIDER=mock` offline testing.
- **Scripts, UI Labels & Tests:** Updated `verify_semantic_search.py` to populate `embedding_model` and updated stale BGE-M3 references across `search/router.py`, `backfill_embeddings.py`, frontend UI pages (`HomeShellView.tsx`, `DocumentDetailPage.tsx`, `SearchPage.tsx`, `SettingsPage.tsx`), `test_embeddings.py`, `test_summarization.py`, and `docs/`.

## [0.18.0] - 2026-12-12 — Free-Tier Cloud AI Provider Integration (Cloudflare + OpenRouter)

### Added
- **Typed AI Provider Exceptions (`backend/app/ai/exceptions.py`):** Added `AIProviderError`, `PaidModelDisallowedError`, `AIConfigurationError`, `AIAuthenticationError`, `AIRateLimitError`, `AIQuotaExhaustedError`, `AIProviderTimeoutError`, `AIProviderUnavailableError`, and `AIInvalidResponseError`.
- **Cloudflare Workers AI Embeddings Adapter (`backend/app/ai/embeddings/cloudflare.py`):** Implemented `CloudflareEmbeddingService` for free-tier `@cf/qwen/qwen3-embedding-0.6b` (1024-dim normalized vectors, symmetric query/document preprocessing, bounded retries for transient errors, immediate failure on auth/quota exhaustion).
- **OpenRouter Free-Tier LLM Adapter (`backend/app/ai/llm/openrouter.py`):** Implemented `OpenRouterLLMClient` for `google/gemma-4-26b-a4b-it:free` with strict `:free` validation, `allow_fallbacks: false`, bounded transient retries, and zero silent local/paid fallback.
- **Embedding Model Isolation & Migration (`36792ab30053`):** Added `DocumentChunk.embedding_model`, model-scoped retrieval filtering in `SearchRepository`, `--reembed` support in `backend/scripts/backfill_embeddings.py`, and applied non-destructive migration `36792ab30053_add_embedding_model_to_document_chunks.py` before re-embedding all `77` stored chunks (`id` 17–93) to `@cf/qwen/qwen3-embedding-0.6b`.

### Changed
- **Configuration & `.env.example`:** Updated `backend/app/core/config.py` and `.env.example` with `EMBEDDING_PROVIDER=cloudflare`, `LLM_PROVIDER=openrouter`, `ALLOW_PAID_MODELS=false` validators; removed legacy `backend/app/ai/llm/openai.py`.
- **Tests & Verification:** Updated `conftest.py` (`isolate_ai_providers`), removed duplicate `backend/tests/test_rag.py`, and added mocked Cloudflare, OpenRouter, free-policy guardrail, NFKC preprocessing, `embedding_model` required check, model-isolation search, and E2E cloud ingestion/RAG tests (`154` backend tests passing in `8.37s`).

## [0.17.1] - 2026-12-08 — Backend Package & Test Structure Alignment

### Changed
- **Database Vector Type Relocation:** Moved `SafeVector` from `backend/app/core/types.py` to `backend/app/db/types.py`.
- **AI Subpackage Modularization:** Split `backend/app/ai/llm.py` and `backend/app/ai/embeddings.py` into clean subpackages (`app/ai/llm/{base,local,openai,factory}.py`, `app/ai/embeddings/{base,bge_m3,factory}.py`, `app/ai/prompts/{research,summarization}.py`) with package `__init__.py` re-exports.
- **Modular RAG Separation:** Separated `conversations/` (`models`, `schemas`, `repository`, `service`, `router`), `citations/` (`schemas`, `service`), and `rag/` (`retriever`, `context_builder`, `prompt_builder`, `schemas`, `service`, `router`) with zero schema or endpoint changes.
- **Test Hierarchy:** Reorganized `backend/tests/` into `tests/unit/` (`test_auth_jwt.py`, `test_chunks.py`, `test_embeddings.py`, `test_summarization.py`) and `tests/integration/` (`test_main.py`, `test_users.py`, `test_projects.py`, `test_documents.py`, `test_search.py`, `test_rag.py`); `146` tests passing.

## [0.17.0] - 2026-12-07 — Core Grounded RAG & Persistent Conversations

### Added
- **RAG Synthesis & Prompt Boundaries:** Extended `LLMClient`, `LocalExtractiveLLMClient`, and `OpenAICompatibleLLMClient` in `backend/app/ai/llm.py` with XML-escaped `<context><source ...>` prompt formatting (`format_rag_context`) and `generate_rag_answer`.
- **Persistent Conversations Module (`backend/app/modules/rag/`):** Added `Conversation` and `ConversationMessage` entities, Alembic migration `7fa8e486a10e`, tenant-isolated `RagRepository`, `RagService` deterministic citation verification + insufficient-evidence refusal, and REST endpoints (`POST /api/v1/projects/{project_id}/rag/query`, `/conversations`).
- **Frontend AI Research Chat Workspace:** Added `frontend/src/features/rag/{api.ts,hooks.ts}`, RAG TypeScript contracts in `types/index.ts`, and replaced the static roadmap placeholder in `frontend/src/pages/ai-research/AIResearchPage.tsx` with a live multi-turn workspace and clickable `[filename, p. X]` document citations.
- **Tests:** Added `backend/tests/test_rag.py` (6 integration/unit suites covering auth, empty-project refusal, verified page citations, fabricated-citation stripping, XML prompt-injection boundary escaping, multi-turn history, cross-project/cross-user `404` isolation, and cascade delete); `146` backend tests passing, `oxlint` 0 errors/warnings across 48 files, `tsc -b && vite build` clean, `39/39` shell checks passing.

## [0.16.0] - 2026-12-07 — Pre-RAG Stabilization & Citation Foundation

### Fixed
- **Backend Packaging & Portability:** Added `httpx==0.28.1` to `backend/requirements.txt`, replaced hardcoded Windows `BGE_M3_MODEL_PATH` with dynamic `Path.home()` resolution in `backend/app/core/config.py`, stripped null bytes from uploaded filenames, and removed 7 unused imports across backend modules.
- **Database Migration Bootstrap & Vector Indexing:** Added PostgreSQL `CREATE EXTENSION IF NOT EXISTS vector` guards in migrations `9b11144099ae` and `c2d7816d2353`, plus HNSW cosine similarity index `ix_document_chunks_embedding_hnsw` on `document_chunks.embedding`.
- **Authenticated Document Download & API Error Handling (Frontend):** Replaced unauthenticated `window.open` download in `DocumentDetailPage.tsx` with Blob fetch via `apiClient` (`documentsApi.downloadDocument`), and introduced `ApiError extends Error` in `api-client.ts` so `err instanceof Error` preserves server messages.
- **Shell UI Accuracy (Frontend):** Removed hardcoded user name heuristics in `Header.tsx` and `HomeShellView.tsx`, static unread indicator dot in `Header.tsx`, and placeholder `2.4 GB / 10 GB` storage widgets in `Sidebar.tsx` and `SettingsPage.tsx`.

### Added
- **End-to-End `page_number` Tracking:** Multi-page PDF and text character spans (`extract_pdf_pages` / `ExtractionResult.page_spans`), chunk page assignment (`DocumentChunk.page_number`, `ChunkData.page_number`), Alembic migration `c2d7816d2353`, search API `SearchResultItem.page_number`, and `SearchPage.tsx` `Page X` badge + `?q=` auto-search support.
- **Tests:** Added `backend/tests/test_main.py`, `test_multipage_pdf_assigns_chunk_page_numbers`, and `test_search_returns_chunk_page_number` (140 backend tests passing; 39/39 frontend shell checks passing).

## [0.15.0] - 2026-12-06

### Removed
- **Selective Frontend Rollback (Preserving Backend & Core Workspace):**
  - Removed standalone Notes Explorer page (`frontend/src/pages/notes/NotesPage.tsx`).
  - Removed Theme System / Dark Mode infrastructure (`ThemeContext.tsx`, `theme-context-base.ts`, `useTheme.ts`, `ThemeToggle.tsx`, anti-FOUC inline script in `index.html`, `@custom-variant dark` in `index.css`, `.dark` CSS block in `theme.css`, and `dark:` utility classes across UI components and preserved pages).
  - Removed `Footer.tsx` from `AppLayout.tsx`.
  - Removed heavy dashboard widgets (4 stat cards, activity feed, popular concepts, AI hero card, research tip) and unused `useAllDocuments` hook in `features/documents/hooks.ts`.

### Changed
- **Preserved Backend & Core Frontend Modules:**
  - Kept backend and PostgreSQL database unchanged at Alembic head `5a335539063f` (including BGE-M3 embeddings, semantic search, summarization, and structured notes APIs).
  - Kept frontend Auth (`LoginPage`, `SignupPage`), App Shell (`AppLayout`, `Sidebar`, `Header`), `ProjectsPage`, `DocumentsPage`, `DocumentDetailPage`, `SearchPage`, `SettingsPage`, `AIResearchPage`, and `KnowledgeGraphPage` (updated `/notes` CTA to `/papers`).
  - Simplified `HomeShellView.tsx` to a light-mode welcome, quick-actions, and projects overview view.
  - Mounted `PlaceholderView` at `/notes` in `router.tsx`.

### Verified
- `oxlint` passes with **0 warnings and 0 errors** across 47 files.
- `tsc -b && vite build` compiles cleanly in 886ms.
- `node frontend/scripts/verify_app_shell.mjs` passes **39/39 tests**.
- Backend pytest test suite passes **136/136 tests** in 76.95s.

## [0.14.0] - 2026-11-03

### Added
- **Theme System (Light Mode & Dark Mode):**
  - **CSS Custom Property Tokens (`src/styles/theme.css`):** Comprehensive token architecture for light (`:root`) and dark (`.dark`) themes with semantic tokens for background, card surfaces, text hierarchy, borders, dividers, and accents.
  - **Tailwind CSS v4 Dark Variant Integration:** Added `@custom-variant dark (&:where(.dark, .dark *));` in `src/index.css` enabling standard `dark:*` modifier utility classes across the application.
  - **Anti-FOUC Synchronization:** Inline pre-hydration script in `index.html` preventing theme flash by synchronously reading `localStorage` or `matchMedia('(prefers-color-scheme: dark)')` before the DOM renders.
  - **State Management & Hook:** Created `ThemeProvider` in `src/context/ThemeContext.tsx`, `theme-context-base.ts`, and `useTheme()` hook managing reactive theme toggling and DOM class synchronization.
  - **Accessible Theme Toggle Component (`ThemeToggle.tsx`):** Sun and Moon icons with smooth rotation animation, `aria-label`, tooltip hints, and keyboard focus states. Integrated into `Header.tsx`, user dropdown menu, and authentication screens (`LoginPage.tsx`, `SignupPage.tsx`).
  - **Complete Dark Theme UI Coverage:** Converted all application surfaces to high-contrast dark styles (`#0B0F19`, `#111827`, `#0D1322`):
    - Application Shell, Sidebar, Header, User Menu.
    - User Dashboard (`HomeShellView.tsx`): Greeting salutation, metric cards, projects grid, papers table, quick actions, right-panel feed, concept pills, research tip box.
    - Projects Workspace (`ProjectsPage.tsx`, `CreateProjectModal.tsx`, `EditProjectModal.tsx`).
    - Documents & Document Details (`DocumentsPage.tsx`, `DocumentDetailPage.tsx`, `UploadDocumentModal.tsx`): Summary, structured notes, concept glossaries, empirical findings, and raw code viewer.
    - Structured Notes Explorer (`NotesPage.tsx`).
    - Semantic Search (`SearchPage.tsx`).
    - Workspace Settings (`SettingsPage.tsx`).
    - Roadmap Previews (`AIResearchPage.tsx`, `KnowledgeGraphPage.tsx`).
    - Authentication Screens (`LoginPage.tsx`, `SignupPage.tsx`).
- **Professional Responsive Footer (`Footer.tsx`):**
  - Responsive multi-column layout docked at bottom of `AppLayout.tsx`.
  - Brand identity section with ResearchIQ logo and mission summary.
  - Active workspace navigation links (Home, Projects, Research Papers, Semantic Search, Structured Notes, Workspace Settings).
  - System and research tools links (AI Assistant Milestone 7, Knowledge Graph Milestone 9).
  - Dynamic copyright year derived safely outside render lifecycle.
  - Technology attribution acknowledging FastAPI, PostgreSQL pgvector, and BGE-M3.

### Verified
- `oxlint` passes with **0 warnings and 0 errors** across 53 files.
- `tsc -b && vite build` successfully generates production bundle in 1.86s.
- `node frontend/scripts/verify_app_shell.mjs` passes **39/39 tests**.
- Backend pytest test suite passes **136/136 tests**.

## [0.13.0] - 2026-11-03

### Removed
- **Diagnostic Navigation Item & System Status Page:**
  - Removed "Diagnostic" navigation link (`/system-status`) from the top header navigation and user dropdown.
  - Removed Diagnostics Console button from Settings page (`SettingsPage.tsx`).
  - Removed `/system-status` route from `router.tsx` and safely deleted `FoundationView.tsx`.
  - Backend `/health` check preserved for system and gateway health monitoring.

### Added
- **Production Research Workspace Dashboard (`HomeShellView.tsx`):**
  - Implemented high-fidelity dashboard matching the authoritative visual reference (`media_1793626233584_cb444c1f.jpg`).
  - **Dynamic Welcome Header:** Context-aware time-of-day greeting (`Good morning, {name} 👋`), workspace purpose summary, and quick action buttons (`+ New Project`, `Upload Documents`).
  - **Real Key Statistics Cards:** 4 live metric cards (Projects, Papers, Notes, Conversations) with active weekly change indicators (`↑ X this week`), computed reactively from active user data without mock or fabricated statistics.
  - **"Your Projects" Section:** Responsive project grid displaying document counts (`X papers • Y notes`), relative timestamps, and one-click navigation to project papers.
  - **"Recent Papers" Table:** Clean document table displaying filename, file format, size, colored project badge tags, relative time, and direct view links.
  - **Quick Action Tiles:** 3 intuitive shortcuts for Quick Search (`/search`), Ask AI (`/ai-research`), and Upload Document (`UploadDocumentModal`).
  - **Right Column Panel:**
    - Dark AI Hero Card: "Explore your research with AI" with glowing card visuals and "Start AI Research >" button.
    - Recent Activity: Live feed chronologically aggregating document uploads, note additions, and project creation.
    - Popular Concepts: Topic tags linking directly to pre-filtered semantic search queries.
    - Research Tip: Best practices prompt box.
  - **Empty States:** Clear onboarding guidance and action triggers for first-time researchers with zero projects or documents.
  - **Cross-Document Query Hook:** Added `useAllDocuments(projects)` in `features/documents/hooks.ts` to aggregate papers across user projects with automatic polling for in-progress uploads.

### Verified
- Automated test suite passes **136/136 tests** in 40.57s.
- Frontend linter passes with **0 warnings and 0 errors** across 48 files.
- Production build `tsc -b && vite build` succeeds with zero errors.
- App shell test suite `verify_app_shell.mjs` passes **39/39 tests**.

### Added
- **Sidebar Feature Integration & Navigation Completion:**
  - **Projects Module Integration (`ProjectsPage.tsx`):**
    - Full user project listing with real-time document counts via `ProjectDocumentCount`.
    - Project creation modal (`CreateProjectModal.tsx`) integrated with `POST /api/v1/projects/`.
    - Interactive project detail view (`/projects?id=...`) showing project metadata, associated document table, delete controls, and quick search.
    - Project editing and renaming (`EditProjectModal.tsx`) wired to `PATCH /api/v1/projects/{project_id}`.
    - Project deletion with cascade cleanup wired to `DELETE /api/v1/projects/{project_id}`.
    - Dynamic "Recent Projects" in sidebar rendering real projects from `useProjects()`.
  - **Structured Notes Explorer (`NotesPage.tsx`):**
    - Persistent study notes interface consuming `structured_notes` generated during document processing.
    - Project and source document selection filters.
    - Live search filtering concepts, definitions glossary, study points, topic headings, and takeaways.
    - Source document deep-links directing to `/documents/{id}`.
  - **Semantic Literature Search (`SearchPage.tsx`):**
    - Connected `POST /api/v1/projects/{project_id}/search` with 1024-dimensional BGE-M3 query vector generation and cosine distance nearest-neighbor retrieval.
    - Natural-language search interface with configurable limit (5-50), match score percentages, chunk content excerpt cards, and clickable document citations.
    - Integrated global `Ctrl+K` keyboard shortcut and search submission in top header.
  - **Roadmap & Navigation Integrity:**
    - AI Research Assistant (`AIResearchPage.tsx`) and Knowledge Graph (`KnowledgeGraphPage.tsx`) clearly labeled for Milestones 7 & 9 without fake mock nodes or simulated agent responses.
    - Workspace Settings (`SettingsPage.tsx`) displaying verified Supabase identity, local user ID, storage meter, hardware specs, and sign-out controls.
    - Replaced all placeholders in `router.tsx`; 100% of sidebar navigation items lead to functional, authenticated pages.
  - **Quality Verification:**
    - `oxlint` passes with **0 warnings and 0 errors** across 49 files.
    - `tsc -b && vite build` compiles cleanly in 968ms.
    - Full backend test suite passes **136/136 tests** in 43.05s.

## [0.11.0] - 2026-11-02

### Added
- **Core MVP: Document Summarization & Structured Short Notes:**
  - **Database Schema & Migrations:** Created Alembic migration `5a335539063f_add_summary_and_notes_to_documents.py` adding `summary` (JSON) and `structured_notes` (JSON) nullable columns to `documents` table in PostgreSQL and SQLite.
  - **AI Intelligence Layer (`backend/app/ai/`):**
    - `DocumentSummary` Pydantic model (`title`, `executive_summary`, `main_topic`, `key_findings`, `key_arguments`, `conclusions`).
    - `DocumentNotes` Pydantic model (`title`, `topic_headings`, `key_points`, `definitions` with `TermDefinition` objects, `important_concepts`, `takeaways`). Strictly differentiated from summary.
    - Protocol `LLMClient` with `OpenAICompatibleLLMClient` (httpx-based) and `LocalExtractiveLLMClient` (zero-network, offline heuristic extractive NLP engine guaranteeing 100% test isolation without paid API keys).
    - Domain services: `SummarizationService` (`backend/app/ai/summarizer.py`) and `NotesService` (`backend/app/ai/notes.py`).
  - **Document Processing Integration (`DocumentService.process_document_task`):**
    - Phase B now executes summarization and short notes generation outside database transactions.
    - Phase C atomically commits chunks, BGE-M3 embeddings, executive summary, and structured notes together in a single database transaction.
  - **API Endpoints (`app/modules/documents/router.py`):**
    - Updated `GET /api/v1/documents/{document_id}` to return `DocumentDetailResponse` including structured `summary` and `structured_notes`.
    - Added `GET /api/v1/documents/{document_id}/summary` returning `DocumentSummarySchema`.
    - Added `GET /api/v1/documents/{document_id}/notes` returning `DocumentNotesSchema`.
  - **Frontend Core MVP Workflow:**
    - `DocumentDetailPage.tsx`: 3-tab document intelligence viewer displaying Executive Summary (narrative, topic badge, key findings list, arguments, conclusions), Structured Short Notes (concept tags, definitions glossary, bulleted study points, topic outline, takeaways), and Source Text Content. Features live processing state machine, animated indicators, auto-polling, and retry actions.
    - `DocumentsPage.tsx`: Full document and literature explorer with project switcher dropdown, search filtering, status indicators, and delete/retry controls.
    - `UploadDocumentModal.tsx`: Drag-and-drop document upload supporting PDF, TXT, MD with instant redirection to document analysis.
    - `CreateProjectModal.tsx`: Project creation dialog.
    - Connected quick actions in `HomeShellView.tsx` directly into the document workflow.
  - **Test Suite & Verification:** Added 7 automated tests in `backend/tests/test_summarization.py`. All 136 backend tests pass in 31.41s. Frontend passes `oxlint` with 0 warnings/0 errors and builds cleanly in Vite.

## [0.10.0] - 2026-11-02

### Added
- **Frontend Milestone 3: Application Shell & Responsive Navigation:**
  - **Shared Application Shell (`AppLayout.tsx`):** Built outer responsive layout container hosting the persistent desktop sidebar, mobile overlay drawer, top header, and React Router `<Outlet />` content area.
  - **Left Sidebar Navigation (`Sidebar.tsx`):** Implemented branded navigation strictly matching the authoritative visual reference. Features 7 primary navigation links (`Home`, `Projects`, `Papers`, `Search`, `AI Research`, `Knowledge Graph`, `Notes`), active state styling (`#EEF2FF` pill / `#4F46E5`), "Recent Projects" list with color dot indicators, storage quota progress card (`2.4 GB / 10 GB`), and `Settings` link.
  - **Top Application Header (`Header.tsx`):** Implemented global search bar with placeholder and `Ctrl + K` shortcut badge, notification bell, and user profile avatar dropdown displaying user initials, display name, database user ID, gateway diagnostics link, and Sign Out action.
  - **Mobile Responsive Drawer:** Implemented mobile hamburger trigger, backdrop overlay, and animated slide-over drawer with close button.
  - **Route Nesting Hierarchy (`router.tsx`):** Configured `<ProtectedRoute>` wrapping `<AppLayout>` with nested child routes: `/` (`HomeShellView`), `/projects`, `/papers`, `/search`, `/ai-research`, `/knowledge-graph`, `/notes`, `/settings`, and decoupled diagnostic route `/system-status` (`FoundationView`).
  - **Empirical Verification:** Created and executed `frontend/scripts/verify_app_shell.mjs` verifying all 45 automated tests pass, `oxlint` passes with 0 warnings/0 errors, and TypeScript build compiles with 0 errors.

### Added
- **Frontend Milestone 2: Authentication & Session Management:**
  - **Supabase Auth Provider & Context:** Created `src/context/auth-context-base.ts`, `src/context/AuthContext.tsx`, and `src/context/useAuth.ts` managing `session`, `user`, `isLoading`, `isAuthenticated`, `error`, `login`, `signup`, `logout`, and auto-refresh profile.
  - **Dynamic Axios Token Resolution:** Integrated `setAuthTokenResolver` in `src/lib/api-client.ts` to attach fresh Supabase Bearer JWT tokens dynamically to outgoing requests. Completely eliminated manual token storage in `localStorage`.
  - **Backend Contract Synchronization:** Connected `GET /api/v1/users/me` profile synchronization, auto-provisioning PostgreSQL user IDs and validating ES256 JWKS tokens against FastAPI.
  - **Form Validation with Zod:** Created `src/lib/auth-validation.ts` implementing `loginSchema`, `signupSchema` (with minimum 8 characters, password confirmation matching), and lightweight `createZodResolver` adapter for `react-hook-form`.
  - **Reusable Form Inputs:** Created `src/components/ui/Input.tsx` with forwardRef support, floating focus ring, password visibility toggle, left/right icons, and accessible error message slots.
  - **Authentication Screens:** Created `src/pages/auth/LoginPage.tsx` and `src/pages/auth/SignupPage.tsx` adhering to the ResearchIQ design tokens (navy `#172554`, indigo `#4F46E5`, `#F8FAFC` background, rounded `[14px]` cards, inline error alerts, and email confirmation notices).
  - **Route Protection & Redirection:** Created `src/components/auth/ProtectedRoute.tsx` (redirects unauthenticated users to `/login` preserving intended destination) and `src/components/auth/PublicOnlyRoute.tsx` (redirects authenticated users away from auth screens).
  - **Automated Verification Script:** Created `frontend/scripts/verify_auth_integration.mjs` executing 17 automated tests covering schema validation, live Supabase rejection, rate limiting, backend 401 handling, and dynamic token propagation.
  - **Code Quality:** Verified `oxlint` passes with **0 warnings and 0 errors** across all 25 frontend files, and `tsc -b && vite build` completes with 0 errors in 558ms.

## [0.8.0] - 2026-11-02

### Added
- **Frontend Milestone 1: Frontend Foundation & Design System:**
  - **Tooling & Architecture:** Initialized modern React 19 + TypeScript + Vite 8 SPA inside `frontend/` with strict mode (`strict: true`, `noImplicitAny: true`, `strictNullChecks: true`).
  - **Styling & Design Tokens:** Configured Tailwind CSS v4 with `@tailwindcss/vite` and established design token variables in `frontend/src/styles/theme.css` matching the authoritative visual dashboard specification (primary `#172554`, brand accent `#4F46E5`, surface `#F8FAFC`, background `#FFFFFF`, text `#0F172A`, slate muted `#64748B`, border `#E2E8F0`, semantic green `#16A34A`, amber `#F59E0B`, red `#DC2626`, rounded radii `10px` to `14px`).
  - **Dependencies Installed:** Added `react-router-dom` v7, `axios` v1.21, `@supabase/supabase-js` v2.118, `@tanstack/react-query` v5.105, `react-hook-form` v7.91, `zod` v4.6, and `lucide-react` v1.66.
  - **Vite Network Proxy:** Configured dual-proxy rules in `frontend/vite.config.ts` mapping `/api` to `http://localhost:8000` and `/health` to `http://localhost:8000/health`.
  - **API Client & Supabase Client:** Created centralized Axios instance in `frontend/src/lib/api-client.ts` with 30s timeout, auth token resolver, multipart support, and typed error handling. Created safe Supabase client in `frontend/src/lib/supabase.ts`.
  - **Base UI Component Library:** Created initial reusable components (`Card`, `Button`, `Badge`) aligned with the design tokens.
  - **Live Diagnostics Foundation View:** Implemented `frontend/src/components/layout/FoundationView.tsx` with dynamic backend health probe and API proxy verification.
  - **TypeScript Domain Types:** Created full TypeScript schemas in `frontend/src/types/index.ts` strictly mirroring FastAPI backend models (`User`, `Project`, `DocumentItem`, `DocumentDetail`, `SearchRequest`, `SearchResponse`).
  - **Sanitized Environment:** Configured `frontend/.env.example` and git-ignored `frontend/.env`. Verified production build `tsc -b && vite build` succeeds with zero errors in < 1 second.

### Added
- **Milestone 6: Semantic Retrieval Foundation:**
  - **Authenticated Search Endpoint:** Implemented `POST /api/v1/projects/{project_id}/search` in `backend/app/modules/search/router.py` registered in `backend/app/api/router.py`.
  - **Request & Response Schemas:** Created `SearchRequest`, `SearchResultItem`, and `SearchResponse` in `backend/app/modules/search/schemas.py`. Enforces non-empty, non-whitespace queries (rejecting empty with HTTP 422), limits results between 1 and 50 (default 10), and defines `total_results = len(results)` without costly sequential counts. Excludes raw vector embeddings from response payloads.
  - **Dual-Dialect Search Repository:** Implemented `SearchRepository` in `backend/app/modules/search/repository.py`:
    - Native PostgreSQL pgvector branch: Executes `SELECT <=> distance` ordered by `(c.embedding <=> :query_vector) ASC, c.id ASC LIMIT :limit`, filtering strictly on `documents.project_id = :project_id`, `documents.status = 'completed'`, and `c.embedding IS NOT NULL`.
    - SQLite in-memory fallback: Deserializes JSON vectors, verifies strict 1024-dimension constraints, computes exact cosine similarity via dot product, and sorts by `(cosine_dist, chunk_id)` for deterministic test equivalence.
  - **Domain Search Service:** Implemented `SearchService.search_project_literature` in `backend/app/modules/search/service.py`:
    - Validates project ownership via canonical `ProjectRepository.get_by_id`, returning HTTP 404 for nonexistent or unauthorized projects (preventing existence leakage).
    - Generates 1024-dimensional normalized query embeddings via `BgeM3EmbeddingService.embed_query`.
    - Computes citation-ready similarity score: $\max(0.0, \min(1.0, 1.0 - \text{distance}))$.
    - Returns structured citation metadata (`document_id`, `document_filename`, `chunk_id`, `chunk_index`, `content`, `character_count`, `metadata`, `similarity_score`).
  - **Live Verification Script:** Created `backend/scripts/verify_semantic_search.py` verifying real BGE-M3 query inference, native PostgreSQL pgvector cosine similarity ranking, multi-tenant isolation, uncompleted document filtering, and clean transaction rollback with zero database leakage.
  - **Automated Test Suite Expansion:** Created `backend/tests/test_search.py` with 9 comprehensive tests covering authentication, tenant isolation (404), empty/whitespace query rejection (422), limit bounds (422), empty project zero results, completed/embedding filters, deterministic tie-breaking, embedding service failure handling (500), and repository scoring/validation equivalence. Full test suite expanded to **129 passing tests** (100% pass rate).

## [0.6.0] - 2026-11-02

### Added
- **Milestone 5.3: Offline BGE-M3 Embedding Integration & Native pgvector Persistence:**
  - **Machine Learning Dependencies:** Pinned and installed `pgvector==0.5.1`, `numpy==2.5.4`, `torch==2.15.0+cpu`, `transformers==5.22.1`, `sentence-transformers==6.2.0`, `tokenizers==0.23.3`, and `safetensors==0.8.0` in `.venv` and `backend/requirements.txt`.
  - **Dialect-Aware SafeVector Type:** Created `backend/app/core/types.py` implementing `SafeVector(TypeDecorator)` supporting native `pgvector.sqlalchemy.Vector(1024)` on PostgreSQL and `JSON()` on SQLite. Strictly rejects `bool` values, non-finite values (`NaN`, `Inf`), overflow values, and incorrect dimensions, and raises `NotImplementedError` for unsupported database dialects.
  - **Offline BGE-M3 Embedding Service:** Created `backend/app/ai/embeddings.py` providing `EmbeddingService` protocol and `BgeM3EmbeddingService` loading cached weights offline (`local_files_only=True`) on CPU. Guarded with bounded concurrency `threading.Semaphore(settings.EMBEDDING_MAX_CONCURRENCY)`.
  - **Database Migration:** Created and applied Alembic migration `9b11144099ae_add_embedding_to_document_chunks.py` adding nullable `embedding vector(1024)` to `document_chunks`.
  - **Decoupled Chunking Pipeline:** Updated `ChunkService` to separate canonical `prepare_chunks` from transactional `persist_chunks_for_document`, ensuring single-pass chunking.
  - **Pipeline Phase Integration:** Structured `DocumentService.process_document_task` to generate embeddings in Phase B outside database transactions and commit chunks with embeddings atomically in Phase C.
  - **Concurrency-Safe Keyset Backfill Utility:** Created `backend/scripts/backfill_embeddings.py` using disconnected read transactions, out-of-transaction inference, and conditional SQLAlchemy 2.0 `update(DocumentChunk).where(id == chunk_id, embedding.is_(None))`.
  - **Live Verification Script:** Created `backend/scripts/verify_bge_m3_pgvector.py` testing live BGE-M3 CPU inference, PostgreSQL 18.6 pgvector insertion, cosine similarity operator (`<=>`), and clean transaction rollback.
  - **Test Suite Expansion:** Added `backend/tests/test_embeddings.py` with 12 tests covering vector validation, dialect rejection, SQLite JSON round-trip, model loading guards, bounded concurrency, service injection, and rollback on inference failure. Test suite expanded to **120 passing tests** (100% pass rate).

## [0.5.1] - 2026-11-02

### Changed
- **Milestone 4.1: Database Transaction Integrity Refactor:**
  - **Eliminated Repository Auto-Commits:** Refactored `ChunkRepository.create_many` and `ChunkRepository.delete_by_document_id` to use `db.flush()` instead of `db.commit()`, shifting transaction ownership to the service/workflow layer.
  - **Atomic Chunk Replacement:** Refactored `ChunkService.create_chunks_for_document` to stage entities in memory, execute chunk deletion, and stage replacement chunks within the caller's active transaction without committing between steps.
  - **Atomic Document Completion:** Refactored `DocumentRepository.update_processing_success` to flush instead of auto-committing. Structured `DocumentService.process_document_task` into four distinct phases:
    - *Phase A (Claim):* Atomically claims the document and commits `status = "processing"` immediately for concurrency isolation.
    - *Phase B (Prepare):* Performs disk verification, file reading, text extraction, normalization, and chunk data generation in memory without holding a database transaction.
    - *Phase C (Final Transaction):* Replaces chunks and updates document status to `completed` in a single atomic transaction. Rolls back completely on any failure, restoring old chunks and discarding partial changes.
    - *Phase D (Failure Recording):* Records sanitized processing failure in a separate, clean transaction after Phase C rollback.
  - **Reliable Worker Session Cleanup:** Ensured `session.rollback()` and `session.close()` are consistently invoked across all error paths and in `finally:`.
  - **Expanded Test Suite:** Added 6 targeted transaction integrity tests in `backend/tests/test_chunks.py` covering chunk replacement rollback, document completion failure rollback, atomic success commit, failure recording separation, retry idempotency, and concurrent worker claim prevention. Test suite expanded to **108 passing tests** (100% pass rate).

## [0.5.0] - 2026-11-02

### Added
- **Milestone 4: Document Chunking Pipeline:**
  - **Recursive Text Segmentation Algorithm:** Implemented `RecursiveTextSplitter` in `backend/app/modules/chunks/chunkers/recursive.py` with hierarchical separators (`\n\n`, `\n`, `. `, `! `, `? `, `; `, ` `) preserving paragraph and sentence boundaries, character offsets, and configurable chunk size (default 1000) and overlap (default 200).
  - **Chunk Persistence Model & Schema:** Created `DocumentChunk` entity (`document_chunks` table) with `chunk_index`, `content`, `character_count`, JSON `metadata`, foreign key cascading to `documents.id`, composite index, and uniqueness constraint on `(document_id, chunk_index)`. Created Pydantic `ChunkResponse` and `ChunkCreate`.
  - **Repository & Service Layers:** Created `ChunkRepository` (bulk create, delete by document, ordered query) and `ChunkService` (orchestration, retry replacement idempotency).
  - **Ingestion Pipeline Integration:** Updated `DocumentService.process_document_task` to automatically chunk extracted normalized text before marking document `completed`. Failure during chunking sets `status = "failed"` with descriptive diagnostics.
  - **Database Migration:** Generated and applied linear Alembic migration `13b084f768d2_create_document_chunks_table.py`.
  - **Comprehensive Test Suite:** Added `backend/tests/test_chunks.py` with 15 tests covering empty/whitespace text, boundary preservation, overlap correctness, Unicode/multilingual support, configuration validation, retry idempotency, and cascading deletion. Total test suite expanded to **102 passing tests** (100% pass rate).

## [0.4.1] - 2026-11-02

### Changed
- **Architecture Standardization & Repository Pattern Rollout:**
  - Standardized module file naming across all domain packages: replaced legacy singular `model.py` in `projects` and `users` with canonical `models.py`, matching `documents/models.py`.
  - Implemented `ProjectRepository` in `backend/app/modules/projects/repository.py` providing static persistence methods: `create`, `get_by_id`, `get_all_by_owner`, `update`, and `delete`.
  - Implemented `UserRepository` in `backend/app/modules/users/repository.py` providing static persistence methods: `get_all`, `get_by_id`, `get_by_email`, `get_by_supabase_id`, and `create`.
  - Refactored `ProjectService` and `UserService` to delegate all direct SQLAlchemy query execution (`select`, `add`, `commit`, `refresh`, `delete`) to their respective repositories.
  - Moved project deletion orchestration and cascading physical file cleanup from `projects/router.py` into `ProjectService.delete_project`.
  - Encapsulated document retry persistence in `DocumentRepository.reset_for_retry` and refactored `DocumentService.retry_document_processing`.
  - Renamed `backend/app/core/auth.py` to canonical `backend/app/core/security.py`, updating dependencies and test suite imports.
  - Removed orphaned legacy directory `backend/app/schemas/` and unreferenced `auth.py`.
  - Moved diagnostic root scripts to `backend/scripts/` and removed accidental command-named file `python check_jwt_header.py`.
  - Maintained top-level functional shims and service signatures for complete backward compatibility across all existing endpoints and tests.
  - Updated all internal callers (`dependencies.py`, `router.py`, `conftest.py`, `env.py`, `test_users.py`, `test_auth_jwt.py`, `test_documents.py`, `test_projects.py`).
  - Cleaned up package `__init__.py` files across all three modules to prevent circular import cascades with `dependencies.py` and router registrations.
  - Verified full test suite passes cleanly with zero regressions (87 passing tests).

## [0.4.0] - 2026-11-02

### Added
- **Milestone 3: Document Ingestion Pipeline & Background Processing Lifecycle (ADR-008):**
  - **Asynchronous Background Ingestion:** Configured FastAPI `BackgroundTasks` in `upload_document` endpoint. Upload saves the file, commits a `Document` record in `status="pending"`, and returns `HTTP 201 Created` immediately with `status: "pending"` without blocking client.
  - **Processing State Machine:** Implemented atomic status transitions (`pending` -> `processing` -> `completed` | `failed`). Worker claims document via `claim_for_processing` preventing duplicate or concurrent execution.
  - **Independent Database Session:** Background task worker creates its own scoped `SessionLocal()` and closes it reliably outside request lifecycle.
  - **Text Normalization Layer:** Created [app/modules/documents/processors/normalizer.py](file:///D:/ResearchIQ/backend/app/modules/documents/processors/normalizer.py) implementing Unicode normalization (NFKC), line-ending normalization (`\r\n` -> `\n`), non-printable control character removal, excessive newline collapsing (preserving paragraph structure), and content validation.
  - **Structured Extraction Result:** Defined `ExtractionResult` dataclass returning extracted text, page count, metadata, `is_success`, and sanitized `error_message`.
  - **Failure Handling & Original File Preservation:** When extraction fails (corrupted PDF, unreadable stream, or no extractable text), `status` is set to `"failed"`, sanitized diagnostics are stored in `Document.error_message`, and the original physical file on disk is preserved and remains downloadable via `GET /documents/{id}/download`.
  - **Retry Mechanism:** Added `POST /api/v1/documents/{document_id}/retry` allowing re-triggering background processing for failed documents up to `MAX_PROCESSING_RETRIES` (3). Rejects retries with `HTTP 409 Conflict` if currently in `processing` status.
  - **Database Migration:** Generated and applied Alembic revision `809719f789d0` adding `error_message` (`Text`, nullable), `processing_attempts` (`Integer`, default 0), and `last_processed_at` (`DateTime`, nullable). Explicitly migrated legacy records from `status='processed'` to `'completed'`.
  - **Automated Verification:** Added 12 new comprehensive tests in `backend/tests/test_documents.py` covering text normalization, validation rejection, PDF extraction, blank/scanned PDF handling, corrupted PDF failure, empty extractable text, missing physical file handling, atomic claim deduplication, retry lifecycle, retry limit enforcement, and cross-user retry rejection. Full suite expanded from 68 to **80 passing tests** (100% pass rate).
  - **Processor Sub-package Refactoring (Option 2):** Extracted `ExtractionResult` and `process_document_content()` into dedicated module [`app/modules/documents/processors/extraction.py`](file:///D:/ResearchIQ/backend/app/modules/documents/processors/extraction.py). Maintained clean public API in `processors/__init__.py`. Enforced explicit unsupported file extension rejection (no silent fallback). Ensured text normalization precedes content validation. Added 7 targeted unit tests expanding suite to **87 passing tests**.
  - **Storage Reconciliation Tool:** Created `backend/scripts/reconcile_storage.py` for detecting missing physical files and orphaned storage artifacts.

---

## [0.3.14] - 2026-10-31

### Changed
- **Authentication Redesigned to ES256 JWKS (ADR-007 Revision):**
  - Replaced symmetric HS256 local-secret verification with asymmetric ES256 JWKS verification in `backend/app/core/auth.py`.
  - `verify_access_token` now uses `PyJWKClient` to fetch Supabase's public JWKS endpoint (`{SUPABASE_URL}/auth/v1/.well-known/jwks.json`) and verify token signatures using the correct EC P-256 public key matched by `kid`.
  - Algorithm strictly pinned to `["ES256"]`; tokens signed with `alg:none`, `HS256`, or any other algorithm are rejected with `HTTP 401`.
  - JWKS client is cached via `@lru_cache(maxsize=1)` with `cache_jwk_set=True` and `lifespan=300` seconds, avoiding a network round-trip per request.
  - `PyJWKClientConnectionError` and `PyJWKClientError` surface as `HTTP 503 Service Unavailable` rather than masking the failure with 401.
  - Removed `ENABLE_LOCAL_JWT_VERIFICATION` feature flag and `SUPABASE_JWT_SECRET` from `Settings` and `.env.example`; these are no longer required.
  - Removed `supabase.auth.get_user` remote verification fallback path from `backend/app/api/dependencies.py`; all verification is now local using the public key.
  - `HTTPBearer` changed to `auto_error=False` to enable a descriptive 401 with `WWW-Authenticate` header rather than a FastAPI auto-error 403.

### Verified
- Real JWKS connectivity confirmed: `{SUPABASE_URL}/auth/v1/.well-known/jwks.json` returns HTTP 200 with 1 ES256 key (`kty=EC`, `alg=ES256`, `crv=P-256`, `use=sig`).
- Full regression suite: **62 passed, 0 failed, 1 deprecation warning** (2.40s).
- Alembic check: **No new upgrade operations detected** (schema is current).

### Test Suite Changes
- `test_auth_jwt.py`: Expanded from 17 to 21 tests; all now use `MockJWKSClient` + locally-generated ES256 keys; no live network calls.
- Total test count increased from 58 to 62.

---
## [0.3.13] - 2026-10-27

### Added
- **Local JWT Signature Verification (Audit Remediation Step 5 — ADR-007):**
  - **Symmetric HS256 Local Verifier:** Implemented pure cryptographic token verifier `verify_access_token` in `backend/app/core/auth.py` strictly pinned to `HS256` HMAC-SHA256 via `PyJWT`. Enforces signature validation, future expiration (`exp`) with 60s clock skew leeway, issuer check (`iss == f"{SUPABASE_URL}/auth/v1"`), audience check (`aud == "authenticated"`), and RFC 4122 subject UUID parsing.
  - **Zero-Trust Identity Mapping:** Rejects `alg: "none"`, unexpected algorithms, expired tokens, tampered signatures, and invalid/missing subjects with `HTTP 401 Unauthorized`. Safely handles missing email claims by passing `email=None` to `get_current_db_user`, which preserves the `HTTP 400 Bad Request` contract.
  - **Controlled Feature Flag Rollout:** Added `ENABLE_LOCAL_JWT_VERIFICATION` (default `False`) and `SUPABASE_JWT_SECRET` (`SecretStr | None = None`) to `Settings`. Local verification requires explicit opt-in; startup validation fails fast (`ValidationError`) if enabled without an adequate secret (minimum 32 characters).
  - **Operational Rollback Preservation:** Preserved existing remote `supabase.auth.get_user(token)` path in `backend/app/api/dependencies.py`. If remote verification encounters DNS or network failures, it catches exceptions and safely rejects authentication with `HTTP 401` without leaking credentials or bypassing verification.
  - **Performance Optimization:** Pure signature and claims verification latency reduced to **0.088 ms (p50)** and **0.145 ms (p95)**, eliminating 150–350ms of blocking network round-trip time per authenticated request.
  - **Automated Security Verification:** Added 17 targeted positive and negative security tests in `backend/tests/test_auth_jwt.py` using a dedicated test secret (`TEST_JWT_SECRET`). Full test suite expanded to 58 passing tests (100% pass rate).

---

## [0.3.12] - 2026-10-27

### Fixed
- **Model Cleanliness & ORM Query Optimization (Audit Remediation Step 4):**
  - **Timezone-Aware UTC Timestamps (Task A):**
    - Replaced all deprecated `datetime.utcnow` defaults and `onupdate` handlers with `lambda: datetime.now(timezone.utc)` across `User` (`backend/app/modules/users/model.py`), `Project` (`backend/app/modules/projects/model.py`), and `Document` (`backend/app/modules/documents/models.py`).
    - Eliminated all 112 `DeprecationWarning: datetime.datetime.utcnow() is deprecated` warnings from pytest test runs (77 in `test_documents.py`, 31 in `test_projects.py`, 4 in `test_users.py`).
    - Preserved existing database column types (`DateTime`) and verified zero Alembic schema drift (`No new upgrade operations detected`).
    - Confirmed timestamp serialization in Pydantic schemas matches standard ISO 8601 formatting.
  - **Extracted Document Text Deferral (Task B):**
    - Updated `DocumentRepository.get_by_project` in `backend/app/modules/documents/repository.py` to use `.options(defer(Document.extracted_text))`.
    - Prevents large extracted text payloads from being eagerly fetched during project document listing queries, eliminating unnecessary memory consumption and query overhead.
    - Verified that `DocumentRepository.get_by_id` still eagerly loads `extracted_text` for detail queries (`GET /documents/{document_id}`) and download routes.
    - Verified that list serialization via `DocumentResponse` does not trigger lazy loading queries or detached instance errors.
  - **FastAPI Route Count Clarification:**
    - Clarified the route registry count discrepancy: The application registers 18 total route objects (4 built-in documentation endpoints: `GET /openapi.json`, `GET /docs`, `GET /docs/oauth2-redirect`, `GET /redoc`; 2 root utility endpoints: `GET /`, `GET /health`; 1 user endpoint: `GET /api/v1/users/me`; 6 project endpoints including schema-hidden `PUT /api/v1/projects/{project_id}`; 5 document endpoints). The OpenAPI specification documents exactly 13 path+method operations because it excludes documentation endpoints and the PUT alias (`include_in_schema=False`).
  - **Automated Verification:**
    - Added 2 new targeted tests in `backend/tests/test_documents.py` for text deferral verification and model timestamp ISO 8601 serialization. Test suite expanded to 41 passing tests (100% pass rate, 1 single third-party Starlette testclient warning remaining).

---

## [0.3.11] - 2026-10-27

### Fixed
- **Route Concurrency & Request Validation (Audit Remediation Step 3):**
  - **Non-Blocking Threadpool Execution:** Refactored `DocumentService.upload_document` to offload CPU-heavy text extraction, disk writes, and database operations to a worker thread via `run_in_threadpool`. Concurrency verified: health checks and parallel queries are served immediately without event-loop starvation.
  - **Upload Size Ceiling:** Configured `MAX_UPLOAD_SIZE_BYTES: int = 25 * 1024 * 1024` (25MB) in `Settings` with `.env` override. Enforced streaming chunk validation that immediately aborts uploads exceeding the limit with `413 Content Too Large` before buffering or saving files.
  - **PDF Header Signature Validation:** Implemented `is_valid_pdf_signature` checking standard `%PDF-` magic header (`b"%PDF-"`). Rejects disguised binaries or corrupted PDF uploads with `400 Bad Request` without leaving storage or DB artifacts.
  - **CORS Middleware Configuration:** Registered `CORSMiddleware` in `backend/app/main.py` using `Settings.CORS_ORIGINS` (defaulting to `http://localhost:5173` and `http://localhost:3000` with comma-separated `.env` parsing). Verified origin headers returned for allowed origins and omitted for untrusted origins.
  - **Project Name Whitespace Trimming:** Added field validators to `ProjectCreate` and `ProjectUpdate` schemas trimming leading/trailing whitespace and rejecting whitespace-only names with `422 Unprocessable Entity`.
  - **Automated Verification:** Added 8 new unit/integration tests covering upload limits, PDF signatures, CORS headers, project whitespace validation, and non-blocking concurrency. Test suite expanded to 39 passing tests (100%).

---

## [0.3.10] - 2026-10-27

### Fixed
- **Packaging & Configuration Remediation (Audit Remediation Step 2):**
  - **UTF-8 Requirements Manifest:** Re-saved `backend/requirements.txt` in standard `UTF-8` encoding, resolving parsing and containerization issues caused by legacy `UTF-16LE`.
  - **Missing Dependency Declarations:** Added pinned declarations for omitted runtime packages (`supabase==2.32.0`, `PyJWT==2.15.1`, `cryptography==50.0.2`, `email-validator==2.3.0`) in `backend/requirements.txt`.
  - **Test Dependency Separation:** Created `backend/requirements-dev.txt` declaring `-r requirements.txt` along with testing dependencies (`pytest==9.1.1`, `httpx==0.28.1`). Verified clean pip resolution (`No broken requirements found`).
  - **Alembic Path & CWD Normalization:** Configured `prepend_sys_path = %(here)s` in `backend/alembic.ini` and normalized `env_file=(".env", "../.env", str(ROOT_ENV_PATH))` in `backend/app/core/config.py`. Verified that Alembic history and drift checks execute cleanly whether invoked from the repository root or `backend/`.
  - **Configuration Template:** Added sanitized `D:\ResearchIQ\.env.example` documenting required keys (`DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_KEY`) with safe placeholders.

---

## [0.3.9] - 2026-10-27

### Fixed
- **Database & File Integrity Remediation (Audit Remediation Step 1):**
  - **Storage Leakage & Test Isolation:** Added autouse `isolate_storage` fixture in `backend/tests/conftest.py` that redirects `DocumentService.get_storage_path` and `STORAGE_DIR` to pytest's `tmp_path`. Cleaned up 223 residual test files from `backend/storage/documents/1/`. Verified zero files leaked to disk after test execution.
  - **Orphaned File Prevention:** Updated `DocumentService.upload_document` in `backend/app/modules/documents/service.py` to automatically remove written physical files if `DocumentRepository.create()` raises an exception.
  - **Atomic Deletion Consistency:** Updated `DocumentService.delete_document` in `backend/app/modules/documents/service.py` to delete the database record first before removing the local physical file.
  - **Transaction Rollback in Session Dependency:** Updated `get_db()` in `backend/app/api/dependencies.py` to explicitly execute `db.rollback()` on exception before returning the connection to the pool.
  - **Concurrent User Provisioning Race Condition:** Updated `get_or_create_user` in `backend/app/modules/users/service.py` to catch `sqlalchemy.exc.IntegrityError`, rollback, and gracefully return the concurrently inserted user.
  - **Automated Verification:** Added 3 targeted unit and integration tests covering DB failure cleanup, storage isolation, and concurrency resolution. Full test suite now passes with 31/31 passing tests (100%).

---


## [0.3.8] - 2026-10-25

### Removed
- **Legacy Bridges & Dead Shims Cleanup (Step 7 - Architecture Finalization):**
  - Migrated active caller in `backend/tests/test_users.py` to import `get_or_create_user` directly from canonical `app.modules.users.service`.
  - Migrated active caller in `backend/migrations/env.py` to import `settings` directly from canonical `app.core.config`.
  - Removed dead shims: `backend/app/schemas/auth.py` (`SignupRequest`) and `backend/app/modules/documents/model.py` (redundant alias).
  - Removed legacy deprecation bridges: `backend/app/api/v1/users.py`, `backend/app/api/v1/projects/routes.py`, `backend/app/schemas/user.py`, `backend/app/services/user_service.py`, and `backend/app/services/project_service.py`.
  - Eliminated horizontal legacy directories: `backend/app/api/v1/`, `backend/app/schemas/`, and `backend/app/services/`.
  - Completed standardization across all feature domains (`users`, `projects`, `documents`) on co-located modules per ADR-006.
  - Verified 100% test pass rate (28/28 passed in `pytest backend/tests -v`), OpenAPI 9-endpoint contract integrity, and zero regressions across all runtime components.

---

## [0.3.7] - 2026-10-25

### Changed
- **Configuration Centralization (Step 6 - Core Settings Consolidation):**
  - Created canonical configuration module at `backend/app/core/config.py` defining unified `Settings(BaseSettings)` via `pydantic-settings` with environment configuration (`.env`).
  - Consolidated duplicate `Settings` definitions from `backend/app/core/supabase.py` and `backend/app/db/session.py` onto `app.core.config.settings`.
  - Preserved backward-compatible `settings` re-export bridge in `backend/app/db/session.py` ensuring zero regressions for Alembic migrations (`backend/migrations/env.py`).
  - Verified singleton identity (`app.core.config.settings is app.db.session.settings` and `app.core.config.settings is app.core.supabase.settings`).
  - Verified Alembic migration heads discovery without import errors and confirmed all 9 OpenAPI endpoints, live health endpoint, and all 28 automated tests pass.

---

## [0.3.6] - 2026-10-25

### Changed
- **Module Architecture Standardization (Step 5 - Central API Router):**
  - Created `backend/app/api/router.py` defining central `api_router = APIRouter(prefix="/api/v1")` aggregating canonical `users`, `projects`, and `documents` feature routers.
  - Updated `backend/app/main.py` to mount `api_router` once, consolidating top-level HTTP presentation mounting.
  - Preserved `/`, `/health`, all 9 API paths and exact HTTP methods without duplicated `/api/v1` prefixes.
  - Verified 100% test pass rate (28/28 passed in `pytest backend/tests -v`) and confirmed that all legacy compatibility bridges remain functional.

---

## [0.3.5] - 2026-10-25

### Changed
- **Module Architecture Standardization (Step 4 - Users Router Co-location):**
  - Moved canonical Users router (`prefix="/users"`, `tags=["Users"]`, endpoint `GET /me`) into `backend/app/modules/users/router.py`.
  - Converted `backend/app/api/v1/users.py` into a backwards-compatible deprecation bridge re-exporting `router` and `get_me`.
  - Updated `backend/app/main.py` to import `users_router` directly from `app.modules.users.router`.
  - Verified import identity (`app.api.v1.users.router is app.modules.users.router.router`), route integrity (`GET /api/v1/users/me` with zero prefix duplication), and 100% test pass rate (28/28 passed in `pytest backend/tests -v`).

---

## [0.3.4] - 2026-10-25

### Changed
- **Module Architecture Standardization (Step 3 - Users Service and Schema Consolidation):**
  - Moved canonical User schemas (`UserCreate`, `UserResponse`) into `backend/app/modules/users/schemas.py`.
  - Converted `backend/app/schemas/user.py` into a backwards-compatible deprecation bridge re-exporting `UserCreate` and `UserResponse`.
  - Moved canonical User service operations (`get_users`, `get_user_by_email`, `create_user`, `get_or_create_user`) into `backend/app/modules/users/service.py`.
  - Converted `backend/app/services/user_service.py` into a backwards-compatible deprecation bridge re-exporting all service functions.
  - Updated internal callers (`app/api/dependencies.py` and `app/api/v1/users.py`) to import from canonical modules `app.modules.users.service` and `app.modules.users.schemas`.
  - Verified 100% test pass rate across both Users tests (7/7) and the complete backend test suite (28/28 in `pytest backend/tests -v`), with verified identity across all legacy bridges and zero API contract regressions.

---

## [0.3.3] - 2026-10-25

### Changed
- **Module Architecture Standardization (Step 2 - Projects Router Co-location):**
  - Moved canonical Projects router endpoints (`POST /`, `GET /`, `GET /{project_id}`, `PATCH /{project_id}`, `PUT /{project_id}`, `DELETE /{project_id}`) into `backend/app/modules/projects/router.py`.
  - Updated `backend/app/main.py` to import `projects_router` directly from `app.modules.projects.router`.
  - Converted `backend/app/api/v1/projects/routes.py` into a backwards-compatible deprecation bridge re-exporting `router` and route handler functions.
  - Verified route URL contract integrity (prefix `/api/v1/projects/` without duplicated prefixes) and verified that all 28 automated tests pass cleanly (`pytest backend/tests -v`).

---

## [0.3.2] - 2026-10-25

### Changed
- **Module Architecture Standardization (Step 1 - Projects Service Consolidation):**
  - Moved canonical SQLAlchemy 2.0 CRUD operations (`create_project`, `get_projects`, `get_project_by_id`, `update_project`, `delete_project`) into `backend/app/modules/projects/service.py`.
  - Updated `backend/app/api/v1/projects/routes.py` and `backend/app/modules/documents/service.py` to import directly from `app.modules.projects.service`.
  - Converted `backend/app/services/project_service.py` into a backwards-compatible deprecation bridge re-exporting the canonical service.
  - Verified 100% test pass rate (28/28 passed in `pytest backend/tests`).

---

## [0.3.1] - 2026-10-25

### Added
- Created `docs/PROJECT_STRUCTURE.md` documenting the actual verified directory tree, the proposed target structure from project notes, status classification for every component, and structural differences.
- Added ADR-010 to `docs/DECISIONS.md` covering architectural evaluation of Knowledge Graph approaches (PostgreSQL Relational Graph vs Neo4j).

### Changed
- Updated `docs/PRODUCT_SPEC.md` to comprehensively integrate full product vision, end-to-end user journeys, complete technology stack, educational learning goals, and MVP vs post-MVP scope.
- Synchronized `docs/ARCHITECTURE.md`, `docs/CURRENT_STATE.md`, `docs/ROADMAP.md`, `docs/DECISIONS.md`, `docs/TESTING.md`, `docs/SECURITY.md`, `docs/SETUP.md`, `docs/API_REFERENCE.md`, `docs/DATA_MODELS.md`, and `AGENTS.md` to cross-reference `docs/PROJECT_STRUCTURE.md` and reflect verified audit findings.
- Updated `AGENTS.md` to define the 12-point **Mandatory Session-Start Workflow** requiring a repository-context review at the beginning of every session.
- Clarified handling of sensitive artifacts (`.env`), virtual environments (`.venv/`), and bytecode caches (`__pycache__/`) across all documentation.

---

## [0.3.0] - 2026-10-25

### Added
- Created comprehensive repository-wide documentation suite:
  - `AGENTS.md`: AI coding agent guidelines, invariants, runnable commands, and the **Mandatory 12-Step Agent Development Workflow**.
  - `docs/PRODUCT_SPEC.md`: Product vision, problem statement, confirmed requirements, and acceptance criteria.
  - `docs/ARCHITECTURE.md`: Verified and planned architecture, component responsibilities, and request flows.
  - `docs/CURRENT_STATE.md`: Real-world verified feature status, known bugs, and the **Production-Readiness Evaluation** across 7 operational dimensions.
  - `docs/ROADMAP.md`: Dependency-aware, prioritized development milestones.
  - `docs/DECISIONS.md`: Architecture Decision Records (ADRs 001–009, including ADR-009 for the agent development workflow).
  - `docs/TESTING.md`: Test runner configuration, coverage breakdown, and the **Mandatory Agent Testing Protocol**.
  - `docs/SECURITY.md`: Security controls, threat checklist, and IDOR prevention documentation.
  - `docs/SETUP.md`: Local development installation, environment variables checklist, and troubleshooting.
  - `docs/API_REFERENCE.md`: Verified endpoint documentation with request/response schemas.
  - `docs/DATA_MODELS.md`: Relational database schemas, types, indexes, and migration history.
  - `docs/CHANGELOG.md`: Historical baseline changelog.

---

## [0.2.1] - 2026-10-24

### Added
- **Documents Module (Milestone 3):**
  - Document ingestion pipeline supporting `.pdf`, `.txt`, and `.md` file formats.
  - Content processor dispatcher (`app/modules/documents/processors/`).
  - PDF text extraction and page counting via `pypdf`.
  - Plain text & Markdown decoding with UTF-8 and Latin-1 fallback.
  - Metadata computation (file size, MIME type, page count, word count, character count).
  - File storage under `backend/storage/documents/<project_id>/`.
  - Database table `documents` with cascade deletion linked to `projects.id` and `users.id` (Alembic migration `0a164dc7a4cc`).
  - Document API endpoints:
    - `POST /api/v1/projects/{project_id}/documents/upload`
    - `GET /api/v1/projects/{project_id}/documents/`
    - `GET /api/v1/documents/{document_id}`
    - `GET /api/v1/documents/{document_id}/download`
    - `DELETE /api/v1/documents/{document_id}`
  - Automated test suite in `backend/tests/test_documents.py` (12 tests covering upload, download, deletion, validation, and cross-user isolation).

---

## [0.2.0] - 2026-10-04

### Added
- **Projects Module (Milestone 2):**
  - `Project` database model with `owner_id` foreign key referencing `users.id` (Alembic migration `04ecc919e24c`).
  - Pydantic schemas: `ProjectCreate`, `ProjectUpdate`, `ProjectResponse`.
  - Project service layer with tenant ownership isolation (`backend/app/services/project_service.py`).
  - Protected API endpoints under `/api/v1/projects/` (CRUD: `POST`, `GET`, `PATCH`, `DELETE`).
  - Automated test suite in `backend/tests/test_projects.py` (9 tests verifying CRUD and tenant isolation).

---

## [0.1.0] - 2026-10-01

### Added
- **Foundations & Authentication (Milestone 1):**
  - FastAPI application entrypoint (`backend/app/main.py`).
  - SQLAlchemy 2.0 database engine and session factory (`backend/app/db/session.py`).
  - Alembic database migration environment (`backend/migrations/`).
  - Initial `users` table migration (`55a74566852c`).
  - Supabase Auth external identity integration (`backend/app/core/supabase.py`).
  - Schema migration adding `supabase_user_id` UUID column (`064e8f10a9af`).
  - Automatic local user provisioning via `get_or_create_user()` in `backend/app/services/user_service.py`.
  - Identity endpoint `GET /api/v1/users/me`.
  - Isolated test harness with in-memory SQLite (`backend/tests/conftest.py`).
  - Automated test suite in `backend/tests/test_users.py` (7 tests).
