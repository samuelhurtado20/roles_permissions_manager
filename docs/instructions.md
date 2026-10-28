# Project Instructions

## Table of Contents

- [Prerequisites](#prerequisites)
- [Setup](#setup)
- [Environment Configuration](#environment-configuration)
- [Database Migrations](#database-migrations)
- [Running the Application](#running-the-application)
- [Development Workflow](#development-workflow)
- [Running Tests](#running-tests)
- [Docker Development](#docker-development)
- [Semantic Cache Feature](#semantic-cache-feature)
- [Project Structure Overview](#project-structure-overview)

## Prerequisites

### System Requirements

- **Python**: 3.11+ (tested with 3.14.7)
- **Git**: For version control and code management
- **PostgreSQL**: 15+ (required for production; SQLite used for testing)
- **Docker** & **Docker Compose**: Optional, for containerized setup
- **OpenAI API Key**: Required for embedding and chat generation features

### Python Dependencies

The project uses `requirements.txt` with the following key packages:

| Package | Purpose |
|---------|---------|
| `fastapi==0.111.0` | Web framework |
| `uvicorn==0.30.6` | ASGI server |
| `sqlalchemy>=2.0.40` | ORM |
| `pgvector>=0.3.0` | PostgreSQL vector extension |
| `openai==1.38.0` | OpenAI SDK |
| `python-jose[cryptography]==3.3.0` | JWT authentication |
| `pydantic-settings==2.2.1` | Environment configuration |
| `alembic==1.13.1` | Database migrations |
| `psycopg2-binary==2.9.11` | PostgreSQL adapter |
| `pytest>=8.0.0` | Testing framework |
| `pytest-asyncio>=0.23.0` | Async test support |
| `httpx>=0.27.0` | HTTP client for tests |

## Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd openrouter
```

### 2. Create and Activate Virtual Environment

**On Windows (PowerShell):**

```powershell
python -m venv .venv
. .venv\Scripts\Activate.ps1
```

**On Windows (Command Prompt):**

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

**On macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install PostgreSQL

If not using Docker:

**On Windows:**

```powershell
# Using Chocolatey
choco install postgresql

# Or download installer from https://www.postgresql.org/download/windows/
```

**On macOS:**

```bash
brew install postgresql
brew services start postgresql
```

**On Linux (Ubuntu):**

```bash
sudo apt-get update
sudo apt-get install postgresql postgresql-contrib
sudo service postgresql start
```

### 5. Initialize the Database

```sql
CREATE DATABASE fastapi_db;
CREATE USER postgres WITH PASSWORD 'postgres';
GRANT ALL PRIVILEGES ON DATABASE fastapi_db TO postgres;
```

## Environment Configuration

### 1. Copy Environment Example

```bash
cp .env.example .env
```

### 2. Edit `.env` File

Required environment variables:

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `APP_NAME` | Application name | "FastAPI Backend" | No |
| `APP_ENV` | Environment | "development" | No |
| `APP_DEBUG` | Debug mode | `true` | No |
| `HOST` | Server host | "0.0.0.0" | No |
| `PORT` | Server port | 8000 | No |
| `DATABASE_URL` | PostgreSQL connection | `postgresql+psycopg2://postgres:postgres@localhost:5432/fastapi_db` | **Yes** |
| `OPENAI_API_KEY` | OpenAI API key | (empty) | **Yes** |
| `OPENAI_MODEL` | OpenAI chat model | "gpt-4o-mini" | No |
| `EMBEDDING_MODEL` | OpenAI embedding model | "text-embedding-3-small" | No |
| `EMBEDDING_DIMENSIONS` | Embedding vector dimensions | 1536 | No |
| `SIMILARITY_THRESHOLD` | Cosine similarity threshold | 0.85 | No |
| `SECRET_KEY` | JWT secret key | "change-me-in-production" | **Yes** |
| `ALGORITHM` | JWT algorithm | "HS256" | No |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token expiration | 30 | No |
| `RATE_LIMIT_REQUESTS` | Max requests per window | 10 | No |
| `RATE_LIMIT_WINDOW` | Rate limit window (seconds) | 300 | No |

### 2. Example `.env` File

```env
APP_NAME=FastAPI Backend
APP_ENV=development
APP_DEBUG=true
HOST=0.0.0.0
PORT=8000

DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/fastapi_db
OPENAI_API_KEY=sk-your-openai-api-key-here
OPENAI_MODEL=gpt-4o-mini
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSIONS=1536
SIMILARITY_THRESHOLD=0.85
SECRET_KEY=change-me-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
RATE_LIMIT_REQUESTS=10
RATE_LIMIT_WINDOW=300
```

## Database Migrations

### 1. Run Migrations to Apply Schema

```bash
alembic upgrade head
```

### 2. Create a New Migration After Model Changes

```bash
alembic revision --autogenerate -m "description of changes"
```

### 3. View Migration History

```bash
alembic history
```

### 4. Rollback Last Migration

```bash
alembic downgrade -1
```

### 5. Migration Files

- `alembic.ini` — Alembic configuration
- `alembic/env.py` — Environment setup (imports models, sets target_metadata)
- `alembic/versions/0001_initial_schema.py` — Initial schema (users, roles, permissions)
- `alembic/versions/0002_semantic_cache_chat_schema.py` — Semantic cache table with pgvector

**Migration 0002 Creates:**
- `chat_records` table with columns: `id`, `user_id`, `question`, `embedding` (Vector(1536)), `answer`, `similarity_score`, `source_type`, `created_at`, `updated_at`
- `chat_record_source_type` enum: `CACHE`, `OPENAI_API`
- IVFFlat index on `(user_id, embedding)` for per-user similarity search
- `vector` PostgreSQL extension

## Running the Application

### 1. Start the Development Server

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

### 2. Access Interactive Documentation

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

### 3. Health Check

```bash
curl http://localhost:8000/health
# Returns: {"status": "healthy"}
```

```bash
curl http://localhost:8000/
# Returns: {"message": "Hello World", "app": "FastAPI Backend"}
```

### 4. Authentication

The API uses JWT Bearer tokens. Obtain a token by:

```bash
# Login endpoint creates a token (implemented in routes/users.py)
POST /users/  # Creates user, then use credentials to generate token
```

Or manually create a token:

```python
from app.utils.auth import create_access_token

token = create_access_token({"sub": 1, "role": "STANDARD"}, expires_delta=30)
```

Use the token in requests:

```bash
curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:8000/chat/
```

## Development Workflow

### 1. Code Style

The project follows standard Python formatting:

```bash
# Format code with black
black app/ tests/

# Sort imports with isort
isort --profile black app/ tests/
```

### 2. Linting

```bash
# Install ruff for linting
pip install ruff

# Run linting
ruff check app/ tests/
```

### 3. Git Workflow

```bash
# Create a new branch
git checkout -b feature/description

# Stage changes
git add -A

# Commit with conventional format
git commit -m "feat: description of feature"

# Push and create PR
git push origin implement
```

### 3. Pre-commit Hooks (Optional)

```bash
pip install pre-commit
pre-commit install
pre-commit run --all-files
```

## Running Tests

### 1. Run All Tests

```bash
pytest
```

### 2. Test Coverage

```bash
pytest --cov=app --cov-report=html
```

Open `htmlcov/index.html` to view coverage report.

### 3. Test Categories

**Unit Tests** (`tests/unit/`):
- Test individual components (ChatService, similarity computation, rate limiting)
- 15 tests covering: similarity math, cache hit/miss, concurrency, history, invalidation

**Contract Tests** (`tests/contract/`):
- Test API contract compliance
- 10 tests covering: cache miss/hit, role-based access (403 for guest/auditor), rate limiting (429), embedding failure (503), history pagination, admin delete (204), non-admin delete (403), nonexistent delete (404)

**Integration Tests** (`tests/integration/`):
- Test end-to-end workflows
- 3 tests covering: cache hit workflow, rate limiting integration, service layer integration

### 4. Running Specific Test Suites

```bash
# Run only unit tests
pytest tests/unit/

# Run only contract tests
pytest tests/contract/

# Run only integration tests
pytest tests/integration/

# Run tests with verbose output
pytest -v

# Run tests with markers
pytest -m "integration"
```

### 5. Debugging Failed Tests

```bash
# Show output for failed tests
pytest -v --tb=long

# Show local variables on failure
pytest -v --tb=short
```

## Docker Development

### 1. Build Docker Image

```bash
docker build -t openrouter .
```

### 2. Run with Docker Compose

```bash
docker-compose up --build
```

### 3. Dockerfile Overview

The Dockerfile:

- Uses `python:3.14-slim` as base
- Sets working directory to `/app`
- Installs system dependencies (libpq for PostgreSQL)
- Copies requirements and installs Python packages
- Copies application code
- Exposes port 8000
- Runs `uvicorn app.main:app --reload`

### 4. Docker Compose Services

```yaml
services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+psycopg2://postgres:postgres@db:5432/fastapi_db
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - SECRET_KEY=${SECRET_KEY}
    depends_on:
      - db

  db:
    image: postgres:15
    environment:
      POSTGRES_DB: fastapi_db
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
```

### 5. Running Migrations in Docker

```bash
docker-compose exec alembic alembic upgrade head
```

Or use a dedicated migration container.

## Semantic Cache Feature

### How It Works

1. **Embedding Generation**: When a user submits a question, the system generates a 1536-dimensional embedding using OpenAI's `text-embedding-3-small` model.

2. **Cache Check**: The `ChatService.check_cache()` method queries the user's chat records using pgvector cosine similarity, ordered by best match first.

3. **Similarity Threshold**: If the best match has cosine similarity >= 85% (`SIMILARITY_THRESHOLD`), the cached answer is returned immediately.

4. **OpenAI Fallback**: If no cache hit, the request is routed to OpenAI's chat completion API, and the new Q&A pair is stored in the cache for future hits.

5. **Concurrency Handling**: A first-request-wins locking pattern ensures only one request processes per user at a time, preventing duplicate OpenAI calls.

### Key Components

| Component | File | Purpose |
|-----------|------|---------|
| **ChatRecord Model** | `app/models/chat.py` | Database model with pgvector Vector(1536) embedding |
| **ChatService** | `app/services/chat.py` | Business logic: similarity, cache check, store, history, invalidation |
| **OpenAI Client** | `app/services/openai_client.py` | Wrapper with circuit breaker for resilience |
| **API Routes** | `app/api/routes/chat.py` | POST /chat/, GET /chat/history, DELETE /chat/{id} |
| **Pydantic Schemas** | `app/schemas/chat.py` | ChatRequest, ChatResponse, ChatHistoryResponse |
| **Migration** | `alembic/versions/0002_semantic_cache_chat_schema.py` | Creates chat_records table with pgvector |

### Configuration

All semantic cache settings are environment-variable driven:

```env
# Similarity threshold for cache hits (0.0 to 1.0)
SIMILARITY_THRESHOLD=0.85

# OpenAI embedding model
EMBEDDING_MODEL=text-embedding-3-small

# Embedding vector dimensions
EMBEDDING_DIMENSIONS=1536

# Rate limiting
RATE_LIMIT_REQUESTS=10
RATE_LIMIT_WINDOW=300  # 5 minutes in seconds
```

### Performance Targets

- **Cache hit response**: < 500ms p95 (local PostgreSQL, in-memory cache)
- **Cache miss response** (OpenAI fallback): < 5s p95
- **Similarity search**: ivfflat index with 100 lists for balanced performance/accuracy
- **Concurrency**: Locking prevents duplicate processing under load

### Troubleshooting

**Issue: `no such function: cosine_similarity`**

Ensure pgvector extension is created:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

**Issue: `dimension mismatch`**

Verify `EMBEDDING_DIMENSIONS` matches the embedding model output. `text-embedding-3-small` produces 1536-dimensional vectors.

**Issue: Rate limiting 429 errors**

Reduce request frequency or increase `RATE_LIMIT_REQUESTS`/`RATE_LIMIT_WINDOW` in `.env`.

**Issue: Circuit breaker opens (503 errors)**

Check OpenAI API connectivity and rate limits. Circuit breaker automatically recovers after `recovery_timeout` (default 30 seconds).

## Project Structure Overview

```
openrouter/
├── app/                          # Application source code
│   ├── api/                      # API routes and dependencies
│   │   ├── deps.py               # Dependency providers (get_db, etc.)
│   │   └── routes/               # API endpoint routers
│   │       ├── __init__.py
│   │       ├── users.py          # User management (CRUD, auth)
│   │       ├── openai.py         # OpenAI integration endpoints
│   │       └── chat.py           # **Semantic cache chat endpoints**
│   ├── core/                     # Core configuration
│   │   ├── __init__.py
│   │   └── config.py             # pydantic-settings BaseSettings
│   ├── db/                       # Database configuration
│   │   ├── __init__.py
│   │   └── session.py            # SQLAlchemy engine, session maker, get_db
│   ├── models/                   # SQLAlchemy ORM models
│   │   ├── __init__.py           # Package init + model imports
│   │   ├── user.py               # User model (id, email, role, chat_records)
│   │   ├── chat.py               # **ChatRecord model with pgvector**
│   │   ├── role.py               # Role model
│   │   └── permission.py         # Permission model
│   ├── schemas/                  # Pydantic validation schemas
│   │   ├── __init__.py
│   │   ├── user.py               # User schemas (UserCreate, UserOut)
│   │   ├── chat.py               # **ChatRequest, ChatResponse, ChatHistoryResponse**
│   │   ├── role.py               # Role schemas
│   │   └── permission.py         # Permission schemas
│   ├── services/                 # Business logic services
│   │   ├── __init__.py
│   │   ├── openai_service.py     # Basic OpenAI wrapper
│   │   ├── openai_client.py      # **Circuit breaker wrapper**
│   │   └── chat.py               # **ChatService with caching logic**
│   ├── main.py                   # FastAPI app factory + entry point
│   └── __init__.py
├── alembic/                      # Database migrations
│   ├── versions/                 # Migration files
│   │   ├── 0001_initial_schema.py
│   │   └── 0002_semantic_cache_chat_schema.py
│   ├── env.py                    # Alembic environment config
│   └── alembic.ini
├── docs/                         # **Documentation**
│   └── instructions.md           # **This file** — how to run the project
│   └── *.md                      # Additional docs
├── specs/                        # Feature specifications
│   └── 001-semantic-cache-chat/
│       ├── plan.md               # Task execution plan
│       ├── spec.md               # Feature specification
│       ├── data-model.md         # Entity-relationship diagrams
│       ├── contracts/            # API specifications
│       │   └── chat-api.md
│       ├── quickstart.md         # Validation commands
│       ├── research.md           # Technical decisions
│       └── tasks.md              # **All Phase 1-10 tasks** (all checked complete)
├── .env                        # Local environment variables
├── .env.example                # Example environment variables
├── requirements.txt              # Python dependencies
├── .gitignore                    # Git ignore rules
├── README.md                     # Project overview
└── specs/001-semantic-cache-chat/tasks.md  # Feature task list
```