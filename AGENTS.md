# AGENTS.md — ResearchIQ Engineering Guidelines for AI Coding Agents

> **Scope:** Repository-wide operational rules, architectural principles, mandatory session-start workflows, and safety invariants for all AI coding agents working on the **ResearchIQ** codebase.

---

## 1. Prime Directives for AI Agents

1. **Source Code is Ground Truth:**
   - Treat source code and verified runtime/test results as evidence of implementation.
   - The documentation describes and guides the project; **it does not replace source-code inspection**.
   - Treat plans, progress notes, and scratchpads (including `details/`) as claims to verify, not proof. Documentation, filenames, and prior AI statements are not proof that a feature works.
   - **Never create application files just because they appear in the proposed target tree.** Only implement files that belong to an approved milestone.
   - Do not automatically refactor architecture merely because the proposed structure differs from the current one.

2. **Never Fabricate Information:**
   - Do not claim tests pass unless you have executed them and inspected the output.
   - Do not claim a feature is implemented when it is only planned or partially drafted.
   - If a detail cannot be verified, explicitly label it `Unknown`, `Unverified`, or `Planned`.
   - If a documentation file is missing or inaccessible, report that fact instead of pretending it was read.
   - If the repository differs from the documentation, report the discrepancy and establish the verified state before proceeding.

3. **Protect Secrets and Sensitive Data:**
   - Never output, hardcode, or log credentials, JWT secret keys, API tokens, database connection strings with passwords, or contents of `.env`.
   - Never commit `.env` or sensitive scratch files. Maintain `.env.example` as a sanitized template.
   - The `details/` directory contains background notes and learning context; do not expose or duplicate sensitive information from it into tracked documentation.
   - Treat `.env`, `.venv/`, `__pycache__/`, and `*.pyc` as local/generated artifacts, not tracked source modules.

4. **Strict Approval Gate:**
   - Never commit, push, deploy, delete data, run destructive commands, alter production data, or modify `.gitignore` without the user's explicit approval.

---

## 2. Mandatory Session-Start Workflow

Every new Antigravity coding session or fresh task pickup **must begin with a repository-context review** executing these 12 non-negotiable steps:

1. **Confirm Repository & Git Status:**
   - Confirm the repository root is `D:\ResearchIQ`.
   - Run `git status` to inspect working tree state and uncommitted changes before modifying anything.
2. **Comprehensive Documentation Review:**
   - Read `AGENTS.md` and **all relevant Markdown files in `docs/`**, including:
     - [docs/CURRENT_STATE.md](docs/CURRENT_STATE.md) (Current verified progress, known bugs, and gaps)
     - [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md) (Actual verified structure vs. proposed target tree)
     - [docs/ROADMAP.md](docs/ROADMAP.md) (Next priorities and dependency sequence)
     - [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (Component responsibilities and flows)
     - [docs/DECISIONS.md](docs/DECISIONS.md) (Architecture Decision Records)
     - Relevant domain documentation: [docs/SETUP.md](docs/SETUP.md), [docs/API_REFERENCE.md](docs/API_REFERENCE.md), [docs/DATA_MODELS.md](docs/DATA_MODELS.md), [docs/SECURITY.md](docs/SECURITY.md), [docs/TESTING.md](docs/TESTING.md), [docs/details.md](docs/details.md).
   - At session start, read all project documentation files rather than relying on chat memory. If any documentation file is missing or unreadable, report it immediately.
3. **Inspect Actual Codebase & Manifests:**
   - Inspect the actual repository tree and the source files relevant to the task.
   - Review configuration, dependency manifests (`requirements.txt`), routes, database models, migrations, and tests as appropriate.
4. **Inspect Project Notes (`details/`):**
   - Inspect the existing `details/` folder when available because it contains progress notes and the proposed project structure.
   - Respect its Git-ignore status; do not expose secrets or change ignore rules without approval.
5. **Cross-Check Reality vs. Documentation:**
   - Compare actual code with `CURRENT_STATE.md`, `ROADMAP.md`, `ARCHITECTURE.md`, and `PROJECT_STRUCTURE.md`.
   - Identify stale, contradictory, or unverified documentation.
6. **Construct Verified Session Summary:**
   - Build a concise verified session summary for the user covering:
     - Current implementation state.
     - Last known progress.
     - Uncommitted changes.
     - Failing or unverified tests.
     - Blockers and architectural risks.
     - The next recommended task.
7. **Separate Implementation from Plans:**
   - Strictly classify features as implemented, partially implemented, planned, or missing.
   - Do not accept claims in notes or prior assistant responses without verifying active code.
8. **Pre-Implementation Alignment & Approval:**
   - Before implementing any change, explain:
     - Objective.
     - Affected files.
     - Dependencies.
     - Risks.
     - Expected behavior.
     - Proposed test plan.
   - Wait for explicit user approval before making significant changes.
9. **Discrete, Reviewable Increments:**
   - Work in small, reviewable increments.
   - Do not rewrite working modules or perform broad refactors without evidence and explicit approval.
10. **Empirical Verification & Diff Inspection:**
    - After approved work, execute relevant automated tests (`pytest`).
    - Report the exact commands run and the full observed output.
    - Inspect the diff for unintended edits, leaked secrets, or dead code.
    - Update all affected documentation in `docs/` and add a changelog entry in `docs/CHANGELOG.md`.
11. **Truthfulness Invariant:**
    - Never fabricate progress, test results, API endpoints, architecture decisions, or release history.
    - Never expose secrets or sensitive environment variables.
12. **Safety & Destructive Command Gate:**
    - Never commit, push, deploy, delete data, run destructive commands, or alter `.gitignore` without explicit approval.

---

## 3. Technology Stack & Coding Conventions

### Backend (Python / FastAPI)
- **Runtime:** Python 3.13+ (using virtual environment at `.venv/`).
- **Framework:** FastAPI with standard dependency injection (`Depends`).
- **ORM:** SQLAlchemy 2.0 style using `Mapped[...]` and `mapped_column(...)`. Do not use legacy 1.x query patterns (`session.query()`); use `select(...)`.
- **Validation:** Pydantic v2 schemas (`model_config = ConfigDict(from_attributes=True)`).
- **Date Handling:** Always use timezone-aware UTC: `datetime.now(timezone.utc)`. Avoid deprecated `datetime.utcnow()`.
- **Database Migrations:** All schema changes must be accompanied by an Alembic migration in `backend/migrations/versions/`. Test migrations with `alembic upgrade head`.

### Module Structure & Architecture
- Standardize on **co-located feature modules** under `backend/app/modules/<feature_name>/` (per ADR-006):
  - `models.py` (SQLAlchemy entities)
  - `schemas.py` (Pydantic request/response schemas)
  - `repository.py` (SQLAlchemy data access logic)
  - `service.py` (Domain business logic)
  - `router.py` (FastAPI endpoints)
- Enforce **strict tenant ownership isolation**: Every database query touching user-owned entities (`projects`, `documents`, `chunks`, `notes`) must include `owner_id == current_user.id` or verify parent ownership. If an entity is not found or belongs to another user, return `404 Not Found` (never leak existence via 403).

### File Storage & Ingestion
- Uploaded physical files reside under `backend/storage/documents/<project_id>/`.
- Do not let file operations block the async event loop; use threadpools or background processing where appropriate.
- When writing tests for file uploads, **never** write directly to the local development `storage/` directory. Use pytest's `tmp_path` fixture or mock storage paths.

---

## 4. Verified Runnable Commands

All commands assume execution from the project root `D:\ResearchIQ` or `backend/` using the project virtual environment.

```powershell
# Run the automated test suite (28 passing tests)
.\.venv\Scripts\pytest.exe backend\tests -v

# Run tests for a specific file
.\.venv\Scripts\pytest.exe backend\tests\test_documents.py -v

# Run the local development API server (port 8000)
cd backend
..\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000

# Apply pending database migrations
cd backend
..\.venv\Scripts\alembic.exe upgrade head

# Generate a new migration revision
cd backend
..\.venv\Scripts\alembic.exe revision --autogenerate -m "describe_change"
```

---

## 5. Definition of Done for Any Code Change

A task is complete only when:
1. The pre-implementation plan was stated and aligned with the user.
2. The code adheres to project conventions (clean imports, typing, no bare `except:`).
3. The changes are explained conceptually so the user understands the rationale and mechanics.
4. Existing tests pass, and new tests are added to cover new functionality or edge cases.
5. Tests run in complete isolation (no side-effects left on disk or in the live database).
6. Pre-completion diff inspection confirms no unintended changes, exposed secrets, or dead code.
7. Documentation in `docs/` is updated to reflect the new state, and `docs/CHANGELOG.md` is updated.
8. No credentials, tokens, or personal identifiers are committed or logged.
9. A handoff report provides: what changed, why, how to test it, limitations, and the next recommended task.
