# FastAPI Backend with PostgreSQL and OpenAI

A production-ready FastAPI backend project with PostgreSQL database integration and OpenAI API connectivity.

## Semantic Cache Chat Feature

This implementation adds a semantic caching layer to the chat API, using vector embeddings and pgvector for PostgreSQL to provide instant cached responses for repeated or semantically similar questions.

### Architecture

- **Vector Embeddings**: OpenAI `text-embedding-3-small` model generates 1536-dimensional embeddings for each question
- **Cosine Similarity**: 85% threshold determines when a cached answer can be returned
- **pgvector**: PostgreSQL extension for efficient vector similarity search with ivfflat indexing
- **Service Layer**: Business logic separated into `ChatService` with methods for similarity computation, cache checking, and record storage
- **Concurrency**: First-request-wins locking pattern prevents duplicate processing
- **Circuit Breaker**: Graceful degradation when OpenAI API is unavailable

### Setup

The semantic cache feature is automatically included after running the Phase 1-10 implementation tasks. No additional configuration is required beyond the existing environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `EMBEDDING_MODEL` | OpenAI embedding model | "text-embedding-3-small" |
| `EMBEDDING_DIMENSIONS` | Embedding vector dimensions | 1536 |
| `SIMILARITY_THRESHOLD` | Cosine similarity threshold for cache hits | 0.85 |
| `RATE_LIMIT_REQUESTS` | Max requests per user window | 10 |
| `RATE_LIMIT_WINDOW` | Rate limit window in seconds | 300 |

## Project Structure

```
rag_ubv/
├── backend/              # FastAPI, migrations, tests, and UBV documents
│   ├── app/
│   ├── alembic/
│   ├── tests/
│   ├── ubv_docs/
│   ├── alembic.ini
│   └── requirements.txt
├── Dockerfile
├── frontend/             # React frontend
├── docs/                 # Project documentation
├── specs/                # Feature specifications and task tracking
├── .env                  # Local environment variables
├── .env.example          # Example environment variables
├── docker-compose.yml
└── README.md
```

## Run locally

Install the backend dependencies, then start the API from the `backend` folder:

```powershell
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --env-file ..\.env
```

Run these commands after changing the current directory to `backend`. The API command reads environment variables from the root `.env` file.

To run the frontend and API with Docker, create `backend/.env` using the
variables in `.env.example`, and set `DATABASE_URL` to your PostgreSQL
connection string. Railway's `postgres://` URLs are supported. After backing up
the database and reviewing its migration state, run
`docker compose run --rm --no-deps app alembic upgrade head`, then run
`docker compose up --build` from the repository root (or `backend`). Open
`http://localhost:5173`; the API is available at `http://localhost:8000`.
Set `VITE_API_BASE_URL` in the root `.env` to override the browser-facing API
URL, for example when using a tunnel. The optional local PostgreSQL service can
be started with `docker compose --profile local-db up -d db`; for that service,
set `DATABASE_URL` in `backend/.env` to the `db` URL from `.env.example`.

## Features

- **FastAPI** web framework with automatic OpenAPI documentation
- **PostgreSQL** database with SQLAlchemy ORM and Alembic migrations
- **OpenAI API** integration for text generation and embeddings
- **User authentication** system with password hashing and JWT tokens
- **Semantic cache** with vector similarity search for instant cached responses
- **UBV document ingestion (RAG)**: batch pipeline over `backend/ubv_docs/raw/` → `backend/ubv_docs/processed/` with SHA-256 dedup, PyMuPDF extraction, article-aware chunking (`tiktoken`), batched embeddings and pgvector storage (HNSW cosine + Spanish GIN full-text indexes); requires `pgvector/pgvector:pg15` for the `db` service in `docker-compose.yml`
- **Role-based access control** (ADMIN, STANDARD, GUEST, AUDITOR)
- **Rate limiting** (configurable per-user sliding window)
- **Circuit breaker** pattern for OpenAI API resilience
- **Structured JSON logging** with correlation_id for request tracing
- **Metrics middleware** for latency tracking (p50/p95, error rates)
- **Docker support** for easy deployment
- **Environment-based configuration** using pydantic-settings

## API Endpoints

### Users
- `POST /users/` - Create a new user
- `GET /users/` - List users (with pagination)
- `GET /users/{user_id}` - Get a specific user

### OpenAI
- `POST /openai/generate` - Send a prompt to OpenAI and get a response

### Chat (Semantic Cache)
- `POST /chat/` - Submit a question (returns cached answer or routes to OpenAI)
- `GET /chat/history` - Get paginated chat history
- `DELETE /chat/{record_id}` - Invalidate a cache record (admin only)

### Documents (UBV RAG ingestion)
- `POST /documents/process` - Ingest every new `.pdf`/`.md`/`.txt` in `UBV_DOCS_RAW_DIR` (admin only): SHA-256 dedup → text extraction → semantic chunking → batched embeddings → transactional persist in `ubv_document_chunks` → move to `UBV_DOCS_PROCESSED_DIR`. Returns a per-file batch summary (`processed` / `skipped_duplicate` / `failed`)
- `GET /documents/` - List registered documents (admin or auditor, paginated)
- `DELETE /documents/{document_id}` - Delete a document and its chunks in cascade (admin only)

### Roles
- `POST /roles/` - Create a new role
- `GET /users/` - List roles (with pagination)
- `GET /roles/{role_id}` - Get a specific role
- `GET /roles/name/{role_name}` - Get a role by name
- `PUT /roles/{role_id}` - Update a role
- `DELETE /roles/{role_id}` - Delete a role

### Permissions
- `POST /permissions/` - Create a new permission
- `GET /permissions/` - List permissions (with pagination)
- `GET /permissions/{permission_id}` - Get a specific permission
- `GET /permissions/name/{permission_name}` - Get a permission by name
- `PUT /permissions/{permission_id}` - Update a permission
- `DELETE /permissions/{permission_id}` - Delete a permission

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `APP_NAME` | Application name | "FastAPI Backend" |
| `APP_ENV` | Environment (development/staging/production) | "development" |
| `APP_DEBUG` | Enable debug mode | true |
| `HOST` | Server host | "0.0.0.0" |
| `PORT` | Server port | 8000 |
| `DATABASE_URL` | PostgreSQL connection string | postgresql+psycopg2://postgres:postgres@localhost:5432/fastapi_db |
| `OPENAI_API_KEY` | OpenAI API key | (required) |
| `OPENAI_MODEL` | OpenAI model to use | "gpt-4o-mini" |
| `EMBEDDING_MODEL` | OpenAI embedding model | "text-embedding-3-small" |
| `EMBEDDING_DIMENSIONS` | Embedding vector dimensions | 1536 |
| `SIMILARITY_THRESHOLD` | Cosine similarity threshold for cache hits | 0.85 |
| `SECRET_KEY` | Secret key for JWT tokens | "change-me-in-production" |
| `ALGORITHM` | JWT algorithm | "HS256" |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token expiration time | 30 |
| `RATE_LIMIT_REQUESTS` | Max requests per user window | 10 |
| `RATE_LIMIT_WINDOW` | Rate limit window in seconds | 300 |
| `UBV_DOCS_RAW_DIR` | UBV documents ingestion input dir (relative to `backend/`) | `ubv_docs/raw` |
| `UBV_DOCS_PROCESSED_DIR` | UBV documents destination dir after ingestion (relative to `backend/`) | `ubv_docs/processed` |
| `CHUNK_SIZE_TOKENS` | Target chunk size for document ingestion | 800 |
| `CHUNK_OVERLAP_TOKENS` | Overlap between consecutive chunks | 100 |
| `EMBEDDING_BATCH_SIZE` | Texts per embedding batch request | 100 |

On cache misses, chat combines pgvector similarity with Spanish full-text
search, reranks candidates with `OPENAI_MODEL`, and sends relevant fragments
from the user's project to OpenAI as context. Cache hits return stored answers
without retrieval; existing cached answers may predate document ingestion.
Users without a project receive no document context.

## Database Migrations

To create a new migration after modifying models:
```bash
cd backend
alembic revision --autogenerate -m "description"
```

To apply migrations:
```bash
cd backend
alembic upgrade head
```

To rollback the last migration:
```bash
cd backend
alembic downgrade -1
```

The semantic cache migration (0002) creates the `chat_records` table with:
- `embedding` column as pgvector Vector(1536)
- ivfflat index on `(user_id, embedding)` for efficient per-user similarity search
- `chat_record_source_type` enum type for source tracking

## Testing

Run tests with pytest:
```bash
cd backend
pytest
```

All 28 tests pass across unit, contract, and integration test suites.

## License

MIT