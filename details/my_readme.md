***************Why we created base.py? ****************

base.py is created because SQLAlchemy needs a common foundation for all our database models.

Think of it as the parent class / registry for our database models.

Without Base

Suppose we create:

class User:
    ...

Python knows this is a normal Python class, but SQLAlchemy doesn't automatically know:

"This class represents a database table."

With Base

We create:

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass

Now we can write:

class User(Base):
    __tablename__ = "users"

The important part is:

class User(Base):

By inheriting from Base, SQLAlchemy knows that User is a mapped database model.




<!-- ============================================================= -->



Creating model.py does NOT create the PostgreSQL table yet.

Right now we've only told SQLAlchemy:

"This is what a users table should look like."

The actual table creation will happen through Alembic migrations, which we'll learn next.

<!-- ============================================================= -->



************* What is Alembic? ***************

Alembic is a lightweight database migration tool for Python.

Why do we need migrations?

Because we need to evolve our database schema over time as our application grows.

Without migrations, we would have to manually update our database schema, which would be error-prone and time-consuming.

How do migrations work?

Migrations are basically scripts that tell SQLAlchemy how to update our database schema.



<!-- ============================================================= -->


***************Why are we installing Alembic? ***************

Right now:

SQLAlchemy Model
       ↓
      User
       ↓
   SQLAlchemy knows

But PostgreSQL still doesn't have the table.

Alembic will allow us to turn model changes into database migrations:

SQLAlchemy Model
       ↓
     Alembic
       ↓
 Migration File
       ↓
 PostgreSQL


<!-- ============================================================= -->



***************Initialize Alembic***************


We need to initialize Alembic in our project:

backend/
├── migrations/
│   ├── versions/  --> Contains all migration files(this is the Alembic Config object, which provides)
│   ├── env.py       --> Environment configuration
│   ├── README
│   └── script.py.mako
│
├── alembic.ini      --> Main Alembic configuration file(contains path to database)
│



What these files mean

alembic.ini -> Main Alembic configuration file.

migrations/env.py -> The important Python file that connects Alembic to our SQLAlchemy models.

migrations/versions/ -> This is where migration files will be stored. (For example)
versions/
├── 001_create_users.py
├── 002_add_name_to_users.py
└── 003_create_projects.py

script.py.mako -> A template Alembic uses when generating migration files.



What Alembic needs to know

Your current flow is:

User model
    ↓
class User(Base)
    ↓
Base.metadata
    ↓
Alembic
    ↓
Detect database changes
    ↓
Create migration


<!-- ============================================================= -->



Let's create the first Alembic migration.

Step 1: Generate the migration

From:

D:\ResearchIQ\backend

run:

python -m alembic revision --autogenerate -m "create users table"
What this command does

Alembic will compare:

Your SQLAlchemy models
        ↓
    Base.metadata
        ↓
    users table definition

with the current PostgreSQL database:

PostgreSQL
    ↓
researchiq

Since the users table doesn't exist in the database yet, Alembic should detect something like:

Detected added table 'users'

and create a migration file inside:

backend/
└── migrations/
    └── versions/
        └── <revision>_create_users_table.py

Important: This command only creates the migration file. It does not create the users table yet.



Now apply the migration

Run:
python -m alembic upgrade head

Here head means:
Apply all migrations up to the latest migration.



-----Your database flow is now complete-----

SQLAlchemy Model
      │
      ▼
Base.metadata
      │
      ▼
Alembic autogenerate
      │
      ▼
Migration file
      │
      ▼
alembic upgrade head
      │
      ▼
PostgreSQL
      │
      ▼
┌─────────────────┐
│     users       │
├─────────────────┤
│ id              │
│ email           │
└─────────────────┘





<!-- ================================================================== -->



******************Current ResearchIQ backend status ******************


backend/
│
├── alembic.ini                    ✅
│
├── migrations/                    ✅
│   ├── env.py
│   ├── README
│   ├── script.py.mako
│   └── versions/
│       └── 55a74566852c_create_users_table.py
│
└── app/
    ├── __init__.py
    ├── main.py                    ✅
    │
    ├── db/
    │   ├── __init__.py
    │   ├── base.py                ✅
    │   └── session.py             ✅
    │
    └── modules/
        └── users/
            ├── __init__.py
            └── model.py            ✅



<!-- ================================================================== -->



******************Next logical milestone******************

HTTP Request
     ↓
FastAPI Router
     ↓
Pydantic Schema
     ↓
User Service
     ↓
SQLAlchemy
     ↓
PostgreSQL



<!-- The responsibility of each layer is: -->

HTTP Request
     ↓
users.py              ← Router: handles HTTP
     ↓
user_service.py       ← Service: business logic
     ↓
session.py            ← Database session
     ↓
model.py              ← SQLAlchemy User model
     ↓
PostgreSQL

<!-- And the response goes back through: -->

PostgreSQL
     ↓
User model
     ↓
Service
     ↓
Pydantic schema
     ↓
JSON response

<!-- Created these three folders -->

app\api\v1
app\schemas
app\services


app/
├── api/
│   └── v1/                   ->  FastAPI routes (endpoint definitions)
├── schemas/                  -> Pydantic schemas for json request/response validation
├── services/                 -> Application logic, connect routers to models
├── db/                       ->  Database configuration (including session.py)
└── modules/
    └── users/                ->  Database models

<!-- dependencies.py file is also created which will be used to inject database session into the endpoint when user requests-->

FastAPI request
      ↓
   get_db()
      ↓
Open PostgreSQL session
      ↓
Endpoint uses database
      ↓
Request finishes
      ↓
Session closes

<!-- Next step: Create the User Service -->

We don't want our API route to contain database logic directly. Instead:

Router
   ↓
Service
   ↓
Database

The service layer will contain the logic for working with users.

Create this file now
   \app\services\user_service.py

<!-- Now -->

GET /api/v1/users
       ↓
Router
       ↓
get_db()
       ↓
User Service
       ↓
SQLAlchemy
       ↓
PostgreSQL
       ↓
users table

<!-- Overview of files created so far -->

app/
├── api/
│   ├── dependencies.py       ✅ Database session dependency
│   └── v1/                    ✅  FastAPI routes (endpoint definitions)
├── db/
│   ├── base.py               ✅ SQLAlchemy Base
│   └── session.py             ✅ PostgreSQL connection + SessionLocal
├── modules/
│   └── users/
│       └── model.py           ✅ User database model
├── schemas/
│   └── user.py                ✅ Pydantic response schema
└── services/
    └── user_service.py        ✅ User database logic


<!-- Next step: Include the new router in FastAPI main app -->

File created: backend/app/api/v1/users.py

GET /api/v1/users/   
        ↓
    Users Router
        ↓
     get_db()
        ↓
    User Service
        ↓
   SQLAlchemy
        ↓
    PostgreSQL


<!-- Next step: Connect the router to the main application -->

Open:

backend/app/main.py

Add: 

This line imports our router:

from app.api.v1.users import router as users_router

And this connects it to FastAPI:

app.include_router(
    users_router,
    prefix="/api/v1",
)


<!-- Now everything is wired together -->

<!-- then your first database-backed API endpoint is working successfully. 🎉-->

<!-- The complete flow is now: -->

Browser
   ↓
GET /api/v1/users/
   ↓
FastAPI Router -> D:\ResearchIQ\backend\app\api\v1\users.py
   ↓
get_db() -> D:\ResearchIQ\backend\app\api\dependencies.py
   ↓
User Service -> D:\ResearchIQ\backend\app\services\user_service.py
   ↓
SQLAlchemy -> D:\ResearchIQ\backend\app\db\session.py
   ↓
PostgreSQL
   ↓
users table
   ↓
[]



******************Next Milestone: Create a User******************

We'll build this flow:

Client
  │
  │ POST /api/v1/users/
  │ { "email": "abc@test.com" }
  ↓
FastAPI Router
  │
  ↓
Pydantic Request Schema
  │
  ↓
User ServiceAfter that, our API will support:

GET  /api/v1/users/      → Get users
POST /api/v1/users/      → Create user
  │
  ↓
SQLAlchemy User Model
  │
  ↓
db.add()
  │
  ↓
db.commit()
  │
  ↓
PostgreSQL

After that, our API will support:

GET  /api/v1/users/      → Get users
POST /api/v1/users/      → Create user


<!-- Our immediate task -->

We'll create:

app/schemas/user.py
        ↓
UserCreate

app/services/user_service.py
        ↓
create_user()

app/api/v1/users.py
        ↓
POST /api/v1/users/


added this to \backend\app\schemas\user.py

class UserCreate(BaseModel):
    email: EmailStr


<!-- Why are we doing this? -->

We now have two different schemas for two different purposes:

UserCreate
     ↓
Data coming INTO the API

{
    "email": "test@example.com"
}

and:

UserResponse
     ↓
Data going OUT of the API

{
    "id": 1,
    "email": "test@example.com"
}

We now have:

UserCreate schema  -> \backend\app\schemas\user.py
      ↓
create_user() service -> \backend\app\services\user_service.py
      ↓
SQLAlchemy User model -> \backend\app\modules\users\model.py
      ↓
PostgreSQL



******************Next Milestone: Implement Create User API******************

We'll create the POST /api/v1/users/ endpoint:

The responsibility is therefore clear:

Router
create_user_endpoint()
        ↓
Service
create_user()
        ↓
Database

You now have:

GET  /users/   → Get users  -> GET  /api/v1/users/
POST /users/   → Create user -> POST /api/v1/users/

<!-- The complete workflow we've built -->

POST /api/v1/users/    -> D:\ResearchIQ\backend\app\api\v1\users.py
        ↓
FastAPI            -> D:\ResearchIQ\backend\app\api\v1\users.py
        ↓
UserCreate         -> D:\ResearchIQ\backend\app\schemas\user.py
        ↓
Email validation   -> D:\ResearchIQ\backend\app\schemas\user.py
        ↓
create_user()      -> D:\ResearchIQ\backend\app\services\user_service.py
        ↓
SQLAlchemy User    -> D:\ResearchIQ\backend\app\modules\users\model.py
        ↓
db.add()         -> D:\ResearchIQ\backend\app\db\session.py
        ↓
db.commit()      -> D:\ResearchIQ\backend\app\db\session.py
        ↓
PostgreSQL      -> localhost:5432
        ↓
db.refresh()     -> D:\ResearchIQ\backend\app\db\session.py
        ↓
UserResponse     -> D:\ResearchIQ\backend\app\schemas\user.py
        ↓
201 Created      -> D:\ResearchIQ\backend\app\api\v1\users.py



******************ResearchIQ: Current Project File Structure******************

D:\ResearchIQ\
│
├── .venv/                                      # Python 3.13 virtual environment
│
├── .env                                        # Database connection settings
│
├── .gitignore                                  # Files excluded from Git
│
└── backend/
    │
    ├── alembic.ini                             # Alembic configuration
    │
    ├── migrations/                             # Database schema migrations
    │   │
    │   ├── env.py                              # Connects Alembic to SQLAlchemy metadata
    │   ├── README                              # Migration environment notes
    │   ├── script.py.mako                      # Migration file template
    │   │
    │   └── versions/
    │       └── 55a74566852c_create_users_table.py
    │                                              # Creates the users table
    │
    └── app/
        │
        ├── __init__.py                         # Marks app as a Python package
        │
        ├── main.py                             # FastAPI application entry point
        │
        ├── api/                                # HTTP API layer
        │   │
        │   ├── __init__.py
        │   │
        │   ├── dependencies.py                 # Database session dependency
        │   │
        │   └── v1/                             # Version 1 API endpoints
        │       │
        │       ├── __init__.py                 # API v1 router configuration
        │       │
        │       └── users.py                    # GET and POST user endpoints
        │
        ├── db/                                 # Database infrastructure
        │   │
        │   ├── __init__.py
        │   ├── base.py                         # SQLAlchemy DeclarativeBase
        │   └── session.py                      # PostgreSQL engine and SessionLocal
        │
        ├── modules/                            # Domain/database models
        │   │
        │   └── users/
        │       │
        │       ├── __init__.py
        │       └── model.py                    # User SQLAlchemy model
        │
        ├── schemas/                            # API request and response schemas
        │   │
        │   ├── __init__.py
        │   └── user.py                         # UserCreate and UserResponse
        │
        └── services/                           # Application/business logic
            │
            ├── __init__.py
            └── user_service.py                 # get_users() and create_user()


How the files work together -> ![alt text](image-1.png)


******************Our roadmap from here******************

CURRENT
  │
  ├── Users GET                         ✅
  ├── Users POST                        ✅
  ├── Pydantic validation               ✅
  ├── PostgreSQL persistence            ✅
  │
  ↓
USER MODULE
  │
  ├── Verify real insertion             ← NEXT
  ├── Verify PostgreSQL
  ├── Duplicate email handling
  ├── Improve User model
  ├── Password hashing
  ├── Registration
  ├── Login
  ├── JWT
  └── Authentication dependencies
  │
  ↓
PROJECT MODULE
  │
  ├── Project model
  ├── Create project
  ├── List projects
  ├── Update project
  ├── Delete project
  └── User → Projects relationship
  │
  ↓
DOCUMENT MODULE
  │
  ├── Upload PDF
  ├── Store metadata
  ├── Extract text
  └── Document processing
  │
  ↓
AI / RESEARCH
  │
  ├── Chunking
  ├── Embeddings
  ├── pgvector
  ├── Semantic search
  └── RAG


***********Current ResearchIQ checkpoint***********

ResearchIQ
│
├── PostgreSQL 18.6
│   └── researchiq database
│
├── FastAPI
│   └── running on :8000
│
├── SQLAlchemy
│   └── User model
│
├── Alembic
│   └── users migration
│
├── Pydantic
│   ├── UserCreate
│   └── UserResponse
│
├── Database Dependency
│   └── get_db()
│
├── User Service
│   ├── get_users()
│   └── create_user()
│
└── User API
    ├── GET  /api/v1/users/
    └── POST /api/v1/users/



    ***************SupaBase Configration***************

Created:
   backend\app\core
   backend\app\core\supabase.py



Configration done. Everything worked as expected. ✅

Your logs confirm the complete authentication → database user provisioning flow is now working.

The key sequence is:

AUTH SCHEME: Bearer
TOKEN RECEIVED: True
TOKEN LENGTH: 791
SUPABASE USER: id='1732aa10-5e7d-4e89-be77-82c81adc7739'

followed by:

GET /api/v1/users/me HTTP/1.1" 200 OK

So we now have:

Supabase Auth
      ↓
Access Token
      ↓
FastAPI HTTPBearer
      ↓
Supabase Token Validation
      ↓
Supabase User
      ↓
get_or_create_user()
      ↓
ResearchIQ PostgreSQL users
      ↓
200 OK

**********************Milestone 1: Authentication & User Identity**********************

Python                    ✅
FastAPI                   ✅
PostgreSQL                ✅
SQLAlchemy                ✅
Alembic                   ✅
Supabase Auth             ✅
JWT validation            ✅
Protected endpoints       ✅
Supabase → ResearchIQ     ✅
User provisioning         ✅



**********************Next step: Build the Projects module**********************

Now we're ready to move from authentication infrastructure to our first real ResearchIQ feature.

Our next architecture will be:

User
 │
 ├── Project 1
 │    ├── Documents
 │    ├── Notes
 │    └── Conversations
 │
 └── Project 2
      ├── Documents
      ├── Notes
      └── Conversations

The most important thing we're going to learn here is ownership.

A user should only be able to see and modify their own projects.


app/
├── modules/
│   ├── users/
│   │   ├── __init__.py
│   │   └── model.py
│   │
│   └── projects/
│       ├── __init__.py
│       └── model.py



users.id
   │
   └──────────> projects.owner_id


<!-- Model is created! Now we need to create the remaining files -->
projects/
├── __init__.py
├── model.py       # Already created
├── schemas.py     # Request and response validation
└── service.py     # Database operations



*******************Staring with Antigravity Build V1.0*******************

D:\ResearchIQ\
│
├── .env                              --> Local secrets & environment configuration
├── .gitignore                        --> Tells Git which files to ignore (.venv, secrets, cache)
├── .venv\                            --> Python 3.13 virtual environment (all installed libraries)
├── readme.md                         --> Project root readme
├── details\                          --> Learning notes and architectural background
│   ├── my_readme.md                  --> Concepts on SQLAlchemy, Base, and Alembic
│   └── gpt.md                        --> Long-term product roadmap and design thoughts
│
└── backend\                          --> The FastAPI application backend
    ├── alembic.ini                   --> Alembic database migration configuration
    ├── requirements.txt              --> Pinned dependencies for deployment
    ├── test_supabase_auth.py         --> Safe manual check for live Supabase login
    │
    ├── migrations\                   --> Database Schema Version Control (Alembic)
    │   ├── env.py                    --> Connects Alembic to database URL & SQLAlchemy models
    │   ├── script.py.mako            --> Template used to generate new migration files
    │   └── versions\                 --> Chronological history of schema changes
    │       ├── 55a74566852c_...      --> Revision 1: Created `users` table
    │       ├── 064e8f10a9af_...      --> Revision 2: Added `supabase_user_id` to `users`
    │       └── 04ecc919e24c_...      --> Revision 3: Created `projects` table
    │
    ├── tests\                        --> Automated Test Suite (Pytest)
    │   ├── __init__.py               --> Marks tests as a Python package
    │   ├── conftest.py               --> Shared fixtures (in-memory SQLite DB, mock users, TestClient)
    │   └── test_users.py             --> Automated tests for auth guards and user resolution
    │
    └── app\                          --> Application Source Code
        ├── __init__.py               --> Package initializer
        ├── main.py                   --> App entrypoint, FastAPI instance & router registration
        │
        ├── core\                     --> External Services & Core Infrastructure
        │   ├── __init__.py
        │   └── supabase.py           --> Supabase SDK client initialization
        │
        ├── db\                       --> Database Engine & Session Management
        │   ├── __init__.py
        │   ├── base.py               --> SQLAlchemy DeclarativeBase (parent of all models)
        │   └── session.py            --> Database Engine and SessionLocal session factory
        │
        ├── modules\                  --> Database Table Models (Data Layer)
        │   ├── users\
        │   │   ├── __init__.py
        │   │   └── model.py          --> SQLAlchemy `User` model (maps to `users` table)
        │   └── projects\
        │       ├── __init__.py
        │       ├── model.py          --> SQLAlchemy `Project` model (maps to `projects` table)
        │       └── schemas.py        --> Pydantic schemas for projects (`ProjectCreate`, etc.)
        │
        ├── schemas\                  --> Pydantic Data Validation Schemas (Input/Output)
        │   ├── __init__.py
        │   ├── auth.py               --> Authentication schemas (e.g. `SignupRequest`)
        │   └── user.py               --> User schemas (`UserCreate`, `UserResponse`)
        │
        ├── services\                 --> Business Logic & Database Queries
        │   ├── __init__.py
        │   ├── user_service.py       --> Pure functions for querying and inserting users
        │   └── project_service.py    --> Pure functions for projects CRUD with owner isolation
        │
        └── api\                      --> HTTP Presentation Layer (Routes & Guards)
            ├── __init__.py
            ├── dependencies.py       --> FastAPI Dependency Injection (`get_db`, `get_current_db_user`)
            └── v1\                   --> API Version 1
                ├── __init__.py
                ├── users.py          --> Endpoints for `/api/v1/users` (e.g. `GET /me`)
                └── projects\
                    ├── __init__.py
                    └── routes.py     --> Endpoints for `/api/v1/projects` (CRUD with user isolation)



******************The Ordered Flow: Step-by-Step Lifecycle******************


1. Client (Browser / Postman / Mobile)
   Sends: GET /api/v1/users/me
   Header: Authorization: Bearer eyJhbGciOi...
         │
         ▼
2. app/main.py
   FastAPI receives the HTTP request and matches the path:
   Route: /api/v1/users/me
         │
         ▼
3. app/api/dependencies.py -> get_db()
   Opens a PostgreSQL session and holds it open for the request.
         │
         ▼
4. app/api/dependencies.py -> get_current_user()
   Extracts token from header.
   Calls Supabase (app/core/supabase.py) to verify the token signature.
   Supabase confirms the user is valid and returns: {id: "<UUID>", email: "..."}.
         │
         ▼
5. app/api/dependencies.py -> get_current_db_user()
   Takes the Supabase UUID and the DB session.
   Calls app/services/user_service.py: get_or_create_user().
         │
         ▼
6. app/services/user_service.py
   Executes: SELECT * FROM users WHERE supabase_user_id = '<UUID>';
   - Found? Returns the existing User model.
   - Not found? Inserts a new row into PostgreSQL `users` table and commits.
         │
         ▼
7. app/api/v1/users.py -> get_me(current_user: User)
   The endpoint receives the ready-to-use local `User` object.
   No raw queries or auth checking needed inside the route handler!
         │
         ▼
8. app/schemas/user.py -> UserResponse
   FastAPI serializes the User object into JSON:
   {
       "id": 1,
       "supabase_user_id": "...",
       "email": "user@example.com",
       "created_at": "2026-10-17T..."
   }
         │
         ▼
9. app/api/dependencies.py -> get_db() (cleanup)
   The request is finished. `get_db()` runs its `finally` block and closes the DB session.
         │
         ▼
10. Client receives HTTP 200 OK with the JSON payload.


**********************Milestone 2: Projects Module & Ownership Isolation**********************

PostgreSQL Projects Table       ✅ (Alembic migration 04ecc919e24c applied)
Project SQLAlchemy Model        ✅ (app/modules/projects/model.py)
Project Pydantic Schemas        ✅ (ProjectCreate, ProjectUpdate, ProjectResponse)
Project Service Layer           ✅ (app/services/project_service.py)
Protected Endpoints             ✅ (app/api/v1/projects/routes.py)
- POST   /api/v1/projects/      → Create project owned by current user (201 Created)
- GET    /api/v1/projects/      → List all projects owned by current user (200 OK)
- GET    /api/v1/projects/{id}  → Get single project details (200 OK / 404 Not Found)
- PATCH  /api/v1/projects/{id}  → Partial update of project name/description (200 OK)
- DELETE /api/v1/projects/{id}  → Delete project owned by user (204 No Content)
Router Registration             ✅ (app/main.py included under prefix /api/v1)
Tenant Ownership Isolation      ✅ (Users cannot read, update, or delete other users' projects)
Automated Tests (Pytest)        ✅ (16/16 tests passing in tests/test_projects.py & tests/test_users.py)


**********************Milestone 3: Documents Module & File Ingestion Pipeline**********************

Architecture & Components Built:
backend/app/modules/documents/
├── __init__.py                       ✅ (Package initializer)
├── models.py / model.py              ✅ (SQLAlchemy Document model with FK to projects.id & users.id)
├── schemas.py                        ✅ (DocumentResponse, DocumentDetailResponse, DocumentMetadata)
├── repository.py                     ✅ (Data access layer for CRUD operations with owner isolation)
├── service.py                        ✅ (Business logic, disk storage management, text extraction pipeline)
├── router.py                         ✅ (FastAPI routes for document upload, list, download, delete)
└── processors/
    ├── __init__.py                   ✅ (High-level content processor dispatcher)
    ├── pdf.py                        ✅ (PDF parsing and page extraction via pypdf)
    ├── text.py                       ✅ (Plain text & Markdown extraction with utf-8 / latin-1 fallback)
    └── metadata.py                   ✅ (Metadata computation and file validation)

Database Migration:
- Alembic Migration Applied           ✅ (0a164dc7a4cc_create_documents_table.py)

Endpoints Registered under /api/v1:
- POST   /api/v1/projects/{id}/documents/upload  → Upload PDF/text file, extract text, save to disk & DB (201 Created)
- GET    /api/v1/projects/{id}/documents/        → List all documents for a project (200 OK)
- GET    /api/v1/documents/{doc_id}              → Get document metadata and extracted text (200 OK)
- GET    /api/v1/documents/{doc_id}/download     → Download original file from storage (200 OK)
- DELETE /api/v1/documents/{doc_id}              → Delete record and remove physical file from disk (204 No Content)

Tenant Isolation & Security:
- Strict ownership verification prevents cross-user access or upload into other users' projects.

Automated Tests:
- 28/28 tests passing across test_documents.py, test_projects.py, and test_users.py.







