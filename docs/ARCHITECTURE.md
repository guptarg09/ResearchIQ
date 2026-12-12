# ResearchIQ — System Architecture

> **Status:** Active Reference Document  
> **Last Verified: October 31, 2026  
> **Related Documents:** [PRODUCT_SPEC.md](PRODUCT_SPEC.md) | [CURRENT_STATE.md](CURRENT_STATE.md) | [DECISIONS.md](DECISIONS.md) | [DATA_MODELS.md](DATA_MODELS.md) | [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)

---

## 1. Architectural Overview

ResearchIQ is structured as a modular, API-first application with a FastAPI backend, PostgreSQL relational storage, and Supabase Auth external identity integration.

The architecture strictly decouples the client presentation layer, authentication, domain services, data access (repositories), and physical storage.

```text
┌─────────────────────────────────────────────────────────────┐
│                       HTTP Client                           │
│           (Web Frontend / Postman / Automated Tests)        │
└──────────────────────────────┬──────────────────────────────┘
                               │ HTTP / JSON
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Application                      │
│                  (backend/app/main.py)                      │
│                                                             │
│  - Route Registration (/api/v1/users, /projects, /documents)│
│  - Dependency Injection (get_db, get_current_db_user)       │
└──────────────┬──────────────────────────────┬───────────────┘
               │                              │
               │ Bearer Token Verification    │ Session Management
               ▼                              ▼
┌──────────────────────────────┐ ┌────────────────────────────┐
│   Supabase JWKS ES256 Verif. │ │       SQLAlchemy 2.0       │
│   (backend/app/core/security.py) │ │   (backend/app/db/session) │
└──────────────────────────────┘ └─────────────┬──────────────┘
                                               │
                                               ▼
┌─────────────────────────────────────────────────────────────┐
│                       Service Layer                         │
│  - UserService (Provisioning & Identity Resolution)         │
│  - ProjectService (Workspace Isolation & CRUD)              │
│  - DocumentService (Ingestion, Extraction & File Mgmt)      │
└──────────────┬──────────────────────────────┬───────────────┘
               │                              │
               │ Repository Query             │ Physical File I/O
               ▼                              ▼
┌──────────────────────────────┐ ┌────────────────────────────┐
│      PostgreSQL 18.6 DB      │ │   Local File Storage       │
│   - users table              │ │ (backend/storage/documents/│
│   - projects table           │ │      <project_id>/)        │
│   - documents table          │ │                            │
└──────────────────────────────┘ └────────────────────────────┘
```

---

## 2. Component Responsibilities (Actual Implementation)

| Layer / Component | Location | Responsibility |
| :--- | :--- | :--- |
| **API Entry Point** | `backend/app/main.py` | Initializes FastAPI application instance, configures router prefixes (`/api/v1`), and provides basic health check endpoints. |
| **Dependency Injection** | `backend/app/api/dependencies.py` | Supplies scoped database sessions (`get_db`), extracts and validates Supabase Bearer tokens (`get_current_user`), and provisions/resolves local PostgreSQL user records (`get_current_db_user`). |
| **Auth Verifier** | `backend/app/core/security.py` | Verifies Supabase ES256 JWTs using `PyJWKClient` against the JWKS endpoint. Keys cached 300s. Returns `AuthenticatedUser` dataclass. JWKS errors surface as HTTP 503. |
| **Supabase Client** | `backend/app/core/supabase.py` | Initializes `supabase-py` client (retained for future Supabase Storage/DB calls; no longer used for token verification). |
| **Database Engine** | `backend/app/db/session.py`, `base.py` | Manages PostgreSQL engine with connection pooling (`pool_pre_ping=True`), `SessionLocal` factory, and declarative base class (`Base`). |
| **Users Module** | `backend/app/modules/users/` (models.py, schemas.py, repository.py, service.py, router.py) | Exposes `GET /api/v1/users/me`, maps local `User` entity, and provides idempotent `UserRepository` data access and `UserService` provisioning logic. |
| **Projects Module** | `backend/app/modules/projects/` (models.py, schemas.py, repository.py, service.py, router.py) | Manages research workspace lifecycle (CRUD), enforces user ownership filtering (`owner_id == user.id`), and handles project pagination. Uses `ProjectRepository` for data access and `ProjectService` for business orchestration and filesystem cascading cleanup. |
| **Documents Module** | `app/modules/documents/` (router, schemas, models, repository, service, processors) | Complete feature package handling file upload, file validation, storage on disk, text extraction (PDF via `pypdf`, TXT/MD), metadata computation, download streaming, and deletion. |
| **Chunks Module** | `app/modules/chunks/` (models, schemas, repository, service, chunkers) | Dedicated feature module segmenting normalized text into ordered, overlapping chunks via `RecursiveTextSplitter` and persisting them to `document_chunks`. |
| **Search Module** | `app/modules/search/` (router, schemas, repository, service) | Executes project-scoped semantic vector searches using native pgvector cosine distance (`<=>`), strict project ownership enforcement, and citation response formatting. |
| **AI Embedding Layer**| `app/ai/embeddings/` (`base.py`, `cloudflare.py`, `factory.py`) | Sole production embedding provider: Cloudflare Workers AI `@cf/qwen/qwen3-embedding-0.6b` (`CloudflareEmbeddingService`) generating 1024-dim L2-normalized vectors; guarded by `ALLOW_PAID_MODELS=false`. |
| **AI LLM Layer** | `app/ai/llm/` (`base.py`, `openrouter.py`, `local.py`, `factory.py`) | Free-tier OpenRouter `google/gemma-4-26b-a4b-it:free` adapter (`OpenRouterLLMClient`, `allow_fallbacks: false`) for summarization, study notes, and RAG; `LocalExtractiveLLMClient` available only when `LLM_PROVIDER=mock`. |
| **AI Exceptions** | `app/ai/exceptions.py` | Typed error taxonomy distinguishing auth (`401`/`403`), quota exhaustion (`429`), rate limits, timeouts (`504`), provider unavailability (`503`), and invalid/malformed responses (`502`). |
| **Custom DB Types** | `app/db/types.py` | `SafeVector(TypeDecorator)` supporting native `pgvector.sqlalchemy.Vector(1024)` on PostgreSQL and JSON arrays on SQLite with strict 1024-dim validation and boolean rejection. |
| **RAG, Conversations & Citations** | `app/modules/{rag,conversations,citations}/` | XML-bounded retrieval (`retriever.py`, `context_builder.py`, `prompt_builder.py`), citation guardrail (`citations/`), and persistent project conversations (`conversations/`). |
| **Processors Sub-package**| `app/modules/documents/processors/` | Specialized content processing sub-package: dispatcher (`extraction.py`), normalizer (`normalizer.py`), and format parsers (`pdf.py`, `text.py`, `metadata.py`). |
| **Schema Migrations** | `backend/migrations/` | Alembic environment maintaining linear, version-controlled schema revisions. |

---

## 3. End-to-End Request & Data Flows

### Flow 1: Authenticated Request & User Provisioning
When a client sends an authenticated request to `GET /api/v1/users/me` (or any protected endpoint):

```text
Client                FastAPI Router         Dependencies          Supabase Cloud         Local PostgreSQL
  │                         │                     │                      │                    │
  │── GET /users/me ───────>│                     │                      │                    │
  │   Authorization: Bearer │                     │                      │                    │
  │                         │── resolve user ────>│                      │                    │
  │                         │                     │── verify token (JWKS ES256) >                    │
  │                         │                     │<─ AuthenticatedUser(id,email)│                    │
  │                         │                     │                                           │
  │                         │                     │── get_or_create_user(UUID, email) ───────>│
  │                         │                     │<─ return User (id: 1, email: "...") ──────│
  │                         │<─ inject User ──────│                                           │
  │<─ 200 OK (UserResponse)─│                     │                                           │
```

1. Client provides `Authorization: Bearer <token>`.
2. `get_current_user` extracts token and calls `verify_access_token(token)` which uses `PyJWKClient` to verify the ES256 signature against the Supabase JWKS public key.
3. If valid, returns an `AuthenticatedUser(id=UUID, email=str)` dataclass extracted from JWT claims.
4. `get_current_db_user` passes this UUID to `user_service.get_or_create_user()`.
5. If the user does not exist in local PostgreSQL, a new row is inserted and committed.
6. The resolved SQLAlchemy `User` instance is injected into the endpoint handler.

### Flow 2: Document Ingestion Pipeline & Background Lifecycle (ADR-008)
When a user uploads a document to `POST /api/v1/projects/{project_id}/documents/upload`:

```text
Client                Document Router        Document Service      File System       PostgreSQL        Background Worker
  │                         │                     │                     │                 │                   │
  │── POST multipart file ─>│                     │                     │                 │                   │
  │   (PDF / TXT / MD)      │── upload_document ─>│                     │                 │                   │
  │                         │                     │── verify project ────────────────────>│                   │
  │                         │                     │<─ project exists ─────────────────────│                   │
  │                         │                     │── validate format & size limit        │                   │
  │                         │                     │── write file (uuid_name) ────────────>│                   │
  │                         │                     │── create Document (status: 'pending')>│                   │
  │                         │                     │<─ record committed ───────────────────│                   │
  │                         │                     │── register BackgroundTask ───────────────────────────────>│
  │<─ 201 Created (pending)─│<─ return Document ──│                                                           │
  │                         │                     │                                                           │── SessionLocal()
  │                         │                     │                                       │<── claim (status: 'processing')
  │                         │                     │                                       │── read file bytes ────────────>
  │                         │                     │                                       │── process_document_content()
  │                         │                     │                                       │   (normalize_text & validate)
  │                         │                     │                                       │<── update 'completed' / 'failed'
```

1. File streaming enforces `MAX_UPLOAD_SIZE_BYTES` (25MB) and checks PDF signatures (`%PDF-`).
2. Stored on disk under `backend/storage/documents/<project_id>/<prefix>_<filename>`.
3. Created in database with `status = "pending"`.
4. Registered with FastAPI `BackgroundTasks`, returning `201 Created` immediately.
5. In-process background task runs with strict 4-phase transaction separation (Milestone 4.1):
   - **Phase A (Claim):** Atomically claims record (`status = "processing"`, increments `processing_attempts`) and commits immediately for concurrency isolation.
   - **Phase B (Prepare):** Reads file from disk, normalizes text (`normalizer.py`), and generates chunk structures in memory without holding a database transaction.
   - **Phase C (Final Transaction):** Replaces chunks (`ChunkService.create_chunks_for_document`) and marks status `completed` (`DocumentRepository.update_processing_success`) within a single database transaction. If any error occurs, the transaction rolls back, preserving previous chunks.
   - **Phase D (Failure Recording):** If processing or persistence fails, errors are recorded and committed in a clean, separate transaction (`status = "failed"`).
6. Preserves original physical file on disk for inspection or manual retry (`POST /api/v1/documents/{id}/retry`).

#### BackgroundTasks Operational Limitations
FastAPI `BackgroundTasks` executes in-process on the Uvicorn AnyIO thread pool. Tasks are non-durable across process crashes, server restarts, or redeployments. If the application crashes during execution:
- A crash during Phase A/B/C leaves the document in `processing` in PostgreSQL (with no partial chunks committed from Phase C).
- Automatic crash recovery is not implemented; crash recovery requires manual retry (`POST /api/v1/documents/{document_id}/retry`) or future startup reconciliation.
- For multi-node distributed scaling and automatic worker heartbeats/reconciliation, ADR-008 specifies migrating from `BackgroundTasks` to RQ + Valkey.

### Flow 3: Semantic Literature Search with Free-Tier Embeddings and pgvector (Milestone 6+)
When a user searches project literature via `POST /api/v1/projects/{project_id}/search`:

```text
Client                 Search Router          Search Service        Embedding Service       Search Repository      PostgreSQL + pgvector
  │                          │                      │                       │                       │                       │
  │── POST /search ─────────>│                      │                       │                       │                       │
  │   (query, limit: 10)     │── search_literature ─>│                       │                       │                       │
  │                          │                      │── verify project ─────────────────────────────┼──────────────────────>│ (ProjectRepo)
  │                          │                      │<─ project verified ───────────────────────────┼───────────────────────│
  │                          │                      │── embed_query(query) ─>│                      │                       │
  │                          │                      │<─ 1024-dim vector ────│                      │                       │
  │                          │                      │── search_chunks ─────────────────────────────>│                       │
  │                          │                      │   (proj_id, vector, limit)                    │── SELECT <=> distance>│
  │                          │                      │                                               │<─ chunk rows + dist ──│
  │                          │                      │<─ raw chunk tuples ───────────────────────────│                       │
  │                          │                      │── format SearchResponse (score = 1 - dist)    │                       │
  │<─ 200 OK (SearchResponse)│<─ return response ───│                                               │                       │
```

1. **Authentication & Input Validation:** Client Bearer token is verified; `SearchRequest` schema validates query is non-empty, non-whitespace, and `limit` is between 1 and 50 (rejecting invalid input with HTTP 422).
2. **Canonical Tenant Ownership:** `ProjectRepository.get_by_id(db, project_id=project_id, owner_id=user.id)` verifies ownership. If nonexistent or belonging to another user, returns `HTTP 404 Not Found` immediately (preventing resource existence leakage).
3. **Query Embedding Inference:** `CloudflareEmbeddingService.embed_query(query)` generates an L2-normalized 1024-dimensional float vector via `@cf/qwen/qwen3-embedding-0.6b` using identical preprocessing as document indexing, and filters search results strictly to matching `c.embedding_model`.
4. **Vector Retrieval in PostgreSQL:**
   - Filters chunks strictly by `documents.project_id = :project_id`, `documents.status = 'completed'`, and `c.embedding IS NOT NULL`.
   - Native pgvector operator computes cosine distance: `ORDER BY (c.embedding <=> :query_vector) ASC, c.id ASC LIMIT :limit`.
   - SQLite test fallback: Safely deserializes JSON vectors, verifies dimensions, computes dot products, and orders by `(cosine_dist, chunk_id)` with identical deterministic tie-breaking.
5. **Response Formatting:**
   - Computes citation-ready similarity score: $\max(0.0, \min(1.0, 1.0 - \text{distance}))$.
   - Populates `SearchResultItem` containing `document_id`, `document_filename`, `chunk_id`, `chunk_index`, `content`, `character_count`, `metadata`, and `similarity_score`.
   - Raw vector embeddings are excluded from API response payloads.
   - Sets `total_results = len(results)` without costly full-table sequential counts.

---

## 4. Architectural Inconsistencies & Consolidation Strategy

Inspection of the active codebase confirms three competing structural patterns (documented in [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)):
1. **Users Module:** Uses traditional horizontal layers (`app/api/v1/users.py`, `app/schemas/user.py`, `app/services/user_service.py`, `app/modules/users/model.py`).
2. **Projects Module:** Uses hybrid co-location (`app/api/v1/projects/routes.py`, `app/modules/projects/schemas.py`, `app/services/project_service.py`, with an orphaned shim at `app/modules/projects/service.py`).
3. **Documents Module:** Uses full feature co-location (`app/modules/documents/` containing router, service, repository, schemas, models, and processors).

> **Architectural Decision (ADR-006):** The pattern established by `documents` is accepted as the standard. During structural consolidation:
> - `projects` will absorb its service and router into `backend/app/modules/projects/`.
> - `users` will absorb its service, schemas, and router into `backend/app/modules/users/`.
> - Unused shims (`modules/projects/service.py`, `modules/documents/model.py`, `schemas/auth.py`) will be removed.
> - Legacy directories `backend/app/schemas/` and `backend/app/services/` will be eliminated.

---

## 5. Planned Architecture (Future Milestones)

The planned target architecture extends the system into a complete AI research environment:

```text
                          ┌────────────────────────┐
                          │   Document Ingestion   │
                          │   (app/modules/docs)   │
                          └───────────┬────────────┘
                                      │ Extracted Text
                                      ▼
                          ┌────────────────────────┐
                          │   Chunking Pipeline    │ (500 tokens, 100 overlap)
                          │  (app/modules/chunks)  │
                          └───────────┬────────────┘
                                      │ Text Chunks
                                      ▼
                          ┌────────────────────────┐
                          │   Embedding Service    │ (Cloudflare @cf/qwen/qwen3-embedding-0.6b)
                          │  (app/ai/embeddings)   │
                          └───────────┬────────────┘
                                      │ 1024-dim Vectors
                                      ▼
                          ┌────────────────────────┐
                          │  PostgreSQL + pgvector │ (HNSW Indexing)
                          └───────────┬────────────┘
                                      │ Vector Similarity Search
                                      ▼
                          ┌────────────────────────┐
                          │  RAG Retrieval Engine  │ (Context Builder + Citations)
                          │   (app/modules/rag)    │
                          └───────────┬────────────┘
                                      │ Grounded Prompt
                                      ▼
                          ┌────────────────────────┐
                          │     LLM Generation     │ (OpenRouter google/gemma-4-26b-a4b-it:free)
                          │     (app/ai/llm/)      │
                          └────────────────────────┘
```

- **Chunking Pipeline (`modules/chunks`):** Breaking extracted text into chunks with character offsets and page references.
- **pgvector Extension:** PostgreSQL extension enabling high-performance vector similarity search directly in SQL.
- **Embedding Factory (`ai/embeddings`):** Consolidated Cloudflare Workers AI (`@cf/qwen/qwen3-embedding-0.6b`) embedding interface enforcing free-only policy and 1024-dim vector parity.
- **RAG & Citation Engine (`modules/rag`):** Context assembler and prompt builder ensuring answers cite source documents and page numbers.
- **Background Worker Layer (`workers/`):** Asynchronous worker queue (FastAPI BackgroundTasks or Celery/Redis) to process large PDF files out-of-band without blocking HTTP request workers.
- **Optional Knowledge Graph (`modules/knowledge_graph`):** Entity and relationship mapping across literature, evaluated for Neo4j or relational graph modeling.
