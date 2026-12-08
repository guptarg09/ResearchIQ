# ResearchIQ — Development Roadmap & Milestone Tracker

> **Status:** Active Execution Plan & Session Resume Pointer  
> **Last Updated:** December 7, 2026  
> **Current Baseline:** **Increment 2 Complete (`v0.17.0`, uncommitted on `master`)** — Alembic Head `7fa8e486a10e`  
> **Related Documents:** [CURRENT_STATE.md](CURRENT_STATE.md) | [ARCHITECTURE.md](ARCHITECTURE.md) | [DATA_MODELS.md](DATA_MODELS.md) | [API_REFERENCE.md](API_REFERENCE.md)

---

## Next Session Quick-Start (Read First)

When starting a new session on `D:\ResearchIQ`:
1. Follow [AGENTS.md](../AGENTS.md) Step 1–6 (`git status`, docs inspection, cross-check).
2. **Check Working Tree First:** Increments 1–2 (`v0.16.0`–`v0.17.0`) changes may still be uncommitted on `master`. Verify `git status --short` and confirm `.gitignore` state (`git diff .gitignore`) before creating a commit or starting new code edits.
3. **Resume Point:** Start at **Increment 3 — Hybrid Search (`tsvector` + RRF) & Personal Research Notes CRUD** (Task 3.1 onward). Propose the Increment 3 pre-implementation plan per [AGENTS.md](../AGENTS.md) Step 8 and wait for user approval before coding.

---

## Progress Overview

```text
[x] Milestone 0: Foundation, Tooling & Test Hardening
[x] Milestone 1: Document Chunking Pipeline (Chunks + Transaction Atomicity)
[x] Milestone 2: pgvector & Local BGE-M3 Vector Embeddings (SafeVector + Backfill)
[x] Milestone 3: Semantic Vector Search Engine (PostgreSQL <=> + Citations)
[x] Milestone 4: Summarization & Study Notes Generation (Per-Document AI Pipeline)
[x] Milestone 5: Frontend Foundation, Auth, App Shell & Core Workspace Pages
[x] Increment 1 (v0.16.0): Pre-RAG Stabilization, PDF page_number & HNSW Index
[x] Increment 2 (v0.17.0): Core Grounded RAG & Persistent Conversations
───────────────────────────────────────────────────────────────────────────
[ ] Increment 3 [NEXT UP]: Hybrid Search (tsvector + RRF) & Personal Research Notes CRUD
[ ] Increment 4: Multi-Paper Comparison & Exploratory Knowledge Graph
[ ] Increment 5: E2E Testing, Production Hardening & Operations
```

---

## Completed Foundation (Verified State as of `v0.16.0`)

- [x] **Milestone 0 — Foundation & Isolation:** Git baseline (`5275b8c`), centralized `Settings` ([config.py](../backend/app/core/config.py)), CORS middleware, UTC timezone-aware timestamps, and `tmp_path` test storage isolation.
- [x] **Milestone 1 — Ingestion & Chunking:** PDF/TXT/MD extraction, `RecursiveTextSplitter`, atomic transaction boundaries, processing lifecycle (`pending` -> `processing` -> `completed` | `failed`), and retry endpoint.
- [x] **Milestone 2 — pgvector & BGE-M3 Embeddings:** `SafeVector(1024)` SQLAlchemy type, offline CPU `BgeM3EmbeddingService` with bounded concurrency semaphore, keyset backfill script (`backfill_embeddings.py`).
- [x] **Milestone 3 — Semantic Search:** `POST /api/v1/projects/{project_id}/search` using `<=>` cosine distance, strict `404` tenant isolation, SQLite unit-test fallback.
- [x] **Milestone 4 — Document Summary & Auto-Notes:** `backend/app/ai/llm/`, `prompts/`, `summarizer.py`, and `notes.py` generating per-document executive summaries and structured study notes during ingestion.
- [x] **Milestone 5 — Frontend Workspace:** React 19 + TypeScript + Vite 8 + Tailwind v4 SPA with Supabase Auth, `ProtectedRoute`, `AppLayout`, `Sidebar`, `Header`, `ProjectsPage`, `DocumentsPage`, `DocumentDetailPage`, `SearchPage`, `SettingsPage`.
- [x] **Increment 1 (`v0.16.0`) — Pre-RAG Stabilization:**
  - Pinned `httpx==0.28.1` in `backend/requirements.txt`; dynamic `Path.home()` default for `BGE_M3_MODEL_PATH`; filename `\x00` sanitization; unused import cleanup.
  - End-to-end 1-based `page_number` extraction spans (`extract_pdf_pages`) -> chunk persistence (`document_chunks.page_number`) -> search results -> `SearchPage.tsx` `Page X` badges & `?q=` auto-search.
  - Alembic migration `c2d7816d2353` adding `page_number` and `ix_document_chunks_embedding_hnsw` (`USING hnsw (embedding vector_cosine_ops)`), plus `CREATE EXTENSION IF NOT EXISTS vector` guard in `9b11144099ae`.
  - Frontend `ApiError extends Error` propagation, authenticated Blob download (`documentsApi.downloadDocument`), and removal of placeholder user/storage UI data.
  - **Last Verified Test Counts:** `140 passed` (`pytest`), `oxlint` 0 errors/warnings, `tsc -b && vite build` clean, `39/39` passing in `verify_app_shell.mjs`.

---

## Increment 2: Core Grounded RAG & Persistent Conversations `[COMPLETED — v0.17.0]`

**Goal:** Enable multi-document, citation-grounded AI research conversations scoped to a user's project, replacing the static roadmap view on `AIResearchPage.tsx`.

### Tasks
- [x] **Task 2.1: Conversation & Citation Persistence Schema** (`backend/app/modules/conversations/models.py`, migration `7fa8e486a10e`).
- [x] **Task 2.2: RAG Context Assembler, Grounded Synthesis & Citation Verification** (`backend/app/ai/prompts/research.py`, `app/modules/rag/{retriever,context_builder,prompt_builder,service}.py`, `app/modules/citations/`).
- [x] **Task 2.3: Project-Scoped RAG API Endpoints & Automated Tests** (`/api/v1/projects/{project_id}/rag/query`, `/conversations`, `backend/tests/test_rag.py` — 6 new tests, 146 total passing).
- [x] **Task 2.4: Frontend AI Research Chat UI** (`frontend/src/features/rag/{api.ts,hooks.ts}`, `frontend/src/pages/ai-research/AIResearchPage.tsx`).

---

## Increment 3: Hybrid Search & Personal Research Notes CRUD `[NEXT UP]`

**Goal:** Improve retrieval precision on exact technical terms/acronyms and replace the `/notes` route `PlaceholderView` with persistent user research notebooks.

### Tasks
- [ ] **Task 3.1: Hybrid Search (`tsvector` + Reciprocal Rank Fusion)**
  - Add generated/indexed `tsv` (`tsvector`) column + GIN index on `document_chunks.content` via Alembic migration.
  - Update `SearchRepository` with an optional hybrid retrieval mode combining dense pgvector `<=>` ranking and PostgreSQL full-text ranking via RRF (`1 / (k + rank)`), preserving SQLite test parity.
  - Add mode selector (`Hybrid` / `Semantic`) and score breakdown in [SearchPage.tsx](../frontend/src/pages/search/SearchPage.tsx) if helpful.
- [ ] **Task 3.2: Personal Research Notes Backend (`backend/app/modules/notes/`)**
  - Implement `ResearchNote` model (`id`, `project_id`, `owner_id`, optional `document_id`, `title`, `content` markdown, `tags` JSON, `created_at`, `updated_at`) + Alembic migration.
  - Expose CRUD endpoints under `/api/v1/projects/{project_id}/notes` and `/api/v1/notes/{note_id}` with strict `404` tenant isolation and `backend/tests/test_notes.py`.
- [ ] **Task 3.3: Notes Explorer & Editor UI**
  - Create `frontend/src/pages/notes/NotesPage.tsx` + `frontend/src/features/notes/api.ts` and replace `PlaceholderView` on `/notes` in [router.tsx](../frontend/src/app/router.tsx).
  - Support creating, editing, deleting, searching notes, and saving RAG answers/document excerpts directly as notes.

### Completion Criteria
- Exact keyword queries (acronyms, author names, formulas) rank accurately alongside semantic queries.
- Users can create, edit, filter, and delete project-scoped notes backed by PostgreSQL.

---

## Increment 4: Multi-Paper Comparison & Exploratory Knowledge Graph

**Goal:** Enable higher-level literature synthesis across multiple papers and turn [KnowledgeGraphPage.tsx](../frontend/src/pages/knowledge-graph/KnowledgeGraphPage.tsx) into an interactive concept explorer.

### Tasks
- [ ] **Task 4.1: Multi-Paper Comparison Workflow**
  - Implement `POST /api/v1/projects/{project_id}/compare` accepting 2–5 `document_ids` and an optional focus dimension (methodology, datasets, metrics, limitations).
  - Synthesize a structured comparison payload with per-paper citation links via `app/ai/llm/`.
  - Add multi-select paper comparison UI entry point in `DocumentsPage.tsx` / `AIResearchPage.tsx`.
- [ ] **Task 4.2: Knowledge Graph Storage ADR & Concept Extraction**
  - Write an Architecture Decision Record in [DECISIONS.md](DECISIONS.md) evaluating PostgreSQL relational/JSON entity-edge tables vs Neo4j before provisioning any extra infrastructure.
  - Implement `backend/app/modules/graph/` extracting key concepts, methods, and cross-document relationships with source document references.
- [ ] **Task 4.3: Interactive Knowledge Graph Frontend**
  - Replace the roadmap banner in [KnowledgeGraphPage.tsx](../frontend/src/pages/knowledge-graph/KnowledgeGraphPage.tsx) with an interactive project graph viewer (filtering by document/concept and opening linked papers).

### Completion Criteria
- Users can compare 2+ papers side-by-side with grounded differences and inspect concept relationships across a project.

---

## Increment 5: End-to-End Verification & Production Hardening

**Goal:** Close operational gaps identified in [CURRENT_STATE.md](CURRENT_STATE.md) Section 6 before public deployment.

### Tasks
- [ ] **Task 5.1: Live Browser E2E Verification**
  - Automate full-stack smoke tests against Uvicorn + Vite + PostgreSQL covering Auth -> Upload PDF -> Search (`Page X`) -> Download -> RAG Chat -> Notes.
- [ ] **Task 5.2: Observability, Rate Limiting & Readiness**
  - Structured JSON logging with request correlation IDs, per-user upload/query rate limiting, `/health/ready` DB/pgvector probe, and storage quota tracking (`storage_used_bytes` query surfaced in Sidebar/Settings).
- [ ] **Task 5.3: Deployment & Worker Scaling Path**
  - Production `Dockerfile` / Compose manifests, reverse-proxy config, and documented transition path from FastAPI `BackgroundTasks` to RQ + Valkey/Redis if multi-node scaling is required (per ADR-008).
