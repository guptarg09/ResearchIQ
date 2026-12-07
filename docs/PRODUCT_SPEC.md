# ResearchIQ — Product Specification

> **Status:** Active Reference Document  
> **Last Verified:** October 25, 2026  
> **Related Documents:** [ARCHITECTURE.md](ARCHITECTURE.md) | [CURRENT_STATE.md](CURRENT_STATE.md) | [ROADMAP.md](ROADMAP.md) | [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)

---

## 1. Executive Summary & Product Vision

**ResearchIQ** is an AI-powered research and knowledge discovery workspace designed for researchers, academics, engineers, and students. The platform allows users to create scoped research workspaces ("Projects"), ingest complex academic literature (PDFs, research notes, markdown documents), automatically extract and chunk content, generate vector embeddings, and perform semantic search and grounded Retrieval-Augmented Generation (RAG) with exact page and section citations.

The core product thesis is to eliminate literature review friction, information fragmentation, and LLM hallucinations by grounding all synthesis, summarization, and comparative analysis in verified, user-uploaded scientific source materials.

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│                       ResearchIQ Core Lifecycle                             │
├─────────────────┬─────────────────┬────────────────────┬────────────────────┤
│  1. Ingestion   │  2. Indexing    │   3. Discovery     │   4. Synthesis     │
│                 │                 │                    │                    │
│ • Upload PDFs   │ • Chunk text    │ • Semantic search  │ • RAG research chat│
│ • Text extract  │ • Embeddings    │ • Keyword search   │ • Exact citations  │
│ • Metadata calc │ • pgvector HNSW │ • Hybrid retrieval │ • Paper comparison │
└─────────────────┴─────────────────┴────────────────────┴────────────────────┘
```

---

## 2. Problem Statement & User Journey

### 2.1 The Problem
Modern researchers and technical professionals face three major bottlenecks:
1. **Information Fragmentation:** Research papers are scattered across local folders, cloud drives, and reference managers with no unified semantic querying capability.
2. **Context Limits & Hallucinations in Standard LLMs:** Standard public LLMs lack access to private, bleeding-edge, or domain-specific research PDFs and frequently fabricate citations, authors, or experimental findings.
3. **Synthesis Overhead:** Extracting methodologies, datasets, benchmarks, and key findings across multiple related papers requires hours of manual cross-referencing and note-taking.

### 2.2 End-to-End User Journey
1. **Onboarding & Auth:** The user signs up and logs in via Supabase Auth; the backend automatically provisions their local workspace identity.
2. **Workspace Creation:** The researcher creates a dedicated project (e.g., *"Attention Mechanisms & Vision Transformers"*).
3. **Document Ingestion:** The user drags and drops 10–20 research PDFs into the project. The platform extracts plain text, calculates page counts, computes metadata, and generates semantic chunks.
4. **Vector Embedding:** The backend automatically generates dense vector embeddings for all chunks and persists them in PostgreSQL using `pgvector`.
5. **Interactive Research & Exploration:**
   - **Semantic Search:** The researcher types *"Which models use rotary positional embeddings?"* and receives the top relevant paragraphs across all uploaded papers.
   - **Grounded Chat (RAG):** The researcher asks *"Compare the training compute of Paper A vs. Paper B."* The system retrieves relevant chunks, constructs a grounded context, and answers with clickable inline citations `[Document A, p. 7]`.
6. **Paper Summarization & Comparison:** The researcher clicks a paper to view its executive summary, methodology, and limitations, or selects two papers to view a side-by-side comparison matrix.
7. **Personal Notes & Synthesis:** The user saves key insights and excerpts into personal research notes linked directly to source document citations.

---

## 3. Target Users & Needs

- **Academic Researchers & Graduate Students:** Ingesting dozens of papers to conduct literature reviews, synthesize related work, and extract citations for thesis and manuscript preparation.
- **R&D Scientists & ML Engineers:** Comparing model architectures, hyperparameter benchmarks, and algorithmic variations across arXiv preprints.
- **Biotech & Clinical Researchers:** Organizing medical studies and trial reports to query drug interactions, trial cohorts, and methodologies.
- **Knowledge Workers & Technical Writers:** Ingesting product documentation, technical specifications, and whitepapers to draft accurate summaries.

---

## 4. Proposed Technology Stack

| Layer | Technology | Selection Rationale |
| :--- | :--- | :--- |
| **Frontend UI** | **React / Vite** + Vanilla CSS | Modern, responsive Single Page Application (SPA); fast build times, clean component architecture. |
| **Backend Framework** | **FastAPI** (Python 3.13+) | High-performance asynchronous API framework with automatic OpenAPI docs and dependency injection. |
| **Data Validation** | **Pydantic v2** | Strict compile-time and runtime type validation; high-speed C-core (`pydantic-core`). |
| **ORM & Persistence** | **SQLAlchemy 2.0** | Type-safe declarative mapping (`Mapped[...]`, `mapped_column`), explicit transactions. |
| **Database** | **PostgreSQL 15+** | Robust ACID relational storage with transactional reliability. |
| **Vector Search** | **PostgreSQL `pgvector`** | In-database vector similarity search; keeps relational data and embeddings unified without a separate vector DB. |
| **Authentication** | **Supabase Auth** | Turnkey identity management (OAuth, email verification, session tokens) paired with local user mapping. |
| **AI / Embeddings** | **OpenAI API** (`text-embedding-3-small`, `gpt-4o-mini`) | State-of-the-art embedding density (1536-dim) and cost-effective grounded generation. |
| **Document Parsing** | **pypdf** + native text decoders | Lightweight, dependency-free PDF text extraction and page calculation. |
| **Database Migrations**| **Alembic** | Linear, version-controlled schema evolution. |
| **Testing Harness** | **Pytest** + in-memory SQLite | Sub-second isolated testing without touching live development databases. |
| **Future Graph (Optional)**| **Neo4j** or PostgreSQL Graph extensions | Entity-relationship knowledge graphs connecting concepts and authors across papers. |

---

## 5. Educational & Architectural Learning Goals

ResearchIQ is engineered not merely as an application, but as a reference implementation for production-quality AI architectures. Core learning goals include:
1. **Understanding the "Why":** Understanding why each layer exists (why DeclarativeBase, why Alembic migrations, why Pydantic schemas separate from ORM models).
2. **Hybrid Identity Architecture:** Understanding how to outsource auth security to an external identity provider (Supabase) while maintaining internal relational ownership in PostgreSQL.
3. **Tenant Ownership Isolation:** Enforcing tenant boundaries at the database query layer (`where owner_id == current_user.id`) rather than relying on presentation-level checks.
4. **RAG Pipeline Engineering:** Moving from raw text to chunking, embeddings, vector indexing, context assembly, and hallucination reduction.
5. **Pragmatic Evolution:** Avoiding premature infrastructure (e.g. adding Redis or Celery before synchronous processing becomes an actual bottleneck).

---

## 6. Confirmed Implemented Features (Verified in Active Code)

The following capabilities are **fully implemented and verified by automated tests**:

### 6.1 Authentication & User Identity (Milestone 1)
- **Supabase Token Verification:** `get_current_user` extracts Bearer JWT and calls Supabase Auth SDK.
- **Automatic User Provisioning:** `get_or_create_user` maps the Supabase UUID to a local integer `User.id` in PostgreSQL.
- **Idempotency:** Repeated requests with the same token reuse the existing local database row.
- **Identity Endpoint:** `GET /api/v1/users/me` returns `UserResponse` with `id`, `supabase_user_id`, `email`, and `created_at`.
- **Error Handling:** Unauthenticated requests receive 401; users without email receive 400; internal DB failures receive sanitized 500 without leaking credentials.

### 6.2 Project Workspace Management (Milestone 2)
- **Project CRUD Endpoints:**
  - `POST /api/v1/projects/` creates a project owned by `current_user.id` (201 Created).
  - `GET /api/v1/projects/` returns paginated list of user-owned projects (200 OK).
  - `GET /api/v1/projects/{project_id}` retrieves project details (200 OK).
  - `PATCH /api/v1/projects/{project_id}` updates name/description (200 OK).
  - `DELETE /api/v1/projects/{project_id}` removes project from DB (204 No Content).
- **Tenant Isolation:** A user cannot view, list, update, or delete projects belonging to another user (returns 404 Not Found to prevent ID enumeration).
- **Validation:** Creating a project with an empty name fails with 422 Unprocessable Entity.

### 6.3 Document Ingestion & Text Extraction (Milestone 3)
- **Multi-Format Upload:** `POST /api/v1/projects/{project_id}/documents/upload` accepts `.pdf`, `.txt`, `.md` multipart uploads.
- **Extraction Pipeline:**
  - PDF text extraction and page counting via `pypdf`.
  - Plain text & Markdown decoding with UTF-8 and Latin-1 fallback.
- **Metadata Computation:** Computes file size, MIME type, page count, word count, character count.
- **Document Management Endpoints:**
  - `GET /api/v1/projects/{project_id}/documents/` lists all documents for a project.
  - `GET /api/v1/documents/{document_id}` returns metadata and full extracted text.
  - `GET /api/v1/documents/{document_id}/download` streams raw file from disk.
  - `DELETE /api/v1/documents/{document_id}` deletes DB record and removes physical file from disk.
- **Cascade Deletion:** Database schema cascades deletion from projects to documents.

---

## 7. Proposed Features & Design (Roadmap Proposals)

The following capabilities are planned for upcoming milestones and are **not yet implemented**:

### 7.1 Document Chunking Pipeline (Milestone 1)
- Text chunking engine in `app/modules/documents/processors/chunker.py`.
- Configurable chunk size (500 tokens / 2000 characters) and overlap (100 tokens / 400 characters).
- Preserves sentence and paragraph boundaries.
- Tracks source document ID, page number, and start/end character offsets.
- `DocumentChunk` table linked to `documents.id`, `projects.id`, and `users.id`.

### 7.2 Vector Embeddings & pgvector Storage (Milestone 2)
- Enable `pgvector` extension in PostgreSQL via Alembic migration.
- Add `embedding vector(1536)` column to `chunks` table with HNSW index.
- Provider-agnostic embedding client (supporting OpenAI `text-embedding-3-small`).
- Automatic embedding generation on document upload.

### 7.3 Semantic & Hybrid Search (Milestone 3)
- Endpoint: `POST /api/v1/projects/{project_id}/search`.
- Cosine similarity vector search over project chunks.
- Hybrid search combining semantic vector similarity with PostgreSQL full-text search (BM25-style keyword matching).
- Strict project and tenant scoping (`where project_id = :p AND owner_id = :u`).

### 7.4 Grounded RAG Research Chat (Milestone 4)
- Endpoint: `POST /api/v1/projects/{project_id}/rag/query`.
- Context window builder assembling top retrieved chunks within token limits.
- System prompt enforcing strict grounding: *"Answer only from provided context. If unknown, state clearly that the uploaded documents do not contain the answer."*
- Inline citation formatting referencing document filename and page numbers: `[Document, p. X]`.

### 7.5 Paper Summarization & Comparative Analysis
- Automated executive summary generation (objectives, methodology, findings, limitations).
- Comparative analysis endpoint: `POST /api/v1/projects/{project_id}/compare` generating side-by-side comparison tables across selected papers.

### 7.6 Research Notes & Knowledge Management
- Note-taking module allowing users to save insights linked directly to source documents and citations.
- Project-scoped research notebook.

### 7.7 Optional Knowledge Graph (Exploratory)
- Entity and relationship extraction from research papers (concepts, methodologies, datasets, authors).
- Graph persistence using Neo4j or PostgreSQL graph relational modeling.
- Graph visualization of concept connections across the researcher's library.

### 7.8 Web Frontend Application
- Built with React / Vite.
- Screens: Project Dashboard, Document Ingestion Dropzone, PDF Reader with Highlights, Interactive RAG Chat Panel, Citation Inspector, Notes Editor.

---

## 8. MVP Scope vs. Future Milestones

| Feature Dimension | Minimum Viable Product (MVP) | Post-MVP / Production |
| :--- | :--- | :--- |
| **Authentication** | Supabase Auth + Local User mapping | Local JWT signature verification (ADR-007) |
| **File Storage** | Local disk storage (`backend/storage/`) | S3-compatible cloud object storage |
| **Text Extraction** | Synchronous PDF/TXT/MD extraction | Async background worker queue (Celery/Redis) |
| **Search** | Semantic vector search via `pgvector` | Hybrid dense + sparse full-text search with re-ranking |
| **RAG** | Single-turn grounded Q&A with citations | Multi-turn conversational research chat with memory |
| **Analysis** | Paper summary | Cross-paper matrix comparison & knowledge graph |
| **Frontend** | React/Vite dashboard, upload, chat | Advanced PDF annotation, graph explorer |

---

## 9. Explicit Non-Goals

To maintain high engineering velocity and avoid over-engineering:
- **General-Purpose Conversational Bot:** ResearchIQ will not answer questions outside the uploaded literature. All synthesis must be grounded.
- **Collaborative Real-Time Editing:** ResearchIQ is not a multi-user collaborative editor (like Google Docs). Projects are tenant-isolated.
- **Unbounded Web Crawling:** The system will not crawl arbitrary web domains. Content must be explicitly uploaded.
- **Premature Infrastructure:** No Kubernetes, Redis, or Celery will be introduced before asynchronous workloads require them.

---

## 10. Acceptance Criteria Matrix

| Feature | Acceptance Criteria | Current Status |
| :--- | :--- | :--- |
| **User Identity** | Valid Supabase token resolves to a unique local user ID; invalid token returns 401; user without email returns 400. | **Passed (Verified in tests)** |
| **Project CRUD** | User can create/list/update/delete projects; other users get 404 when querying projects they do not own. | **Passed (Verified in tests)** |
| **Document Ingestion** | Uploading PDF/TXT extracts text, computes page count, saves file to disk, persists metadata row; returns 201. | **Passed (Verified in tests)** |
| **File Download** | Valid owner receives raw file stream; non-owner or non-existent file returns 404. | **Passed (Verified in tests)** |
| **Document Deletion** | Deletes DB row and deletes physical file from storage disk; returns 204. | **Passed (Verified in tests)** |
| **Text Chunking** | Splits extracted text into deterministic chunks with page numbers and offsets; tests verify chunk boundaries. | **Planned (Milestone 1)** |
| **Embeddings Generation** | Vectors generated for chunks and persisted in `pgvector` column; similarity query returns nearest neighbors. | **Planned (Milestone 2)** |
| **Semantic Search** | Query returns top-k most similar chunks within project boundaries; zero leakage across users. | **Planned (Milestone 3)** |
| **Grounded RAG** | Answering a question cites source documents and pages; refuses to answer if context is absent. | **Planned (Milestone 4)** |
| **Frontend UI** | Web interface allows login, project creation, PDF drag-and-drop, and interactive Q&A. | **Planned (Milestone 6)** |
