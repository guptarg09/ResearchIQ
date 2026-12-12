# ResearchIQ — API Reference

> **Status:** Active Reference Document  
> **Base URL:** `/api/v1`  
> **Related Documents:** [PRODUCT_SPEC.md](PRODUCT_SPEC.md) | [ARCHITECTURE.md](ARCHITECTURE.md) | [DATA_MODELS.md](DATA_MODELS.md) | [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)

---

## 1. Authentication & Security Conventions

Except for root health check endpoints, all `/api/v1` routes require an HTTP Bearer JWT token in the `Authorization` header:

```http
Authorization: Bearer <supabase_access_token>
```

### Standard Error Responses
- **401 Unauthorized:** Missing, expired, or invalid Bearer token.
  ```json
  { "detail": "Invalid authentication token" }
  ```
- **404 Not Found:** Resource does not exist, or belongs to another user (tenant isolation).
  ```json
  { "detail": "Project not found" }
  ```
- **422 Unprocessable Entity:** Request payload failed Pydantic schema validation.
  ```json
  {
    "detail": [
      {
        "type": "string_too_short",
        "loc": ["body", "name"],
        "msg": "String should have at least 1 character"
      }
    ]
  }
  ```

---

## 2. Public / Utility Endpoints

### `GET /`
- **Summary:** API service status banner.
- **Auth:** None (Public).
- **Response (200 OK):**
  ```json
  { "message": "ResearchIQ API is running" }
  ```

### `GET /health`
- **Summary:** Health check endpoint for uptime probes.
- **Auth:** None (Public).
- **Response (200 OK):**
  ```json
  { "status": "healthy" }
  ```

---

## 3. Users Module

### `GET /api/v1/users/me`
- **Summary:** Retrieves current authenticated user profile.
- **Auth:** Required (Bearer Token).
- **Behavior:** Resolves the Supabase user from the token. If visiting for the first time, automatically provisions a new local database record in PostgreSQL.
- **Response (200 OK):**
  ```json
  {
    "id": 1,
    "supabase_user_id": "a1b2c3d4-0000-4000-8000-000000000001",
    "email": "researcher@example.com",
    "created_at": "2026-10-24T18:00:00.000Z"
  }
  ```
- **Error Codes:** `400 Bad Request` (user has no email), `401 Unauthorized`.

---

## 4. Projects Module

### `POST /api/v1/projects/`
- **Summary:** Creates a new research project workspace.
- **Auth:** Required (Bearer Token).
- **Request Body (`ProjectCreate`):**
  ```json
  {
    "name": "Transformer Architecture Analysis",
    "description": "Comparative study of attention mechanisms"
  }
  ```
  - `name` (string, 1–255 chars, required)
  - `description` (string, optional)
- **Response (201 Created):**
  ```json
  {
    "id": 12,
    "owner_id": 1,
    "name": "Transformer Architecture Analysis",
    "description": "Comparative study of attention mechanisms",
    "created_at": "2026-10-24T18:30:00.000Z",
    "updated_at": "2026-10-24T18:30:00.000Z"
  }
  ```
- **Error Codes:** `401 Unauthorized`, `422 Validation Error`.

### `GET /api/v1/projects/`
- **Summary:** Lists all research projects owned by the authenticated user.
- **Auth:** Required (Bearer Token).
- **Query Parameters:**
  - `skip` (integer, default: `0`, min: `0`): Pagination offset.
  - `limit` (integer, default: `100`, min: `1`, max: `100`): Max records to return.
- **Response (200 OK):** List of project objects ordered by `created_at` descending.
  ```json
  [
    {
      "id": 12,
      "owner_id": 1,
      "name": "Transformer Architecture Analysis",
      "description": "Comparative study of attention mechanisms",
      "created_at": "2026-10-24T18:30:00.000Z",
      "updated_at": "2026-10-24T18:30:00.000Z"
    }
  ]
  ```

### `GET /api/v1/projects/{project_id}`
- **Summary:** Retrieves details of a specific project.
- **Auth:** Required (Bearer Token).
- **Path Parameters:**
  - `project_id` (integer, required)
- **Response (200 OK):** Single project object.
- **Error Codes:** `404 Not Found` (if project does not exist or belongs to another user).

### `PATCH /api/v1/projects/{project_id}`
- **Summary:** Updates name or description of an existing project.
- **Auth:** Required (Bearer Token).
- **Path Parameters:**
  - `project_id` (integer, required)
- **Request Body (`ProjectUpdate`):**
  ```json
  {
    "name": "Updated Workspace Title",
    "description": "Updated project notes"
  }
  ```
- **Response (200 OK):** Updated project object.
- **Error Codes:** `404 Not Found`, `422 Validation Error`.

### `DELETE /api/v1/projects/{project_id}`
- **Summary:** Deletes a project and cascades deletion to all associated documents.
- **Auth:** Required (Bearer Token).
- **Path Parameters:**
  - `project_id` (integer, required)
- **Response:** `204 No Content` (empty body).
- **Error Codes:** `404 Not Found`.

---

## 5. Documents Module

### `POST /api/v1/projects/{project_id}/documents/upload`
- **Summary:** Uploads a research document file (PDF, TXT, MD) to the project.
- **Auth:** Required (Bearer Token).
- **Path Parameters:**
  - `project_id` (integer, required)
- **Request Format:** `multipart/form-data`
  - `file`: Raw binary file payload (required).
- **Allowed Formats:** `.pdf`, `.txt`, `.md`.
- **Upload Limits:** Maximum 25MB (`MAX_UPLOAD_SIZE_BYTES`); streaming chunk validation.
- **Lifecycle:** Validates magic headers, saves original file, creates record with `status: "pending"`, and dispatches background text extraction.
- **Response (201 Created):**
  ```json
  {
    "id": 5,
    "project_id": 12,
    "owner_id": 1,
    "filename": "quantum_entanglement.pdf",
    "file_type": "application/pdf",
    "file_size": 248192,
    "page_count": null,
    "status": "pending",
    "error_message": null,
    "processing_attempts": 0,
    "last_processed_at": null,
    "created_at": "2026-11-02T19:00:00.000Z",
    "updated_at": "2026-11-02T19:00:00.000Z"
  }
  ```
- **Error Codes:** `400 Bad Request` (empty file, unsupported format, corrupted PDF signature), `404 Not Found` (project does not exist or user is not owner), `413 Content Too Large` (exceeds 25MB).

### `POST /api/v1/documents/{document_id}/retry`
- **Summary:** Manually re-triggers background processing for a failed document.
- **Auth:** Required (Bearer Token).
- **Path Parameters:**
  - `document_id` (integer, required)
- **Response (200 OK):** Document response reset to `status: "pending"`.
- **Error Codes:**
  - `400 Bad Request` (maximum processing retry limit of 3 attempts exceeded).
  - `404 Not Found` (document not found or belongs to another user).
  - `409 Conflict` (document is currently being processed).

### `GET /api/v1/projects/{project_id}/documents/`
- **Summary:** Lists all documents uploaded to a specific project.
- **Auth:** Required (Bearer Token).
- **Path Parameters:**
  - `project_id` (integer, required)
- **Query Parameters:** `skip` (default 0), `limit` (default 100).
- **Response (200 OK):** List of document metadata summaries (with `extracted_text` deferred).

### `GET /api/v1/documents/{document_id}`
- **Summary:** Retrieves full document details, including extracted text content, structured executive summary, short study notes, status, and failure diagnostic if failed.
- **Auth:** Required (Bearer Token).
- **Path Parameters:**
  - `document_id` (integer, required)
- **Response (200 OK):**
  ```json
  {
    "id": 5,
    "project_id": 12,
    "owner_id": 1,
    "filename": "quantum_entanglement.pdf",
    "file_type": "application/pdf",
    "file_size": 248192,
    "page_count": 8,
    "status": "completed",
    "error_message": null,
    "processing_attempts": 1,
    "last_processed_at": "2026-11-02T19:00:01.000Z",
    "extracted_text": "Full normalized text content of the research paper...",
    "summary": {
      "title": "Quantum Entanglement and Information Processing",
      "executive_summary": "Synthesizes quantum state teleportation and Bell inequalities...",
      "main_topic": "Quantum Mechanics & Information Theory",
      "key_findings": [
        "Demonstrated 99.4% state fidelity across 100km fiber",
        "Confirmed violation of Bell inequality with p < 0.001"
      ],
      "key_arguments": [
        "Non-locality does not violate special relativity signaling limits"
      ],
      "conclusions": [
        "Enables fault-tolerant distributed quantum key distribution"
      ]
    },
    "structured_notes": {
      "title": "Quantum Entanglement Study Notes",
      "topic_headings": ["Introduction", "Bell Test", "Experimental Results"],
      "key_points": [
        "Entangled pairs preserve instantaneous state correlation"
      ],
      "definitions": [
        {
          "term": "Quantum Entanglement",
          "definition": "A physical phenomenon where quantum states of two particles remain interdependent."
        }
      ],
      "important_concepts": ["Bell Inequality", "QKD", "Decoherence"],
      "takeaways": [
        "Distributed repeater architecture is essential for long-range scaling"
      ]
    },
    "created_at": "2026-11-02T19:00:00.000Z",
    "updated_at": "2026-11-02T19:00:01.000Z"
  }
  ```
- **Error Codes:** `404 Not Found`.

### `GET /api/v1/documents/{document_id}/summary`
- **Summary:** Retrieves only the structured executive summary object for a document.
- **Auth:** Required (Bearer Token).
- **Path Parameters:**
  - `document_id` (integer, required)
- **Response (200 OK):** `DocumentSummarySchema` JSON object.
- **Error Codes:** `404 Not Found`, `409 Conflict` (processing in flight), `422 Unprocessable Entity` (processing failed).

### `GET /api/v1/documents/{document_id}/notes`
- **Summary:** Retrieves only the structured short study notes object (concepts, glossary definitions, takeaways) for a document.
- **Auth:** Required (Bearer Token).
- **Path Parameters:**
  - `document_id` (integer, required)
- **Response (200 OK):** `DocumentNotesSchema` JSON object.
- **Error Codes:** `404 Not Found`, `409 Conflict` (processing in flight), `422 Unprocessable Entity` (processing failed).

### `GET /api/v1/documents/{document_id}/download`
- **Summary:** Downloads the raw uploaded document file from disk storage. Preserves original file even if text extraction failed.
- **Auth:** Required (Bearer Token).
- **Response (200 OK):** Binary file stream with original filename and MIME type headers.
- **Error Codes:** `404 Not Found`.

### `DELETE /api/v1/documents/{document_id}`
- **Summary:** Permanently deletes the document record and removes the physical file from disk storage.
- **Auth:** Required (Bearer Token).
- **Response:** `204 No Content` (empty body).
- **Error Codes:** `404 Not Found`.

---

## 6. Search Module

### `POST /api/v1/projects/{project_id}/search`
- **Summary:** Executes project-scoped semantic literature search across all completed documents in a project workspace.
- **Auth:** Required (Bearer Token).
- **Path Parameters:**
  - `project_id` (integer, required) — ID of the project workspace.
- **Request Body (`SearchRequest`):**
  ```json
  {
    "query": "How do attention mechanisms compare to recurrent layers?",
    "limit": 10
  }
  ```
  - `query` (string, 1–10,000 characters, required): Natural language search query. Whitespace-only or empty strings are rejected with HTTP 422.
  - `limit` (integer, optional, default: `10`, range: `1`–`50`): Maximum number of search results to return.
- **Behavior & Retrieval Pipeline:**
  - Enforces strict tenant ownership isolation: If the project does not exist or belongs to another user, returns `404 Not Found` (preventing existence leakage).
  - Encodes the search query into a 1024-dimensional normalized vector via Cloudflare Workers AI (`@cf/qwen/qwen3-embedding-0.6b`).
  - Queries `document_chunks` joined with `documents`, filtering strictly to `documents.project_id = :project_id`, `documents.status = 'completed'`, `document_chunks.embedding IS NOT NULL`, and `document_chunks.embedding_model = :embedding_model`.
  - Orders results using native PostgreSQL pgvector cosine distance: `ORDER BY (c.embedding <=> :query_vector) ASC, c.id ASC LIMIT :limit`.
  - Calculates citation similarity score: $\max(0.0, \min(1.0, 1.0 - \text{distance}))$.
  - Excludes raw embedding vectors from response payloads.
- **Response (200 OK):**
  ```json
  {
    "query": "How do Transformers enable parallelization?",
    "project_id": 1,
    "total_results": 1,
    "results": [
      {
        "document_id": 5,
        "document_filename": "attention_is_all_you_need.pdf",
        "chunk_id": 142,
        "chunk_index": 3,
        "page_number": 4,
        "content": "The Transformer allows for significantly more parallelization and can reach a new state of the art...",
        "character_count": 982,
        "metadata": {
          "start_char_idx": 3020,
          "end_char_idx": 4002,
          "page_number": 4
        },
        "similarity_score": 0.8421
      }
    ]
  }
  ```
- **Error Codes:**
  - `401 Unauthorized` (missing or invalid Bearer token).
  - `404 Not Found` (project does not exist or belongs to another user).
  - `422 Unprocessable Entity` (empty query, whitespace-only query, limit < 1 or > 50).
  - `429 Too Many Requests` (Cloudflare Workers AI free-tier rate limit or daily neuron quota exhausted).
  - `502 Bad Gateway` / `503 Service Unavailable` / `504 Gateway Timeout` (upstream AI auth failure, missing config, unavailability, or timeout).
  - `500 Internal Server Error` (unhandled exception).

---

## 7. Grounded RAG & Conversations Endpoints (`/api/v1`)

All RAG and conversation endpoints require valid Bearer JWT authentication and enforce `owner_id == current_user.id` (`404 Not Found` for nonexistent or unauthorized resources).

### 7.1 `POST /api/v1/projects/{project_id}/rag/query`
- **Purpose:** Executes project-scoped semantic retrieval, XML-bounded grounded LLM synthesis, deterministic citation verification against retrieved chunks, and atomic persistence of user + assistant messages.
- **Request Body:**
  ```json
  {
    "query": "How does multi-head attention work?",
    "conversation_id": 12,
    "top_k": 6
  }
  ```
- **Response (`200 OK`):** Returns `conversation_id`, `project_id`, `query`, `answer`, `grounded` (`boolean`), `citations` (`[{document_id, document_filename, chunk_id, chunk_index, page_number, similarity_score, excerpt}]`), `retrieved_chunks_count`, `user_message`, and `assistant_message`.
- **Provider Error Codes:** `429` (free-tier rate limit or quota exhaustion), `502` / `503` / `504` (auth/config failure, invalid LLM JSON, upstream unavailability, or timeout — never falls back to paid or local models).

### 7.2 Conversation Management
- `GET /api/v1/projects/{project_id}/conversations` — List conversations ordered by `updated_at DESC` with `message_count`.
- `POST /api/v1/projects/{project_id}/conversations` (`201 Created`) — Explicitly initialize a titled conversation thread.
- `GET /api/v1/conversations/{conversation_id}` — Fetch thread metadata and ordered message history with verified citations.
- `DELETE /api/v1/conversations/{conversation_id}` (`204 No Content`) — Delete a thread and cascade-remove all messages.

---

## 8. Planned Endpoints (Not Yet Implemented)

The following endpoints are specified in [ROADMAP.md](ROADMAP.md) for Increments 3–4:

- `GET /api/v1/documents/{document_id}/chunks` — Retrieve text chunks generated from a document directly.
- `POST /api/v1/projects/{project_id}/compare` — Multi-paper side-by-side comparison matrix *(Increment 4)*.
- `POST /api/v1/projects/{project_id}/notes` — Create personal research synthesis notes *(Increment 3)*.
