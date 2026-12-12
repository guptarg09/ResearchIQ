# ResearchIQ — Project Structure Guide

> **Status:** Active Reference Document  
> **Last Verified:** December 6, 2026  
> **Related Documents:** [ARCHITECTURE.md](ARCHITECTURE.md) | [CURRENT_STATE.md](CURRENT_STATE.md) | [DECISIONS.md](DECISIONS.md) | [ROADMAP.md](ROADMAP.md)

---

## 1. Actual Current Repository Structure

The following directory tree reflects the **real, verified filesystem state** of ResearchIQ. Every listed file and folder has been confirmed via direct repository inspection.

```text
D:\ResearchIQ\
├── .env                                # Local secrets & DB connection strings (Git-ignored, sensitive)
├── .gitignore                          # Git exclusion rules (+ commented target design notes)
├── AGENTS.md                           # AI coding agent engineering rules & mandatory 12-step workflow
├── readme.md                           # High-level project introduction
│
├── details/                            # Historical project notes & learning workflow (Git-ignored)
│   ├── gpt.md                          # Incremental build log & technical rationale
│   ├── image-1.png                     # Architectural data flow diagram
│   └── my_readme.md                    # Learning notes & component lifecycle explanation
│
├── docs/                               # Persistent Documentation Suite (12 Core + 1 Supporting)
│   ├── API_REFERENCE.md                # Implemented endpoint specs & request/response schemas
│   ├── ARCHITECTURE.md                 # System architecture, data flows, and module design
│   ├── CHANGELOG.md                    # Chronological record of verified changes
│   ├── CURRENT_STATE.md                # Active implementation status, bugs, and production audit
│   ├── DATA_MODELS.md                  # Database entities, columns, constraints, and migrations
│   ├── DECISIONS.md                    # Architecture Decision Records (ADRs 001–009)
│   ├── details.md                      # Documentation system specification & objectives
│   ├── PRODUCT_SPEC.md                 # Product vision, requirements, user journey, and scope
│   ├── PROJECT_STRUCTURE.md            # Actual vs. proposed repository structure (This file)
│   ├── ROADMAP.md                      # Prioritized, dependency-aware development milestones
│   ├── SECURITY.md                     # Security controls, threat checklist, and IDOR prevention
│   ├── SETUP.md                        # Local development installation & troubleshooting guide
│   └── TESTING.md                      # Test suite organization, commands, and isolation rules
│
├── frontend/                           # React 19 + TypeScript + Vite 8 Web Application
│   ├── .env                            # Local frontend environment variables (Git-ignored)
│   ├── .env.example                    # Template environment variables for frontend
│   ├── .gitignore                      # Frontend-specific ignore rules
│   ├── index.html                      # HTML entrypoint with Inter font preconnect
│   ├── package.json                    # Frontend dependencies and scripts
│   ├── tsconfig.json                   # TypeScript project references
│   ├── tsconfig.app.json               # Strict compiler options for application code
│   ├── vite.config.ts                  # Vite build, Tailwind v4 plugin & backend API proxy
│   ├── scripts/                        # Frontend Automated Verification Scripts
│   │   ├── verify_app_shell.mjs        # Automated test suite for AppLayout, Sidebar, Header & router
│   │   └── verify_auth_integration.mjs # Automated test script for auth, schemas & backend contract
│   ├── public/                         # Static assets
│   │   └── favicon.svg                 # ResearchIQ branded favicon
│   └── src/                            # Application Source Code
│       ├── App.tsx                     # Root application container & router provider
│       ├── main.tsx                    # React DOM root render
│       ├── index.css                   # Global styles & Tailwind v4 theme bindings
│       ├── app/                        # App-level routing and providers
│       │   ├── providers.tsx           # TanStack Query & AuthProvider context tree
│       │   ├── query-client.ts         # QueryClient instance with cache defaults
│       │   └── router.tsx              # React Router v7 browser router configuration
│       ├── context/                    # Authentication State & Context
│       │   ├── auth-context-base.ts    # React Context definition
│       │   ├── AuthContext.tsx         # AuthProvider component with session restore & lifecycle
│       │   └── useAuth.ts              # Consumer hook for auth context
│       ├── components/                 # Component Library
│       │   ├── auth/                   # Authentication Guards & Routing Wrappers
│       │   │   ├── ProtectedRoute.tsx  # Guard redirecting unauthenticated users to /login
│       │   │   └── PublicOnlyRoute.tsx # Guard redirecting authenticated users away from auth
│       │   ├── layout/                 # Layout & Shell Components
│       │   │   ├── AppLayout.tsx       # Shared application shell with sidebar & header
│       │   │   ├── Sidebar.tsx         # Left sidebar navigation with desktop & mobile drawer
│       │   │   ├── Header.tsx          # Top header with global search & profile dropdown
│       │   │   ├── HomeShellView.tsx   # Simplified welcome, quick actions & projects overview at /
│       │   │   └── PlaceholderView.tsx # Shell view for upcoming routes (/notes)
│       │   └── ui/                     # Design-token aligned atomic components
│       │       ├── Badge.tsx           # Tag / status indicator pill
│       │       ├── Button.tsx          # Interactive button with variants & sizes
│       │       ├── Card.tsx            # Surface card container
│       │       └── Input.tsx           # Form input with floating focus, icons & errors
│       ├── pages/                      # Page Views
│       │   ├── auth/                   # Authentication Pages
│       │   │   ├── LoginPage.tsx       # Sign-in page with Zod validation & error alert
│       │   │   └── SignupPage.tsx      # Sign-up page with confirmation notice & password match
│       │   ├── documents/              # Document & Literature Pages
│       │   │   ├── DocumentsPage.tsx   # Document library, project filter & status list
│       │   │   └── DocumentDetailPage.tsx # 3-tab view: Executive Summary, Structured Notes, Source
│       │   ├── projects/               # Projects Management
│       │   │   └── ProjectsPage.tsx    # Project grid, interactive details & document listing
│       │   ├── search/                 # Semantic Literature Search
│       │   │   └── SearchPage.tsx      # Qwen3 vector query interface & ranked chunk passages
│       │   ├── ai-research/            # AI Research Assistant
│       │   │   └── AIResearchPage.tsx  # Grounded RAG roadmap status & verified alternative links
│       │   ├── knowledge-graph/        # Knowledge Graph
│       │   │   └── KnowledgeGraphPage.tsx # Entity extraction roadmap status & conceptual links
│       │   └── settings/               # Workspace Settings
│       │       └── SettingsPage.tsx    # Account info, storage quota, hardware specs & logout
│       ├── features/                   # Domain Feature Modules
│       │   ├── projects/               # Projects Data Layer & Modals
│       │   │   ├── api.ts              # API client methods for projects CRUD
│       │   │   ├── hooks.ts            # React Query hooks (useProjects, useProject, etc.)
│       │   │   └── components/         # Feature-specific modals
│       │   │       ├── CreateProjectModal.tsx # Project creation dialog
│       │   │       └── EditProjectModal.tsx   # Project renaming and description edit dialog
│       │   ├── documents/              # Documents Data Layer & Modals
│       │   │   ├── api.ts              # API client methods for documents CRUD & upload
│       │   │   ├── hooks.ts            # React Query hooks (useProjectDocuments, useDocument, etc.)
│       │   │   └── UploadDocumentModal.tsx # Drag-and-drop document upload dialog
│       │   └── search/                 # Semantic Search Data Layer
│       │       ├── api.ts              # API client methods for POST /projects/{id}/search
│       │       └── hooks.ts            # React Query hook useProjectSearch
│       ├── lib/                        # Core Utilities & Clients
│       │   ├── api-client.ts           # Centralized Axios client with dynamic Bearer token
│       │   ├── auth-validation.ts      # Zod validation schemas & react-hook-form resolver
│       │   ├── supabase.ts             # Supabase client initializer
│       │   └── utils.ts                # Tailwind class merger (cn) & formatting helpers
│       ├── styles/                     # CSS & Design Tokens
│       │   └── theme.css               # Design tokens matching authoritative visual specification
│       └── types/                      # TypeScript Domain Interfaces
│           ├── index.ts                # Domain models mirroring FastAPI schemas
│           └── auth.ts                 # Authentication state & credentials contracts
│
└── backend/                            # Application Backend Source Code
    ├── alembic.ini                     # Alembic database migration environment configuration
    ├── requirements.txt                # Production dependencies (UTF-8)
    ├── requirements-dev.txt            # Development & test tooling
    │
    ├── scripts/                        # Operational & Diagnostic Scripts
    │   ├── check_jwt_header.py         # Manual JWT header inspection
    │   ├── get_token.py                # Supabase authentication token retrieval
    │   ├── reconcile_storage.py        # Storage vs DB reconciliation tool
    │   └── test_supabase_auth.py       # Safe Supabase Auth integration check
    │
    ├── migrations/                     # Database Schema Migrations (Alembic)
    │   ├── env.py                      # Migration runtime script connecting SQLAlchemy models
    │   ├── README                      # Alembic environment notes
    │   ├── script.py.mako              # Template for newly generated migration revisions
    │   └── versions/                   # Chronological migration revisions (9 linear versions)
    │       ├── 55a74566852c_create_users_table.py
    │       ├── 064e8f10a9af_add_supabase_user_identity.py
    │       ├── 04ecc919e24c_create_projects_table.py
    │       ├── 0a164dc7a4cc_create_documents_table.py
    │       ├── 809719f789d0_add_document_processing_lifecycle_and_.py
    │       ├── 13b084f768d2_create_document_chunks_table.py
    │       ├── 9b11144099ae_add_embedding_to_document_chunks.py
    │       ├── c2d7816d2353_add_chunk_page_number_and_hnsw_index.py
    │       ├── 7fa8e486a10e_add_conversations_and_messages_tables.py
    │       └── 36792ab30053_add_embedding_model_to_document_chunks.py
    │
    ├── storage/                        # Local Physical File Storage
    │   └── documents/                  # Uploaded document files sandboxed by project_id
    │
    ├── tests/                          # Automated Pytest Test Suite
    │   ├── __init__.py                 # Test package marker
    │   ├── conftest.py                 # Global fixtures (SQLite in-memory DB, test client, mocks)
    │   ├── unit/                       # Pure unit & isolated service tests
    │   │   ├── __init__.py
    │   │   ├── test_auth_jwt.py        # JWKS ES256 authentication, caching, validation
    │   │   ├── test_chunks.py          # Recursive chunker, page_number spans, persistence
    │   │   ├── test_embeddings.py      # SafeVector dialect & Cloudflare embedding factory tests
    │   │   └── test_summarization.py   # Executive summary & extractive/LLM notes engine
    │   └── integration/                # FastAPI endpoint & multi-module workflow tests
    │       ├── __init__.py
    │       ├── test_main.py            # Health and root endpoint smoke tests
    │       ├── test_users.py           # Auth guards, local user auto-provisioning
    │       ├── test_projects.py        # Project CRUD, validation, tenant isolation
    │       ├── test_documents.py       # File upload, extraction, download, retry, deletion
    │       ├── test_search.py          # Vector semantic search, HNSW scoring, page_number
    │       └── test_rag.py             # Grounded RAG synthesis, citations & conversations
    │
    └── app/                            # FastAPI Application Code
        ├── __init__.py                 # Python package marker
        ├── main.py                     # App entry point, FastAPI instance & router registration
        │
        ├── api/                        # HTTP Presentation & Dependency Layer
        │   ├── __init__.py
        │   ├── router.py               # Central API router aggregating canonical feature routers
        │   └── dependencies.py         # DB session (get_db) & auth injection (get_current_db_user)
        │
        ├── core/                       # Core Infrastructure & Clients
        │   ├── __init__.py
        │   ├── config.py               # Central BaseSettings configuration
        │   ├── security.py             # ES256 JWKS token verification & caching
        │   └── supabase.py             # Supabase client initialization (consumes core.config)
        │
        ├── db/                         # Database Engine & Session Factory
        │   ├── __init__.py
        │   ├── base.py                 # SQLAlchemy DeclarativeBase base class
        │   ├── session.py              # PostgreSQL Engine & SessionLocal session factory
        │   └── types.py                # Dual-dialect SafeVector SQLAlchemy column type
        │
        ├── ai/                         # AI Model Abstractions & Prompt Templates
        │   ├── __init__.py
        │   ├── exceptions.py           # Typed AI provider, auth, rate-limit, quota & timeout errors
        │   ├── notes.py                # Per-document study notes generation service
        │   ├── summarizer.py           # Per-document executive summary generation service
        │   ├── llm/                    # LLM client abstractions (base, openrouter, local, factory)
        │   ├── embeddings/             # Embedding services (base, cloudflare, factory)
        │   └── prompts/                # Structured XML RAG & summarization prompt builders
        │
        └── modules/                    # Domain Feature Modules (Fully Co-located per ADR-006)
            ├── users/
            │   ├── __init__.py
            │   ├── models.py           # SQLAlchemy User entity model
            │   ├── schemas.py          # Canonical Pydantic schemas (UserCreate, UserResponse)
            │   ├── repository.py       # Data access layer (UserRepository)
            │   ├── service.py          # Canonical user lookup & provisioning service (UserService)
            │   └── router.py           # Canonical Users router (GET /api/v1/users/me)
            │
            ├── projects/
            │   ├── __init__.py
            │   ├── models.py           # SQLAlchemy Project entity model
            │   ├── schemas.py          # Pydantic schemas (ProjectCreate, ProjectUpdate, ProjectResponse)
            │   ├── repository.py       # Data access layer (ProjectRepository with tenant filtering)
            │   ├── service.py          # Canonical project CRUD service (ProjectService)
            │   └── router.py           # Canonical project CRUD router
            │
            ├── documents/              # Fully Co-located Feature Module
            │   ├── __init__.py
            │   ├── models.py           # SQLAlchemy Document entity model
            │   ├── schemas.py          # Pydantic schemas (DocumentResponse, DocumentDetailResponse)
            │   ├── repository.py       # Data access layer (DocumentRepository with tenant filtering)
            │   ├── service.py          # Orchestration service (DocumentService: storage, parsing)
            │   ├── router.py           # Endpoints for upload, list, get, download, delete
            │   └── processors/         # Specialized content extraction subpackage
            │       ├── __init__.py     # Public package interface & re-exports
            │       ├── extraction.py   # Extraction dispatcher (process_document_content & ExtractionResult)
            │       ├── normalizer.py   # Text normalization (NFKC, line endings, paragraphs) & validation
            │       ├── metadata.py     # Word, character, and metadata computation
            │       ├── pdf.py          # PDF text extraction and page counting via pypdf
            │       └── text.py         # Plain text & Markdown decoding (UTF-8 / Latin-1)
            │
            └── chunks/                 # Text Chunking Feature Module (Milestone 4)
                ├── __init__.py         # Package exports: DocumentChunk, ChunkRepository, ChunkService
                ├── models.py           # SQLAlchemy DocumentChunk entity model
                ├── schemas.py          # Pydantic schemas (ChunkResponse, ChunkCreate)
                ├── repository.py       # Data access layer (ChunkRepository)
                ├── service.py          # Chunking orchestration (ChunkService)
                └── chunkers/           # Specialized segmentation subpackage
                    ├── __init__.py     # Public re-exports
                    └── recursive.py    # RecursiveTextSplitter with boundary preservation
            │
            ├── rag/                    # Citation-Grounded RAG Orchestration (Increment 2)
            │   ├── __init__.py
            │   ├── schemas.py          # RagQueryRequest & RagQueryResponse
            │   ├── retriever.py        # Project-scoped semantic chunk retrieval
            │   ├── context_builder.py  # XML source formatting & history helpers
            │   ├── prompt_builder.py   # Prompt assembly helpers
            │   ├── service.py          # Orchestration & atomic turn persistence
            │   └── router.py           # POST /projects/{id}/rag/query
            │
            ├── conversations/          # Persistent Conversation Threads (Increment 2)
            │   ├── __init__.py
            │   ├── models.py           # Conversation & ConversationMessage ORM entities
            │   ├── schemas.py          # Thread/message Pydantic schemas
            │   ├── repository.py       # Tenant-isolated conversation/message persistence
            │   ├── service.py          # Thread listing, lookup, and deletion orchestration
            │   └── router.py           # /projects/{id}/conversations & /conversations/{id}
            │
            └── citations/              # Citation Verification Guardrails (Increment 2)
                ├── __init__.py
                ├── schemas.py          # RagCitation schema
                └── service.py          # Deterministic chunk verification guardrail
```

### Local, Generated, and Sensitive Artifacts
- **`.env`:** Contains local environment secrets (`DATABASE_URL`, `SUPABASE_KEY`). It must **never** be committed to Git. A sanitized `.env.example` template should be maintained in the repository root.
- **`.venv/`:** Python 3.13 virtual environment containing installed packages (`fastapi`, `sqlalchemy`, `pydantic`, `supabase`, etc.). Excluded from version control.
- **`__pycache__/` and `*.pyc`:** Python bytecode cache files generated automatically at runtime. Excluded from version control.
- **`backend/storage/documents/`:** Local filesystem storage for uploaded research papers. Must be excluded from Git tracking to avoid committing user files. Currently contains residual test files that will be isolated via test fixtures in Milestone 0.

---

## 2. Proposed Target Structure (From Project Notes)

The following structure represents the **long-term design vision** outlined in `details/` notes and referenced in comments inside `.gitignore`. 

> [!IMPORTANT]
> **Status Notice:** Every component below is labeled with its verified status. **Files marked as [PLANNED] do not exist in the codebase.** Do not create application files solely because they appear in this target design.

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                         # [IMPLEMENTED]
│   │
│   ├── core/
│   │   ├── __init__.py                 # [IMPLEMENTED]
│   │   ├── config.py                   # [IMPLEMENTED] Central Pydantic BaseSettings (Standardized in Step 6)
│   │   ├── security.py                 # [IMPLEMENTED] Local JWT validation via ES256 JWKS (ADR-007)
│   │   ├── logging.py                  # [PLANNED] Structured JSON logging & tracing
│   │   ├── exceptions.py               # [PLANNED] Domain exception hierarchy & error handlers
│   │   └── constants.py                # [PLANNED] Global system constants & defaults
│   │
│   ├── db/
│   │   ├── __init__.py                 # [IMPLEMENTED]
│   │   ├── session.py                  # [IMPLEMENTED] Engine & SessionLocal
│   │   ├── base.py                     # [IMPLEMENTED] DeclarativeBase
│   │   └── types.py                    # [PLANNED] Custom SQLAlchemy types (pgvector Vector type)
│   │
│   ├── api/
│   │   ├── __init__.py                 # [IMPLEMENTED]
│   │   ├── router.py                   # [IMPLEMENTED] Unified v1 router aggregator (Standardized in Step 5)
│   │   ├── dependencies.py             # [IMPLEMENTED] get_db, get_current_db_user
│   │   └── middleware.py               # [PLANNED] CORS, request ID, timing middleware
│   │
│   ├── modules/                        # Co-located Feature Packages
│   │   │
│   │   ├── auth/                       # [PLANNED as dedicated module] Currently in core/supabase + dependencies
│   │   │   ├── __init__.py
│   │   │   ├── router.py
│   │   │   ├── schemas.py
│   │   │   ├── models.py
│   │   │   ├── service.py
│   │   │   └── repository.py
│   │   │
│   │   ├── users/                      # [IMPLEMENTED] Fully co-located feature module
│   │   │   ├── __init__.py             # [IMPLEMENTED]
│   │   │   ├── router.py               # [IMPLEMENTED]
│   │   │   ├── schemas.py              # [IMPLEMENTED]
│   │   │   ├── models.py               # [IMPLEMENTED] Standardized models.py
│   │   │   ├── service.py              # [IMPLEMENTED]
│   │   │   └── repository.py           # [IMPLEMENTED] UserRepository
│   │   │
│   │   ├── projects/                   # [IMPLEMENTED] Fully co-located feature module
│   │   │   ├── __init__.py             # [IMPLEMENTED]
│   │   │   ├── router.py               # [IMPLEMENTED]
│   │   │   ├── schemas.py              # [IMPLEMENTED]
│   │   │   ├── models.py               # [IMPLEMENTED] Standardized models.py
│   │   │   ├── service.py              # [IMPLEMENTED] ProjectService
│   │   │   └── repository.py           # [IMPLEMENTED] ProjectRepository
│   │   │
│   │   ├── documents/                  # [IMPLEMENTED - Reference Architecture]
│   │   │   ├── __init__.py             # [IMPLEMENTED]
│   │   │   ├── router.py               # [IMPLEMENTED]
│   │   │   ├── schemas.py              # [IMPLEMENTED]
│   │   │   ├── models.py               # [IMPLEMENTED]
│   │   │   ├── service.py              # [IMPLEMENTED]
│   │   │   ├── repository.py           # [IMPLEMENTED]
│   │   │   └── processors/             # [IMPLEMENTED] extraction.py, normalizer.py, pdf.py, text.py, metadata.py
│   │   │
│   │   ├── chunks/                     # [IMPLEMENTED - Milestone 4]
│   │   │   ├── __init__.py             # [IMPLEMENTED]
│   │   │   ├── models.py               # [IMPLEMENTED] DocumentChunk entity
│   │   │   ├── schemas.py              # [IMPLEMENTED] ChunkResponse, ChunkCreate schemas
│   │   │   ├── service.py              # [IMPLEMENTED] Chunking orchestration & boundary preservation
│   │   │   ├── repository.py           # [IMPLEMENTED] Database operations for chunks
│   │   │   └── chunkers/               # [IMPLEMENTED]
│   │   │       ├── __init__.py         # [IMPLEMENTED]
│   │   │       └── recursive.py        # [IMPLEMENTED] RecursiveTextSplitter algorithm
│   │   │
│   │   ├── embeddings/                 # [PLANNED - Milestone 2]
│   │   │   ├── __init__.py
│   │   │   ├── service.py              # Embedding generation client orchestration
│   │   │   └── repository.py           # Vector insertion & pgvector queries
│   │   │
│   │   ├── search/                     # [PLANNED - Milestone 3]
│   │   │   ├── __init__.py
│   │   │   ├── router.py               # POST /projects/{id}/search
│   │   │   ├── schemas.py              # SearchQuery, SearchResult
│   │   │   ├── service.py              # Semantic + keyword hybrid ranking
│   │   │   └── repository.py           # pgvector cosine similarity queries
│   │   │
│   │   ├── rag/                        # [PLANNED - Milestone 4]
│   │   │   ├── __init__.py
│   │   │   ├── router.py               # POST /projects/{id}/rag/query
│   │   │   ├── schemas.py              # RAGRequest, RAGResponse, Citation
│   │   │   ├── service.py              # Retrieval & LLM answer generation
│   │   │   ├── retriever.py            # Multi-chunk context retrieval
│   │   │   ├── context_builder.py      # Token-capped context assembly
│   │   │   └── prompt_builder.py       # Grounded prompt engineering with XML sandboxes
│   │   │
│   │   ├── conversations/              # [PLANNED - Future]
│   │   │   ├── __init__.py
│   │   │   ├── router.py               # Chat session endpoints
│   │   │   ├── schemas.py              # Conversation, Message schemas
│   │   │   ├── models.py               # Conversation, Message tables
│   │   │   ├── service.py              # History management
│   │   │   └── repository.py           # Chat persistence
│   │   │
│   │   ├── citations/                  # [PLANNED - Future]
│   │   │   ├── __init__.py
│   │   │   ├── schemas.py              # Citation models & verification
│   │   │   ├── service.py              # Citation validation against source text
│   │   │   └── models.py               # Stored citation entities
│   │   │
│   │   ├── notes/                      # [PLANNED - Future]
│   │   │   ├── __init__.py
│   │   │   ├── router.py               # Note CRUD endpoints
│   │   │   ├── schemas.py              # NoteCreate, NoteResponse
│   │   │   ├── models.py               # Note entity (linked to projects & docs)
│   │   │   ├── service.py              # Note business logic
│   │   │   └── repository.py           # Note persistence
│   │   │
│   │   ├── paper_analysis/             # [PLANNED - Future]
│   │   │   ├── __init__.py
│   │   │   ├── router.py               # Summary & synthesis endpoints
│   │   │   ├── schemas.py              # Analysis schemas
│   │   │   └── service.py              # Abstract extraction & key findings generator
│   │   │
│   │   ├── paper_comparison/           # [PLANNED - Future]
│   │   │   ├── __init__.py
│   │   │   ├── router.py               # Comparison matrix endpoints
│   │   │   ├── schemas.py              # ComparisonRequest, MatrixResponse
│   │   │   └── service.py              # Multi-paper cross-analysis
│   │   │
│   │   └── knowledge_graph/            # [PLANNED - Exploratory Future]
│   │       ├── __init__.py
│   │       ├── router.py               # Graph visualization endpoints
│   │       ├── schemas.py              # Entity & Relationship schemas
│   │       ├── entity_extractor.py     # Concept & entity extraction from literature
│   │       ├── relationship_extractor.py # Relation mapping
│   │       └── service.py              # Neo4j or relational graph operations
│   │
│   ├── ai/                             # [PLANNED - Milestones 2 & 4]
│   │   ├── __init__.py
│   │   ├── llm/                        # Provider-agnostic LLM client abstraction
│   │   │   ├── __init__.py
│   │   │   ├── base.py                 # Abstract Base Class for LLM providers
│   │   │   ├── openai.py               # OpenAI GPT-4o / GPT-4o-mini implementation
│   │   │   └── factory.py              # Dynamic provider instantiation
│   │   ├── embeddings/                 # Provider-agnostic embedding client abstraction
│   │   │   ├── __init__.py
│   │   │   ├── base.py                 # Abstract Base Class for embedding models
│   │   │   ├── openai.py               # OpenAI text-embedding-3-small implementation
│   │   │   └── factory.py              # Dynamic provider instantiation
│   │   └── prompts/                    # Versioned, template-driven prompt library
│   │       ├── research.py             # Grounded Q&A prompts
│   │       ├── summarization.py        # Single-paper executive summary prompts
│   │       ├── comparison.py           # Comparative analysis prompts
│   │       └── extraction.py           # Metadata and entity extraction prompts
│   │
│   ├── infrastructure/                 # [PLANNED - Milestone 5 & Production]
│   │   ├── __init__.py
│   │   ├── storage/                    # Abstract file storage provider (Local vs S3)
│   │   │   ├── __init__.py
│   │   │   └── file_storage.py
│   │   ├── cache/                      # Redis caching layer for queries & sessions
│   │   │   ├── __init__.py
│   │   │   └── redis.py
│   │   ├── queue/                      # Celery / Redis asynchronous task broker
│   │   │   ├── __init__.py
│   │   │   └── celery.py
│   │   └── vector_store/               # pgvector client & similarity helpers
│   │       ├── __init__.py
│   │       └── pgvector.py
│   │
│   └── workers/                        # [PLANNED - Milestone 5]
│       ├── __init__.py
│       ├── document_tasks.py           # Out-of-process PDF extraction tasks
│       ├── embedding_tasks.py          # Out-of-process vector embedding generation
│       └── analysis_tasks.py           # Long-running paper synthesis background tasks
│
├── migrations/                         # [IMPLEMENTED] Linear Alembic revisions
├── tests/                              # [IMPLEMENTED - Flat] (Proposed: split into unit/ & integration/)
├── requirements.txt                    # [IMPLEMENTED]
├── requirements-dev.txt                # [PLANNED] Development & test tooling
├── pyproject.toml                      # [PLANNED] Modern packaging & linter configuration
├── alembic.ini                         # [IMPLEMENTED]
├── .env                                # [IMPLEMENTED - Untracked]
└── .env.example                        # [PLANNED] Sanitized environment variable template
```

---

## 3. Comparative Analysis: Actual vs. Proposed

### 3.1 Status Classification Table

| Layer / Subsystem | Proposed Component | Actual State | Classification | Rationale |
| :--- | :--- | :--- | :--- | :--- |
| **Core Configuration** | `app/core/config.py` | Unified `Settings(BaseSettings)` class reading `.env` | **Implemented** | Standardized in Step 6: consolidated database and Supabase settings into `app/core/config.py`. |
| **Security Utilities** | `app/core/security.py` | Standalone `verify_access_token` and `get_jwks_client` | **Implemented** | Standardized in `app/core/security.py` verifying Supabase ES256 tokens against JWKS. |
| **Central API Router** | `app/api/router.py` | Central `APIRouter(prefix="/api/v1")` aggregating canonical feature routers | **Implemented** | Standardized in Step 5: `main.py` mounts this central router once. |
| **Users Module** | `app/modules/users/` | Models, schemas, repository, service, and router fully co-located | **Implemented (Co-located)** | Fully standardized: `models.py`, `schemas.py`, `repository.py` (UserRepository), `service.py`, and `router.py`. |
| **Projects Module** | `app/modules/projects/` | Models, schemas, repository, service, and router fully co-located | **Implemented (Co-located)** | Fully standardized: `models.py`, `schemas.py`, `repository.py` (ProjectRepository), `service.py`, and `router.py`. |
| **Documents Module** | `app/modules/documents/` | Fully co-located package with repository, service, router, and processors | **Implemented** | Complete feature module with `models.py`, `repository.py`, `service.py`, `router.py`, and `processors/`. |
| **Chunking Pipeline** | `app/modules/chunks/` | Fully implemented module with models, schemas, repository, service, and recursive chunker | **Implemented** | Implemented in Milestone 4: `RecursiveTextSplitter` with paragraph/sentence preservation and PostgreSQL `document_chunks` persistence. |
| **Vector Embeddings** | `app/modules/embeddings/` | None | **Planned (0%)** | Scheduled for Roadmap Milestone 2. |
| **Semantic Search** | `app/modules/search/` | None | **Planned (0%)** | Scheduled for Roadmap Milestone 3. |
| **Grounded RAG** | `app/modules/rag/` | None | **Planned (0%)** | Scheduled for Roadmap Milestone 4. |
| **AI Provider Abstraction** | `app/ai/` | None | **Planned (0%)** | Scheduled for Milestones 2 & 4. |
| **Async Task Workers** | `app/workers/` | None (file extraction runs in HTTP thread) | **Planned (0%)** | Scheduled for Milestone 5. |
| **Advanced Graph** | `app/modules/knowledge_graph/`| None | **Planned (0%)** | Exploratory future milestone; requires Neo4j evaluation. |

---

### 3.2 Key Differences Explained

1. **Architecture Standardization (Resolved in Steps 1–7):**
   - All modules (`users`, `projects`, `documents`) are now 100% standardized on **ADR-006** (co-located feature modules).
   - Horizontal legacy directories `backend/app/schemas/`, `backend/app/services/`, and `backend/app/api/v1/` were completely eliminated in Step 7.
   - All legacy deprecation bridges (`api/v1/users.py`, `api/v1/projects/routes.py`, `schemas/user.py`, `services/user_service.py`, `services/project_service.py`) were safely removed following active caller migration in `test_users.py` and `env.py`.

2. **Dead Shims and Aliases (Cleaned up in Step 7):**
   - `backend/app/modules/documents/model.py`: Redundant alias removed; code consistently uses `models.py`.
   - `backend/app/schemas/auth.py`: Unused `SignupRequest` model removed (Supabase handles authentication).

3. **Risk of Premature Directory Sprawl:**
   - The proposed target structure in project notes includes 15+ unbuilt directories (`infrastructure/cache/redis.py`, `infrastructure/queue/celery.py`, `workers/`, `ai/llm/`, `modules/paper_comparison/`).
   - *Architectural Directive:* **Do not create empty folders or speculative stubs.** Implement directories only when the corresponding milestone is actively under development to keep the repository clean and maintainable.
