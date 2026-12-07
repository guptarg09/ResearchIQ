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

### Step 3: Configure Environment Variables
Create a `.env` file at the root of `D:\ResearchIQ\` with the three required variables:

```ini
DATABASE_URL=postgresql+psycopg://postgres:your_local_password@localhost:5432/researchiq
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_KEY=your_supabase_anon_key
```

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
