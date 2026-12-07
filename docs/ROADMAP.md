# ResearchIQ — Development Roadmap

> **Status:** Active Planning Document  
> **Prioritization:** Strict Dependency-Aware Sequence  
> **Related Documents:** [PRODUCT_SPEC.md](PRODUCT_SPEC.md) | [CURRENT_STATE.md](CURRENT_STATE.md) | [ARCHITECTURE.md](ARCHITECTURE.md) | [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)

---

## Roadmap Overview

This roadmap defines the engineering milestones required to evolve ResearchIQ from its current state (working Document Ingestion) into a full-fledged AI Research System with semantic search, citation-grounded RAG, and paper comparison.

Milestones are sequenced by strict dependencies:
```text
Milestone 0: Foundation, Tooling & Test Hardening
     ↓
Milestone 1: Document Chunking Pipeline
     ↓
Milestone 2: pgvector & Vector Embeddings
     ↓
Milestone 3: Semantic & Hybrid Search
     ↓
Milestone 4: Grounded RAG & Citation Engine
     ↓
Milestone 5: Asynchronous Background Processing
     ↓
Milestone 6: Web Frontend Application
     ↓
Milestone 7: Advanced Synthesis & Knowledge Graph
```

---

## Milestone 0: Foundation, Tooling & Test Hardening

**Goal:** Eliminate existing technical debt and ensure safe, isolated development before introducing complex AI features.

### Tasks:
- [ ] **Task 0.1: Git Repository Initialization & Ignore Rules**
  - Initialize Git repository (`git init`).
  - Update `.gitignore` to explicitly ignore `details/`, `storage/`, `.env`, `.venv/`, and `.pytest_cache/`.
  - Create `.env.example` with documented environment variable keys.
- [ ] **Task 0.2: Fix Requirements Encoding & Missing Dependencies**
  - Re-save `backend/requirements.txt` in standard `UTF-8` format.
  - Pin missing runtime packages: `supabase==2.32.0`, `httpx==0.28.1`, `PyJWT==2.15.1`, `email-validator==2.3.0`.
  - Pin test packages: `pytest==9.1.1`.
- [ ] **Task 0.3: Test Storage Isolation Fixture**
  - In `backend/tests/conftest.py`, create an autouse fixture using pytest's `tmp_path` to redirect `DocumentService.get_storage_path` to a temporary directory.
  - Clean up existing 55 leftover test files inside `backend/storage/documents/1/`.
  - Validate that running `pytest` leaves zero files in `backend/storage/`.
- [ ] **Task 0.4: Centralize Configuration & Fix Model Deprecations**
  - Create `backend/app/core/config.py` consolidating `Settings` for database and Supabase.
  - Replace deprecated `datetime.utcnow()` in all models with `datetime.now(timezone.utc)` to clear 80 pytest warnings.
  - Add `CORSMiddleware` to `backend/app/main.py`.

**Completion Criteria:**
- Test suite passes with 0 warnings.
- Running tests generates zero disk artifacts in `backend/storage/`.
- Fresh virtual environment installs dependencies cleanly from `requirements.txt`.

---

## Milestone 1: Document Chunking Pipeline (Completed — Milestone 4)

**Goal:** Break extracted document text into semantically coherent, overlapping chunks ready for vector embedding.

### Tasks:
- [x] **Task 1.1: Document Chunk Data Model**
  - Created `DocumentChunk` SQLAlchemy model in `backend/app/modules/chunks/models.py` (`document_chunks` table):
    - `id`: Primary key (Integer)
    - `document_id`: Foreign key -> `documents.id` (CASCADE)
    - `chunk_index`: Integer order index within document
    - `content`: Text content of the chunk
    - `character_count`: Character count
    - `metadata`: JSON positional offsets (`start_char_idx`, `end_char_idx`)
    - `created_at`: Timezone-aware timestamp
  - Unique constraint on `(document_id, chunk_index)`.
  - Generated and applied Alembic migration `13b084f768d2`.
- [x] **Task 1.2: Text Chunking Strategy**
  - Implemented `RecursiveTextSplitter` in `backend/app/modules/chunks/chunkers/recursive.py`:
    - Configurable chunk size (default 1000 characters) and overlap (default 200 characters).
    - Paragraph (`\n\n`), line (`\n`), sentence (`. `, `! `, `? `, `; `), and word (` `) boundary preservation.
    - Zero external dependencies.
- [x] **Task 1.3: Document Ingestion Pipeline Integration**
  - Trigger chunk creation automatically upon successful document text extraction in `DocumentService.process_document_task`.
  - Atomically replaces existing chunks on retry to prevent duplicates.
  - Failure during chunking marks document as `failed` and prevents false completion.
- [x] **Task 1.4: Chunking Automated Unit & Integration Tests**
  - Comprehensive tests in `backend/tests/test_chunks.py` (15 passing tests):
    - Edge cases: empty, whitespace-only, short doc, single-chunk, multi-chunk.
    - Overlap correctness and boundary preservation.
    - Unicode and multilingual text.
    - Config guards against invalid chunk size and overlap.
    - Determinism, retry replacement, and cascading deletion.

**Completion Criteria:**
- Uploading a PDF generates ordered, non-empty chunks linked to the document and project.
- Deleting a document or project cascades and deletes all associated chunks.
- Comprehensive test coverage with all tests passing.

---

## Milestone 2: pgvector & Vector Embeddings

**Goal:** Enable vector capabilities in PostgreSQL and generate dense embeddings for document chunks.

### Tasks:
- [ ] **Task 2.1: pgvector Migration**
  - Install `pgvector` in PostgreSQL and create an Alembic migration to enable the extension:
    ```sql
    CREATE EXTENSION IF NOT EXISTS vector;
    ```
  - Add `embedding` column to `chunks` table: `Mapped[list[float]] = mapped_column(Vector(1536))`.
  - Add HNSW index on `embedding` with cosine distance operator class (`vector_cosine_ops`).
- [ ] **Task 2.2: Embedding Service Client**
  - Create provider-agnostic embedding client interface in `backend/app/ai/embeddings/`.
  - Implement OpenAI `text-embedding-3-small` client with batch processing.
  - Add mock embedding provider for tests (generates zero/deterministic vectors without paid API calls).
- [ ] **Task 2.3: Automatic Embedding Generation**
  - Orchestrate embedding generation during document ingestion immediately after chunking.
  - Persist vector representations in the database.
- [ ] **Task 2.4: Embedding Tests**
  - Test embedding dimension validation (1536 floats).
  - Verify graceful handling of embedding API failures (marks chunks as un-embedded without losing extracted text).

**Completion Criteria:**
- Ingested documents have all chunks populated with 1536-dimensional embeddings.
- In-memory SQLite test suite uses mock vectors without requiring an OpenAI API key.

---

## Milestone 3: Semantic & Hybrid Search

**Goal:** Provide high-speed vector similarity and keyword search across project research literature.

### Tasks:
- [ ] **Task 3.1: Cosine Similarity Vector Search Endpoint**
  - Implement `POST /api/v1/projects/{project_id}/search`.
  - Embed search query on-the-fly and execute nearest-neighbor query in PostgreSQL:
    ```sql
    SELECT * FROM document_chunks 
    WHERE project_id = :project_id AND owner_id = :owner_id
    ORDER BY embedding <=> :query_embedding 
    LIMIT :top_k;
    ```
- [ ] **Task 3.2: Hybrid Ranking (Vector + BM25 Full-Text)**
  - Integrate PostgreSQL full-text search (`tsvector` / `tsquery`) for exact keyword matches.
  - Implement Reciprocal Rank Fusion (RRF) to combine dense vector scores and sparse keyword scores.
- [ ] **Task 3.3: Strict Tenant Isolation on Search**
  - Security tests confirming a user cannot retrieve search results from another user's project, even with matching query terms.

**Completion Criteria:**
- Querying a research concept returns the top-5 most semantically relevant chunks across uploaded documents.
- Search response includes document filename, page number, similarity score, and excerpt.

---

## Milestone 4: Grounded RAG & Citation Engine

**Goal:** Generate synthesized, evidence-backed answers to research questions with verifiable page citations.

### Tasks:
- [ ] **Task 4.1: RAG Context Assembler & Prompt Builder**
  - Retrieve top-k chunks from search engine.
  - Assemble context within token budget limits, formatted with clear XML document boundaries:
    ```xml
    <context>
      <document name="attention.pdf" page="3">Chunk text...</document>
    </context>
    ```
  - Construct system prompt strictly enforcing grounding and citation rules.
- [ ] **Task 4.2: LLM Completion Integration**
  - Implement LLM completion provider in `backend/app/ai/llm/` supporting OpenAI `gpt-4o-mini` / `gpt-4o`.
  - Expose `POST /api/v1/projects/{project_id}/rag/query`.
- [ ] **Task 4.3: Citation Verification**
  - Parse generated response to ensure every claim references a valid document and page number.
  - Return structured response: `{ "answer": "...", "citations": [...] }`.
- [ ] **Task 4.4: RAG Automated Tests**
  - Mock LLM responses to test context formatting, citation parsing, and error handling.
  - Verify prompt injection defense tests (document containing malicious instructions does not override system rules).

**Completion Criteria:**
- RAG queries return answers with inline citations.
- System refuses to answer when relevant context is absent from uploaded papers.

---

## Milestone 5: Asynchronous Background Processing

**Goal:** Offload heavy PDF extraction and embedding generation to background workers to prevent blocking API request workers.

### Tasks:
- [x] **Task 5.1: Background Ingestion Strategy (Completed via ADR-008)**
  - Evaluated FastAPI `BackgroundTasks` vs RQ vs Celery; accepted ADR-008 Option 1.
  - Document ingestion endpoint returns `201 Created` with status `pending`.
  - Implemented atomic processing lifecycle: `pending` -> `processing` -> `completed` | `failed`.
  - Added failure diagnostics (`error_message`, `processing_attempts`, `last_processed_at`) and retry endpoint (`POST /api/v1/documents/{id}/retry`).
- [ ] **Task 5.2: Distributed Worker Scaling (Deferred to Multi-Node Deployment)**
  - If and when multi-node horizontal scaling is required, transition background worker calls from in-process `BackgroundTasks` to RQ + Redis/Valkey broker.

---

## Milestone 6: Web Frontend Application

**Goal:** Deliver a modern, high-performance web interface for the research platform.

### Tasks:
- [ ] **Task 6.1: Project Setup & Design System**
  - Initialize React / Vite application.
  - Implement design tokens, typography, dark mode, and responsive layout.
- [ ] **Task 6.2: Authentication & Project Dashboard**
  - Supabase Auth login/signup UI.
  - Project listing, creation, and deletion workspace.
- [ ] **Task 6.3: Document Manager & PDF Reader**
  - Drag-and-drop document upload zone.
  - Split-pane PDF viewer with extracted text and chunk highlights.
- [ ] **Task 6.4: Interactive RAG Research Chat**
  - Chat panel with streaming responses.
  - Interactive citation badges that open the source PDF to the exact cited page.

---

## Milestone 7: Advanced Synthesis & Knowledge Graph

**Goal:** Advanced research tools for multi-paper comparison and cross-literature knowledge mapping.

### Tasks:
- [ ] **Task 7.1: Multi-Paper Summarization & Comparison**
  - Automated single-paper executive summaries.
  - Side-by-side comparison tables across selected papers (`POST /projects/{id}/compare`).
- [ ] **Task 7.2: Research Notes Module**
  - Project-scoped research notebook saving synthesis notes with citation links.
- [ ] **Task 7.3: Exploratory Knowledge Graph**
  - Entity and concept extraction across project documents.
  - Graph database evaluation (Neo4j vs PostgreSQL relational graph modeling).
  - Graph visualization component.
