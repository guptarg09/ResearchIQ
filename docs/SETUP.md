# ResearchIQ — Setup & Installation Guide

> **Status:** Active Operational Guide  
> **Target Environment:** Local Development (Windows / Linux / macOS)  
> **Related Documents:** [CURRENT_STATE.md](CURRENT_STATE.md) | [TESTING.md](TESTING.md) | [SECURITY.md](SECURITY.md) | [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)

---

## 1. Prerequisites

Before setting up ResearchIQ, ensure the following software is installed on your workstation:

- **Python:** Version **3.13.x** (verified on Python 3.13.15).
- **PostgreSQL:** Version **15+** (verified on PostgreSQL 18.6 locally).
- **Supabase Account:** A free Supabase project to provide Auth credentials.
- **Git:** Version Control System.

---

## 2. Environment Variables Configuration

ResearchIQ reads configuration from a single `.env` file located at the repository root (`D:\ResearchIQ\.env`).

### Required Variables Checklist

| Variable Name | Description | Example Format (Non-sensitive) |
| :--- | :--- | :--- |
| `DATABASE_URL` | PostgreSQL connection string using the `psycopg` driver | `postgresql+psycopg://user:password@localhost:5432/researchiq` |
| `SUPABASE_URL` | Your Supabase project URL | `https://your-project-id.supabase.co` |
| `SUPABASE_KEY` | Your Supabase public anonymous API key (`anon` key) | `eyJhbGciOi...` |
| `EMBEDDING_PROVIDER` | Embedding backend (`cloudflare`, `local`, or `mock` for tests) | `cloudflare` |
| `EMBEDDING_MODEL` | Approved free-tier embedding model ID | `@cf/qwen/qwen3-embedding-0.6b` |
| `CLOUDFLARE_ACCOUNT_ID` | Cloudflare account identifier (Workers Free plan) | `<cloudflare-account-id>` |
| `CLOUDFLARE_API_TOKEN` | Cloudflare Workers AI bearer API token | `<cloudflare-api-token>` |
| `LLM_PROVIDER` | LLM backend (`openrouter` or `mock` for offline tests) | `openrouter` |
| `LLM_MODEL` | Approved `:free` OpenRouter model identifier | `google/gemma-4-26b-a4b-it:free` |
| `OPENROUTER_API_KEY` | OpenRouter API key | `sk-or-v1-...` |
| `ALLOW_PAID_MODELS` | Safety flag (must remain `false`) | `false` |

> [!CAUTION]
> **Never commit your `.env` file.** It contains live credentials. Ensure `.env` is listed in `.gitignore`. A sanitized template should be maintained at `.env.example`.

---

## 3. Step-by-Step Installation

### Step 1: Clone Repository & Create Virtual Environment
Open PowerShell or your terminal in your workspace directory:

```powershell
# Navigate to project root
cd D:\ResearchIQ

# Create a virtual environment using Python 3.13
py -3.13 -m venv .venv

# Activate the virtual environment (Windows PowerShell)
.\.venv\Scripts\Activate.ps1
```

### Step 2: Install Dependencies
Install all required libraries into your virtual environment:

```powershell
.\.venv\Scripts\pip.exe install --upgrade pip
.\.venv\Scripts\pip.exe install -r backend\requirements.txt
```

> [!NOTE]
> If `backend/requirements.txt` encounters an encoding issue on Linux/macOS, ensure the file is saved as standard `UTF-8`. In addition, ensure all required packages (`supabase`, `pytest`, `httpx`, `PyJWT`, `email-validator`) are installed.

### Step 3: Configure Environment Variables & Free-Tier AI Keys
Copy `.env.example` to `.env` at `D:\ResearchIQ\.env` and populate your PostgreSQL, Supabase, Cloudflare, and OpenRouter credentials:

```ini
DATABASE_URL=postgresql+psycopg://postgres:your_local_password@localhost:5432/researchiq
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_KEY=your_supabase_anon_key

EMBEDDING_PROVIDER=cloudflare
EMBEDDING_MODEL=@cf/qwen/qwen3-embedding-0.6b
EMBEDDING_DIMENSION=1024
CLOUDFLARE_ACCOUNT_ID=your-cloudflare-account-id
CLOUDFLARE_API_TOKEN=your-cloudflare-api-token

LLM_PROVIDER=openrouter
LLM_MODEL=google/gemma-4-26b-a4b-it:free
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_TEMPERATURE=0.2
LLM_MAX_TOKENS=2500
OPENROUTER_API_KEY=your-openrouter-api-key
ALLOW_PAID_MODELS=false
```

> [!WARNING]
> **Free-Tier Quotas & Account Safeguards:**
> - **Cloudflare Workers AI (`@cf/qwen/qwen3-embedding-0.6b`):** Workers Free includes **10,000 Neurons/day** (~1,075 Neurons/1M input tokens) and rejects requests once exhausted. Keep **Workers Paid** disabled in your Cloudflare dashboard because application config cannot prevent overages if a paid plan is enabled.
> - **OpenRouter (`google/gemma-4-26b-a4b-it:free`):** Free models are rate-limited (typically ~20 RPM and 50 RPD without \$10 credit history, or 1,000 RPD with it). Quotas, availability, and limits may change upstream. Configure a \$0 / low key budget in OpenRouter and avoid negative account balances (`402` errors block even `:free` endpoints).
> - **Replacing Models Later:** To swap models or providers, update the allowlists and factory mappings in [config.py](file:///D:/ResearchIQ/backend/app/core/config.py), [embeddings/factory.py](file:///D:/ResearchIQ/backend/app/ai/embeddings/factory.py), and [llm/factory.py](file:///D:/ResearchIQ/backend/app/ai/llm/factory.py). If changing embedding models, run `alembic upgrade head` (when pending) and re-embed existing chunks via `backend/scripts/backfill_embeddings.py --reembed` so incompatible vector spaces are never mixed.

### Step 4: Prepare the PostgreSQL Database
Create the local development database in PostgreSQL:

```powershell
# Using psql command line (replace 'postgres' with your superuser name)
psql -U postgres -c "CREATE DATABASE researchiq;"
```

### Step 5: Run Database Migrations
Apply the Alembic migration history to create all tables (`users`, `projects`, `documents`):

```powershell
cd backend
..\.venv\Scripts\alembic.exe upgrade head
```

Verify in console output that all 4 migrations apply successfully:
```text
INFO  [alembic.runtime.migration] Running upgrade  -> 55a74566852c, create users table
INFO  [alembic.runtime.migration] Running upgrade 55a74566852c -> 064e8f10a9af, add supabase user identity
INFO  [alembic.runtime.migration] Running upgrade 064e8f10a9af -> 04ecc919e24c, create projects table
INFO  [alembic.runtime.migration] Running upgrade 04ecc919e24c -> 0a164dc7a4cc, create documents table
```

---

## 4. Running the Application

Start the local development server with auto-reload:

```powershell
# From the backend directory:
cd backend
..\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

Once running, access the interactive API documentation:
- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Health Check:** [http://localhost:8000/health](http://localhost:8000/health)

---

## 5. Running the Test Suite

Verify that your installation is working properly by running the full automated test suite:

```powershell
# From project root:
.\.venv\Scripts\pytest.exe backend\tests -v
```

All 28 tests should pass in under 2 seconds.

---

## 6. Troubleshooting Common Issues

### Issue 1: `ModuleNotFoundError: No module named 'app'`
- **Cause:** Running `uvicorn` or `alembic` from the root directory without specifying python path.
- **Solution:** Either `cd backend` before running commands, or set `$env:PYTHONPATH="D:\ResearchIQ\backend"` in PowerShell.

### Issue 2: `sqlalchemy.exc.OperationalError: Connection refused`
- **Cause:** PostgreSQL service is stopped or port 5432 is incorrect.
- **Solution:** Verify that your PostgreSQL service is running in Windows Services (`services.msc`) or Docker.

### Issue 3: `pydantic_core._pydantic_core.ValidationError: DATABASE_URL field required`
- **Cause:** `.env` file is missing or not located at the repository root.
- **Solution:** Ensure `.env` is created in `D:\ResearchIQ\` and contains valid keys.

### Issue 4: `psycopg.OperationalError: password authentication failed`
- **Cause:** Username or password in `DATABASE_URL` does not match your PostgreSQL installation.
- **Solution:** Check your credentials in `.env`.
