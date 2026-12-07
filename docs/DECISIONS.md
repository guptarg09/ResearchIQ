# ResearchIQ — Architecture Decision Records (ADR)

> **Status:** Active Decision Log  
> **Related Documents:** [ARCHITECTURE.md](ARCHITECTURE.md) | [CURRENT_STATE.md](CURRENT_STATE.md) | [ROADMAP.md](ROADMAP.md) | [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)

---

## Decision Index

| ID | Title | Date | Status |
| :--- | :--- | :--- | :--- |
| **ADR-001** | [Hybrid Identity Architecture (Supabase Auth + Local User Entity)](#adr-001-hybrid-identity-architecture) | October 2026 | **Accepted** |
| **ADR-002** | [Framework Selection: FastAPI, SQLAlchemy 2.0 & Pydantic v2](#adr-002-framework-selection-fastapi-sqlalchemy-20--pydantic-v2) | October 2026 | **Accepted** |
| **ADR-003** | [Database Schema Evolution with Alembic](#adr-003-database-schema-evolution-with-alembic) | October 2026 | **Accepted** |
| **ADR-004** | [In-Memory SQLite Isolation for Automated Testing](#adr-004-in-memory-sqlite-isolation-for-automated-testing) | October 2026 | **Accepted** |
| **ADR-005** | [Local Filesystem Storage for Document Files](#adr-005-local-filesystem-storage-for-document-files) | October 2026 | **Accepted** |
| **ADR-006** | [Standardization on Co-located Feature Module Structure](#adr-006-standardization-on-co-located-feature-module-structure) | October 2026 | **Accepted** |
| **ADR-007** | [Local JWT Verification vs Remote Supabase API Call](#adr-007-local-jwt-verification-vs-remote-supabase-api-call) | October 2026 | **Accepted** |
| **ADR-008** | [Document Ingestion Background Processing Architecture](#adr-008-document-ingestion-background-processing-architecture) | November 2026 | **Accepted** |
| **ADR-009** | [Mandatory 12-Step Agent Development Workflow and Educational Handoff](#adr-009-mandatory-12-step-agent-development-workflow-and-educational-handoff) | October 2026 | **Accepted** |
| **ADR-010** | [Knowledge Graph Architecture: PostgreSQL Relational Graph vs Neo4j](#adr-010-knowledge-graph-architecture-postgresql-relational-graph-vs-neo4j) | Proposed | **Pending Evaluation** |

---

## Detailed Records

### ADR-001: Hybrid Identity Architecture

- **Date:** October 2026
- **Status:** **Accepted**
- **Context:** ResearchIQ needs secure user authentication, signup, password hashing, and token issuance. We had to decide whether to build a custom auth system (passwords, JWT generation, password resets) or use an external identity provider.
- **Considered Options:**
  1. *Custom Auth:* Store hashed passwords with `bcrypt` in local PostgreSQL, write token generation endpoints.
  2. *Supabase Auth Only:* Rely entirely on Supabase for both identity and application data storage via PostgREST.
  3. *Hybrid Model:* Use Supabase Auth as external identity provider, but maintain a local `users` table in PostgreSQL mapped by `supabase_user_id` (UUID).
- **Decision:** **Option 3 (Hybrid Model).** Supabase handles authentication tokens and user management. On first authenticated API request, the backend automatically provisions a local `User` record with an internal integer ID.
- **Consequences:**
  - *Positive:* Outsources complex authentication security (OAuth, email verification, session tokens) while keeping application tables and foreign keys fully within our own PostgreSQL database.
  - *Negative:* Requires mapping between Supabase UUID and local user ID; requires network token verification until local JWT verification is implemented (see ADR-007).

---

### ADR-002: Framework Selection: FastAPI, SQLAlchemy 2.0 & Pydantic v2

- **Date:** October 2026
- **Status:** **Accepted**
- **Context:** The system requires high asynchronous concurrency for file ingestion, strict type validation, and robust database persistence.
- **Considered Options:**
  1. *Django + Django REST Framework:* Heavyweight, synchronous ORM, built-in admin.
  2. *Flask + SQLAlchemy:* Lightweight, but lacks native async and automatic OpenAPI documentation.
  3. *FastAPI + SQLAlchemy 2.0 + Pydantic v2:* Modern Python type hints, automatic schema generation, high performance.
- **Decision:** **Option 3 (FastAPI + SQLAlchemy 2.0 + Pydantic v2).**
- **Consequences:**
  - *Positive:* Automatic OpenAPI documentation, high performance, strict compile-time and runtime type checking using modern Python 3.12+ features.
  - *Negative:* Async database operations require careful session management.

---

### ADR-003: Database Schema Evolution with Alembic

- **Date:** October 2026
- **Status:** **Accepted**
- **Context:** Database schemas must evolve predictably across development, staging, and production environments.
- **Considered Options:**
  1. *Manual SQL Scripts:* Prone to human error, lacks rollback tracking.
  2. *SQLAlchemy `create_all()` on Startup:* Destructive, cannot perform safe column alterations or rollbacks in production.
  3. *Alembic Schema Migrations:* Industry standard for SQLAlchemy, supports autogeneration and reversible migrations.
- **Decision:** **Option 3 (Alembic).**
- **Consequences:**
  - *Positive:* Every schema change is version-controlled, testable, and reversible.
  - *Negative:* Requires discipline to run migration commands whenever models change.

---

### ADR-004: In-Memory SQLite Isolation for Automated Testing

- **Date:** October 2026
- **Status:** **Accepted**
- **Context:** Tests must execute rapidly without requiring a running PostgreSQL instance or risking corruption of developer data.
- **Considered Options:**
  1. *Testing against Local PostgreSQL:* Accurate, but requires external service running, slower, risks test pollution.
  2. *Dockerized PostgreSQL in Test Harness (Testcontainers):* Slower startup time for unit testing.
  3. *In-Memory SQLite with StaticPool:* Instantaneous startup, zero external dependencies, perfect test isolation.
- **Decision:** **Option 3 (In-Memory SQLite).** `backend/tests/conftest.py` overrides `get_db` to yield an isolated SQLite session initialized with `Base.metadata.create_all()`.
- **Consequences:**
  - *Positive:* Test suite runs 28 tests in ~1.5s with zero external infrastructure required.
  - *Negative:* SQLite does not support PostgreSQL-specific types natively (e.g. `pgvector`, native UUID columns require compatibility consideration during vector testing).

---

### ADR-005: Local Filesystem Storage for Document Files

- **Date:** October 2026
- **Status:** **Accepted**
- **Context:** During initial development of Milestones 1–3, uploaded research documents must be stored and read for text extraction.
- **Considered Options:**
  1. *Amazon S3 / Supabase Storage:* Cloud-native, but introduces external cloud dependencies and credentials during local development.
  2. *Database BLOBs (PostgreSQL `bytea`):* Bloats database backups, poor performance for large PDF files.
  3. *Local Filesystem Storage (`backend/storage/`):* Simple, self-contained, zero cloud cost during early phases.
- **Decision:** **Option 3 (Local Filesystem).** Files are stored under `backend/storage/documents/<project_id>/<uuid>_<filename>`.
- **Consequences:**
  - *Positive:* Fast, completely local development workflow.
  - *Negative:* Non-distributed; must be abstracted behind a storage interface before multi-instance production deployment. Must be properly mocked during testing to avoid disk pollution.

---

### ADR-006: Standardization on Co-located Feature Module Structure

- **Date:** October 2026
- **Status:** **Accepted**
- **Context:** The codebase accumulated multiple organization styles: `users` used layer-based folders (`api/`, `services/`, `schemas/`), `projects` used a hybrid pattern, and `documents` used a co-located package (`app/modules/documents/`).
- **Considered Options:**
  1. *Strict Layer Separation:* All routes in `app/api/`, all services in `app/services/`, all models in `app/models/`.
  2. *Co-located Feature Modules:* Each business domain has its own folder containing router, schemas, models, repository, and service.
- **Decision:** **Option 2 (Co-located Feature Modules).** The pattern used in `app/modules/documents/` is accepted as the standard for all existing and future modules (`search`, `rag`, `chunks`).
- **Consequences:**
  - *Positive:* High cohesion, easy to navigate, simplifies testing and refactoring.
  - *Negative:* Existing `users` and `projects` code must be cleaned up to match this pattern. Unused shims must be removed.

---

### ADR-007: Local JWT Verification vs Remote Supabase API Call

- **Date:** October 2026
- **Status:** **Accepted**
- **Context:** Previously, `get_current_user` called `supabase.auth.get_user(token)` via an outbound HTTPS API call on every request, adding ~150–350ms of network latency and creating an external availability dependency.
- **Decision:** Implement stateless local signature verification using asymmetric ES256 JWKS via `PyJWKClient` in [app/core/security.py](file:///D:/ResearchIQ/backend/app/core/security.py).
  - Pinned strictly to `HS256` (rejects `none`, `RS256`, etc.).
  - Controlled via explicit feature flag `ENABLE_LOCAL_JWT_VERIFICATION` (default `False`).
  - Startup validation verifies `SUPABASE_JWT_SECRET` is populated and ≥32 characters before enabling local mode.
  - Remote verification is preserved as the default path for zero-downtime operational rollback.
  - Strict validation of required claims: `exp` (with 60s leeway), `iss` (`{SUPABASE_URL}/auth/v1`), `aud` (`authenticated`), and `sub` (valid RFC 4122 UUID).
- **Consequences:**
  - *Positive:* Verification latency reduced from ~200ms to <0.1ms (~88 microseconds p50); eliminated external network dependency for authenticated API endpoints.
  - *Negative:* Accepts tokens until embedded `exp` elapses; server-side user deletion or session revocation in Supabase takes effect upon token expiration rather than instantaneously.

---

### ADR-008: Document Ingestion Background Processing Architecture

- **Date:** November 2026
- **Status:** **Accepted**
- **Context:** Milestone 3 requires moving CPU-bound document text extraction, normalization, and persistence out of the blocking HTTP request-response cycle into an asynchronous processing lifecycle (`pending` -> `processing` -> `completed` | `failed`). We evaluated three architectures:
  1. *FastAPI BackgroundTasks with DB State Machine:* In-process AnyIO thread pool execution, zero external dependencies, atomic database claiming, and failure recording.
  2. *RQ + Redis/Valkey:* External Redis broker and separate worker process daemon.
  3. *Celery + Redis/RabbitMQ:* Full distributed task queue and worker cluster.
- **Decision:** **Option 1 (FastAPI BackgroundTasks with DB State Machine).**
  - Use FastAPI's native `BackgroundTasks` to trigger `DocumentService.process_document_task(document_id)`.
  - The worker uses an independent database session (`SessionLocal`) separate from the HTTP request scope.
  - Document lifecycle transitions: `pending` -> `processing` -> `completed` | `failed`.
  - Atomically claim tasks via `DocumentRepository.claim_for_processing` to prevent duplicate or concurrent execution.
  - Store user-safe failure details in `Document.error_message`, and track attempts via `processing_attempts` (capped at 3).
  - Defer external message brokers (Redis/Valkey) to Milestone 5 or when multi-node horizontal scaling is demonstrably needed.
- **Consequences:**
  - *Positive:* Zero new infrastructure dependencies (no Redis or Docker required); maintains 100% test isolation with in-memory SQLite running the full 80-test suite in ~3 seconds; instant `201 Created` response on file upload.
  - *Negative:* In-process tasks are non-durable across Uvicorn process restarts or crashes. In-flight tasks dropped during a restart remain in `processing` or `pending` and must be manually retried or recovered.
- **Limitations & Replacement Path:** Designed with clean service boundaries (`process_document_task` takes primitive integers `document_id`, `project_id`) allowing straightforward drop-in replacement by RQ or Celery workers in the future without modifying business logic.

---

### ADR-009: Mandatory 12-Step Agent Development Workflow and Educational Handoff

- **Date:** October 2026
- **Status:** **Accepted**
- **Context:** AI-assisted development across disconnected chat sessions risks regressions, architectural drift, unverified claims of functionality, and blind code duplication without user comprehension.
- **Decision:** All AI coding agents must strictly adhere to the 12-step engineering workflow specified in `AGENTS.md`:
  1. Context and code inspection before modification.
  2. Treating source code and verified tests as truth, not notes or plans.
  3. Pre-implementation alignment (state problem, expected behavior, files, risks, tests; ask on ambiguity).
  4. Small, discrete increments.
  5. Educational explanations of what each file does and why so the user understands the codebase.
  6. Secure coding and tenant isolation on all database access.
  7. Empirical test reporting with exact commands and output.
  8. Pre-completion diff and security inspection.
  9. Continuous documentation synchronization.
  10. Standardized task handoff reporting.
  11. Explicit user approval gate before destructive actions or code execution.
  12. Rigorous standard for production readiness requiring holistic operational evidence.
- **Consequences:**
  - *Positive:* Predictable, high-trust pair programming; protects the user from silent breakage; ensures deep learning and code ownership.
  - *Negative:* Requires discipline and slightly more conversational structure before writing code.

---

### ADR-010: Knowledge Graph Architecture: PostgreSQL Relational Graph vs Neo4j

- **Date:** October 2026
- **Status:** **Pending Evaluation (Proposed)**
- **Context:** Milestone 7 proposes cross-literature concept and entity relationship mapping. We must evaluate whether to introduce a dedicated graph database (Neo4j) or model relationships natively in PostgreSQL.
- **Considered Options:**
  1. *Neo4j:* Native graph storage, Cypher query language, efficient deep graph traversals. Adds an additional database service, operational maintenance, and synchronization complexity.
  2. *PostgreSQL Relational Graph (`nodes`, `edges` tables with Recursive CTEs):* Utilizes the existing PostgreSQL database, zero added infrastructure, sufficient for 2-to-3 hop traversals.
- **Recommendation:** Begin with relational graph tables in PostgreSQL; migrate to Neo4j only if graph complexity or scale demonstrably outgrows relational recursion.

---

### ADR-011: Document Chunking Strategy: Hierarchical Recursive Text Segmentation

- **Date:** November 2026
- **Status:** **Accepted**
- **Context:** Milestone 4 requires segmenting normalized academic literature into structured, overlapping chunks suitable for downstream vector embeddings (Milestone 5) and grounded RAG retrieval (Milestone 7). We evaluated three chunking approaches:
  1. *Fixed-Character Chunking:* Arbitrary character slicing ignoring linguistic boundaries. Highly prone to cutting sentences and words mid-token.
  2. *External Framework Tokenizer Splitter (e.g. LangChain + tiktoken):* Splits strictly on tokenizer tokens. Introduces heavy external framework dependencies and model-specific tokenizer coupling.
  3. *Native Hierarchical Recursive Text Segmentation:* Splits recursively along natural linguistic boundaries (`\n\n` -> `\n` -> sentence terminators -> words) with character slicing fallback. Implemented purely with Python standard library.
- **Decision:** **Option 3 (Native Hierarchical Recursive Text Segmentation).**
  - Implement `RecursiveTextSplitter` in [app/modules/chunks/chunkers/recursive.py](file:///D:/ResearchIQ/backend/app/modules/chunks/chunkers/recursive.py).
  - Configurable defaults: `chunk_size = 1000` characters, `chunk_overlap = 200` characters (15–20% overlap).
  - Priority separators: `["\n\n", "\n", ". ", "! ", "? ", "; ", " ", ""]`.
  - Store sequential `chunk_index`, `character_count`, and positional offsets (`start_char_idx`, `end_char_idx`) in `document_chunks` table.
  - Atomically purge stale chunks on document retry to guarantee idempotency and zero duplicate chunks.
- **Consequences:**
  - *Positive:* Preserves semantic context of complete paragraphs and sentences; zero new dependencies; deterministic ordering; execution takes <1ms per page; test suite remains fast and isolated.
  - *Negative:* Character counts approximate token counts (~200–250 tokens for 1000 characters), which is conservative enough to avoid token overflow in embedding models.
