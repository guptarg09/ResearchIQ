# ResearchIQ — Data Models & Database Schema

> **Status:** Active Reference Document  
> **ORM Version:** SQLAlchemy 2.0 (Declarative Mapping)  
> **Database:** PostgreSQL 18.6  
> **Related Documents:** [ARCHITECTURE.md](ARCHITECTURE.md) | [API_REFERENCE.md](API_REFERENCE.md) | [CURRENT_STATE.md](CURRENT_STATE.md) | [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)

---

## 1. Entity Relationship Overview

The verified relational model consists of three core tables (`users`, `projects`, `documents`) connected by strict foreign key relationships with cascading deletes.

```text
┌─────────────────────────┐
│          users          │
├─────────────────────────┤
│ id (PK)                 │
│ supabase_user_id (UUID) │◄──┐
│ email                   │   │
│ created_at              │   │
└────────────┬────────────┘   │
             │ 1              │
             │                │
             │ N              │
┌────────────▼────────────┐   │
│        projects         │   │
├─────────────────────────┤   │
│ id (PK)                 │   │
│ owner_id (FK -> users)  │   │
│ name                    │   │
│ description             │   │
│ created_at              │   │
│ updated_at              │   │
└────────────┬────────────┘   │
             │ 1              │
             │                │
             │ N              │
┌────────────▼────────────┐   │
│        documents        │   │
├─────────────────────────┤   │
│ id (PK)                 │   │
│ project_id (FK->project)│   │
│ owner_id (FK -> users)──┼───┘
│ filename                │
│ file_type               │
│ file_size               │
│ file_path               │
│ extracted_text          │
│ page_count              │
│ status                  │
│ created_at              │
│ updated_at              │
└────────────┬────────────┘
             │ 1
             │
             │ N
┌────────────▼────────────┐
│     document_chunks     │
├─────────────────────────┤
│ id (PK)                 │
│ document_id (FK->doc)   │
│ chunk_index             │
│ content                 │
│ character_count         │
│ metadata (JSON)         │
│ embedding (Vector 1024) │
│ created_at              │
└─────────────────────────┘
```

---

## 2. Verified Data Models

### 2.1 `User` Model
- **SQLAlchemy Class:** `User` in [backend/app/modules/users/models.py](file:///d:/ResearchIQ/backend/app/modules/users/models.py)
- **Table Name:** `users`

| Column | Type | Constraints / Modifiers | Description |
| :--- | :--- | :--- | :--- |
| `id` | `Integer` | Primary Key, Autoincrement | Internal integer identity. |
| `supabase_user_id` | `UUID(as_uuid=True)` | Unique, Not Null, Index | External identity UUID issued by Supabase Auth. |
| `email` | `String(255)` | Unique, Not Null | User email address. |
| `created_at` | `DateTime` | Not Null, Default: UTC | Timestamp of local user creation. |

---

### 2.2 `Project` Model
- **SQLAlchemy Class:** `Project` in [backend/app/modules/projects/models.py](file:///d:/ResearchIQ/backend/app/modules/projects/models.py)
- **Table Name:** `projects`

| Column | Type | Constraints / Modifiers | Description |
| :--- | :--- | :--- | :--- |
| `id` | `Integer` | Primary Key, Autoincrement | Internal project identity. |
| `owner_id` | `Integer` | Foreign Key (`users.id` ON DELETE CASCADE), Index, Not Null | ID of the user owning this project workspace. |
| `name` | `String(255)` | Not Null | Name/title of the research project. |
| `description` | `Text` | Nullable | Optional detailed notes or description. |
| `created_at` | `DateTime` | Not Null, Default: UTC | Record creation timestamp. |
| `updated_at` | `DateTime` | Not Null, Default: UTC, OnUpdate: UTC | Record last update timestamp. |

---

### 2.3 `Document` Model
- **SQLAlchemy Class:** `Document` in [backend/app/modules/documents/models.py](file:///d:/ResearchIQ/backend/app/modules/documents/models.py)
- **Table Name:** `documents`

| Column | Type | Constraints / Modifiers | Description |
| :--- | :--- | :--- | :--- |
| `id` | `Integer` | Primary Key, Autoincrement | Internal document record ID. |
| `project_id` | `Integer` | Foreign Key (`projects.id` ON DELETE CASCADE), Index, Not Null | Associated project workspace ID. |
| `owner_id` | `Integer` | Foreign Key (`users.id` ON DELETE CASCADE), Index, Not Null | Redundant owner FK for fast tenant filtering. |
| `filename` | `String(255)` | Not Null | Original filename of uploaded document. |
| `file_type` | `String(50)` | Not Null | MIME type (e.g. `application/pdf`, `text/plain`). |
| `file_size` | `Integer` | Not Null | File size in bytes. |
| `file_path` | `String(500)` | Not Null | Absolute or relative path to physical file on disk. |
| `extracted_text` | `Text` | Nullable | Complete plain text extracted and normalized from the document. |
| `page_count` | `Integer` | Nullable | Total pages (computed for PDFs, default 1 for TXT/MD). |
| `summary` | `JSON` | Nullable | Structured executive synthesis (`title`, `executive_summary`, `main_topic`, `key_findings`, `key_arguments`, `conclusions`). |
| `structured_notes` | `JSON` | Nullable | Structured short study notes (`title`, `topic_headings`, `key_points`, `definitions`, `important_concepts`, `takeaways`). |
| `status` | `String(50)` | Not Null, Default: `'pending'` | Ingestion lifecycle status (`pending`, `processing`, `completed`, `failed`). |
| `error_message` | `Text` | Nullable | Sanitized error reason if text extraction/normalization failed. |
| `processing_attempts` | `Integer` | Not Null, Default: `0` | Number of background processing attempts (max 3). |
| `last_processed_at` | `DateTime` | Nullable | Timestamp of last processing attempt. |
| `created_at` | `DateTime` | Not Null, Default: UTC | Ingestion timestamp. |
| `updated_at` | `DateTime` | Not Null, Default: UTC, OnUpdate: UTC | Last modification timestamp. |

---

### 2.4 `DocumentChunk` Model
- **SQLAlchemy Class:** `DocumentChunk` in [backend/app/modules/chunks/models.py](file:///d:/ResearchIQ/backend/app/modules/chunks/models.py)
- **Table Name:** `document_chunks`

| Column | Type | Constraints / Modifiers | Description |
| :--- | :--- | :--- | :--- |
| `id` | `Integer` | Primary Key, Autoincrement | Internal chunk ID. |
| `document_id` | `Integer` | Foreign Key (`documents.id` ON DELETE CASCADE), Index, Not Null | Associated document ID. |
| `chunk_index` | `Integer` | Not Null | Zero-based sequential order index within document. |
| `content` | `Text` | Not Null | Normalized text content of the chunk. |
| `character_count` | `Integer` | Not Null | Character count of chunk text. |
| `metadata` | `JSON` | Nullable | Positional offsets (`start_char_idx`, `end_char_idx`, `page_number`). |
| `page_number` | `Integer` | Nullable | 1-based page number resolved from PDF/text extraction spans. |
| `embedding` | `SafeVector(1024)` | Nullable, HNSW Indexed (`ix_document_chunks_embedding_hnsw`) | 1024-dimensional normalized dense vector (`@cf/qwen/qwen3-embedding-0.6b` or legacy `BAAI/bge-m3`). Native `vector(1024)` on PostgreSQL; JSON list on SQLite. |
| `embedding_model` | `String(255)` | Nullable, Indexed (`ix_document_chunks_embedding_model`) | Identifier of the model that generated `embedding` (`@cf/qwen/qwen3-embedding-0.6b` or legacy `BAAI/bge-m3`), isolating vector spaces during search. |
| `created_at` | `DateTime` | Not Null, Default: UTC | Timestamp of chunk generation. |

- **Table Constraints:**
  - `UniqueConstraint("document_id", "chunk_index", name="uq_document_chunks_document_chunk_index")`
  - `Index("ix_document_chunks_document_id_chunk_index", "document_id", "chunk_index")`
  - `Index("ix_document_chunks_document_id", "document_id")`

---

## 3. ORM Mapping Gap Note

> [!IMPORTANT]
> **Missing SQLAlchemy Relationship Declarations:**
> While foreign keys are defined in the database schema (`ForeignKey("users.id")` and `ForeignKey("projects.id")`), the Python models currently **do not** define explicit SQLAlchemy `relationship()` attributes.
> 
> Navigation like `user.projects` or `project.documents` cannot currently be executed via the ORM. Queries currently rely on explicit joins (`select(Document).where(Document.project_id == project_id)`). Adding `relationship()` declarations with cascade rules is planned for the codebase cleanup milestone.

---

## 4. Alembic Migration History

All migrations are tracked in [backend/migrations/versions/](file:///d:/ResearchIQ/backend/migrations/versions/) in a linear chain:

```text
55a74566852c (create users table)
     ↓
064e8f10a9af (add supabase user identity: supabase_user_id & created_at)
     ↓
04ecc919e24c (create projects table with owner_id FK)
     ↓
0a164dc7a4cc (create documents table with project_id & owner_id FKs)
     ↓
809719f789d0 (add document processing lifecycle, error_message, attempts & retry fields)
     ↓
13b084f768d2 (create document_chunks table)
     ↓
9b11144099ae (add embedding vector(1024) to document_chunks)
     ↓
c2d7816d2353 (add page_number to document_chunks and HNSW index ix_document_chunks_embedding_hnsw)
     ↓
7fa8e486a10e (add conversations and conversation_messages tables)
     ↓
36792ab30053 (add embedding_model to document_chunks; backfill legacy rows as 'BAAI/bge-m3')
```

### 2.5 `Conversation` & `ConversationMessage` Models
- **SQLAlchemy Classes:** `Conversation`, `ConversationMessage` in [backend/app/modules/conversations/models.py](file:///d:/ResearchIQ/backend/app/modules/conversations/models.py)
- **`conversations` Columns:** `id` (PK), `project_id` (`projects.id` ON DELETE CASCADE, Index), `owner_id` (`users.id` ON DELETE CASCADE, Index), `title` (`String(255)`), `created_at`, `updated_at`, composite index `ix_conversations_project_owner_updated`.
- **`conversation_messages` Columns:** `id` (PK), `conversation_id` (`conversations.id` ON DELETE CASCADE, Index), `role` (`user` | `assistant`), `content` (`Text`), `citations` (`JSON` list of verified `{document_id, document_filename, chunk_id, chunk_index, page_number, similarity_score, excerpt}`), `created_at`, composite index `ix_conversation_messages_conversation_created`.

---

## 5. Planned Data Models (Milestones 2–7)

### 5.1 Planned Indices & Chunk Enhancements
- ~~`embedding`: HNSW index on `document_chunks.embedding` using `vector_cosine_ops`~~ — **Implemented in revision `c2d7816d2353`.**
- ~~`page_number`: Integer (Nullable) for PDF page-accurate citations~~ — **Implemented in revision `c2d7816d2353`.**
- Full-text search `tsvector` column on `document_chunks` for hybrid lexical-semantic retrieval.

### 5.2 ~~`Conversation` & `Message` (`conversations`, `messages` tables)~~
- **Implemented as `conversations` and `conversation_messages` in revision `7fa8e486a10e` (Increment 2).**

### 5.3 `Note` (`notes` table) — Milestone 7
- Storing user synthesis notes linked to project literature and citations.

### 5.4 `ConceptNode` & `RelationEdge` (`graph_nodes`, `graph_edges` tables) — Milestone 7 (Exploratory)
- Storing extracted concept entities and relations for knowledge graph visualization.
