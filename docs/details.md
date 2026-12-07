# ResearchIQ — Documentation Files and Their Objectives

ResearchIQ is an AI-powered Research and Knowledge Management System. This document defines the core documentation files used to maintain project context, track development progress, document technical decisions, and support long-term, production-quality development with Antigravity.

## 1. Documentation File Structure

```text
ResearchIQ/
├── AGENTS.md
├── docs/
│   ├── PRODUCT_SPEC.md
│   ├── ARCHITECTURE.md
│   ├── CURRENT_STATE.md
│   ├── ROADMAP.md
│   ├── DECISIONS.md
│   ├── TESTING.md
│   ├── SECURITY.md
│   ├── SETUP.md
│   ├── API_REFERENCE.md
│   ├── DATA_MODELS.md
│   ├── CHANGELOG.md
│   ├── details.md
│   └── PROJECT_STRUCTURE.md      # Additional supporting reference: real vs. proposed trees
│
├── details/                      # Historical project notes; Git-ignored
├── backend/                      # FastAPI application backend
└── ...
```

**Note:** The original 12 core documentation files form the foundation of persistent memory. `docs/PROJECT_STRUCTURE.md` is an additional supporting document detailing the actual repository structure versus the proposed target structure.

## 2. Documentation Files and Their Objectives

### 1. `AGENTS.md`

**Location:** Project root

**Objective:** Define the rules and instructions that Antigravity and other AI coding agents must follow when working on ResearchIQ.

**Responsibilities:**
- Establish coding standards and project conventions.
- Require inspection of existing code before making changes.
- Prevent unnecessary refactoring, rewrites, and destructive operations.
- Define testing and code-review expectations.
- Require documentation updates after meaningful changes.
- Protect secrets, credentials, and sensitive information.
- Ensure the developer understands the implementation and technical decisions.

### 2. `docs/PRODUCT_SPEC.md`

**Objective:** Document what ResearchIQ is intended to accomplish and why it is being built.

**Responsibilities:**
- Define the product vision and problem statement.
- Identify target users and their needs.
- Document functional and non-functional requirements.
- Describe confirmed features, proposed features, and non-goals.
- Define feature acceptance criteria.
- Establish the product scope and expected behavior.

### 3. `docs/ARCHITECTURE.md`

**Objective:** Explain how ResearchIQ is structured and how its components interact.

**Responsibilities:**
- Document the actual technology stack.
- Describe frontend, backend, database, and service responsibilities where applicable.
- Explain request flows and data flows.
- Document integrations with external services and AI/LLM providers.
- Include architecture diagrams where useful.
- Separate the implemented architecture from the planned architecture.

### 4. `docs/CURRENT_STATE.md`

**Objective:** Maintain an accurate snapshot of the project's current implementation and development progress.

**Responsibilities:**
- Track completed and partially completed features.
- Identify pending and unimplemented features.
- Record known bugs, blockers, and technical limitations.
- Track verified testing status.
- Identify the current development milestone.
- Record the last completed task and the next recommended task.

**Important:** Never mark a feature as implemented or tested without evidence from the code or actual test results.

### 5. `docs/ROADMAP.md`

**Objective:** Provide a structured, prioritized development plan for ResearchIQ.

**Responsibilities:**
- Define development milestones.
- Break large features into small, manageable tasks.
- Establish task priorities and dependencies.
- Define completion criteria for each milestone.
- Track planned, in-progress, blocked, and completed tasks.
- Identify the next actionable development task.

### 6. `docs/DECISIONS.md`

**Objective:** Preserve the reasoning behind important technical and architectural decisions.

**Responsibilities:**
- Record significant technical decisions.
- Explain the problem or context behind each decision.
- Document alternatives considered.
- Explain why a particular approach was selected.
- Record benefits, drawbacks, and trade-offs.
- Maintain an Architecture Decision Record (ADR) index where appropriate.

**Important:** Do not invent historical decisions. Mark unknown decisions as unverified until confirmed.

### 7. `docs/TESTING.md`

**Objective:** Define how ResearchIQ is tested and how developers can verify that changes work correctly.

**Responsibilities:**
- Document the testing framework and tools.
- Explain the existing test directory structure.
- Record verified commands for running tests.
- Describe unit, integration, API, and end-to-end testing as applicable.
- Document test data and environment requirements.
- Identify missing tests and coverage gaps.
- Establish testing expectations for new features and bug fixes.

### 8. `docs/SECURITY.md`

**Objective:** Document security requirements, existing security controls, and outstanding security risks.

**Responsibilities:**
- Document authentication and authorization requirements.
- Define input validation and output handling expectations.
- Explain secure handling of environment variables and secrets.
- Address data privacy and sensitive information.
- Identify relevant API, database, and dependency security risks.
- Address AI/LLM-specific risks where applicable.
- Document security logging and error-handling practices.
- Track security improvements and unresolved findings.

**Important:** Clearly distinguish verified security controls from recommended improvements.

### 9. `docs/SETUP.md`

**Objective:** Enable a developer to configure and run ResearchIQ in a local development environment.

**Responsibilities:**
- List verified software and environment prerequisites.
- Explain dependency installation.
- Document environment-variable names without exposing secret values.
- Explain database configuration and migrations.
- Provide verified commands for starting the application.
- Document development scripts and useful commands.
- Include common setup problems and troubleshooting steps.

### 10. `docs/API_REFERENCE.md`

**Objective:** Provide a reliable reference for ResearchIQ's API.

**Responsibilities:**
- Document implemented API endpoints.
- Specify HTTP methods and paths.
- Describe request parameters and payloads.
- Document response schemas and examples.
- Explain authentication and authorization requirements.
- Record relevant HTTP status codes and error responses.
- Identify validation rules and pagination behavior where applicable.

**Important:** Document actual endpoints from the code. Keep planned endpoints clearly separated from implemented endpoints.

### 11. `docs/DATA_MODELS.md`

**Objective:** Explain the application's database structure and data relationships.

**Responsibilities:**
- Document existing database entities and models.
- Describe fields, data types, and constraints.
- Explain relationships between entities.
- Record indexes and uniqueness requirements.
- Document database migrations and schema changes.
- Include an entity-relationship diagram where useful.
- Identify proposed models separately from existing models.

### 12. `docs/CHANGELOG.md`

**Objective:** Maintain a chronological record of meaningful changes to ResearchIQ.

**Responsibilities:**
- Record new features.
- Document bug fixes and improvements.
- Track significant architectural changes.
- Record relevant dependency or configuration changes.
- Organize entries by date or release version.
- Provide a concise history of the project's evolution.

**Important:** Do not fabricate past changes or release history. Begin with a verified baseline entry.

### Supporting Document: `docs/PROJECT_STRUCTURE.md`

**Objective:** Provide an exact reference for the actual directory tree of the repository compared against the proposed target architecture from project notes, classifying each component's implementation status and highlighting architectural differences.

---

## 3. Priority Order for Maintaining Project Context

The following files are particularly important when starting a new Antigravity session:

1. `AGENTS.md` — Defines how the AI should work.
2. `docs/CURRENT_STATE.md` — Explains what is currently implemented.
3. `docs/PROJECT_STRUCTURE.md` — Clarifies actual vs. proposed files.
4. `docs/ROADMAP.md` — Identifies what should happen next.
5. `docs/ARCHITECTURE.md` — Explains how the system works.
6. `docs/DECISIONS.md` — Preserves important technical reasoning.

Antigravity should also consult the other documentation files relevant to the task before making changes.

## 4. Documentation Maintenance Rules

1. Inspect the actual code before updating documentation.
2. Treat the existing `details/` folder as a source of project context, not proof that planned features have been implemented.
3. Do not modify or delete existing application code merely to create documentation.
4. Never expose API keys, passwords, access tokens, or other secrets in documentation.
5. Update `CURRENT_STATE.md`, `PROJECT_STRUCTURE.md`, and `ROADMAP.md` as verified progress changes.
6. Update `ARCHITECTURE.md`, `API_REFERENCE.md`, and `DATA_MODELS.md` when relevant implementation details change.
7. Update `TESTING.md` when test procedures or tools change.
8. Record significant technical decisions in `DECISIONS.md`.
9. Record meaningful changes in `CHANGELOG.md`.
10. Review documentation changes and the Git diff before committing them.
11. Keep documentation consistent with the actual codebase.
12. Do not claim that ResearchIQ is production-ready without appropriate evidence of testing, security, deployment readiness, monitoring, and operational reliability.

## 5. Final Goal

These documentation files will serve as ResearchIQ's persistent project memory. They will help preserve development context across Antigravity sessions, prevent repeated analysis, maintain a clear roadmap, improve engineering discipline, and help the developer understand the codebase.

**Core principle:** The source code, verified test results, and version history establish what actually exists. The documentation explains that reality and guides what should happen next.