# Personal Knowledge OS (PKOS)

A robust, production-grade Retrieval-Augmented Generation (RAG) system for integrating diverse personal data, managing a vector store, and providing context-rich answers via an LLM.

Currently in **Week 2** development: Document Ingestion Pipeline, Celery Background Worker, Text Extraction (PDF, DOCX, TXT), Chunking, and Database Storage.

## Tech Stack
- **Backend**: FastAPI, SQLAlchemy, Alembic, Celery, Redis
- **Database**: PostgreSQL with `pgvector` extension
- **Frontend**: Next.js (App Router), Tailwind CSS, ShadCN UI
- **Auth**: JWT Authentication (Email/Password)
- **Infrastructure**: Docker & Docker Compose

---

## Getting Started

### Prerequisites
- [Docker](https://docs.docker.com/get-docker/)
- [Docker Compose](https://docs.docker.com/compose/install/)

### Environment Variables
1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Adjust the variables in `.env` as needed (e.g., `SECRET_KEY`).

### Running the Project

To start the application, use Docker Compose:

```bash
docker compose up -d
```

This will spin up five containers:
1. **db**: PostgreSQL instance initialized with the `pgvector` extension on port `5432`.
2. **redis**: Redis instance for Celery task queuing.
3. **backend**: FastAPI backend running on `http://localhost:8000`.
4. **celery_worker**: Background worker for processing document ingestion tasks.
5. **frontend**: Next.js app running on `http://localhost:3000`.

### Database Migrations
On the first run, or when models change, you need to apply migrations to create the database tables.

Run migrations against the running database container:
```bash
docker compose exec backend alembic upgrade head
```

### Accessing the Application

- **Frontend UI**: [http://localhost:3000](http://localhost:3000)
- **Backend API Docs (Swagger UI)**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Backend API Docs (ReDoc)**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

## Development

### Backend Structure
Following Clean Architecture principles:
- `app/api/v1/`: API route controllers
- `app/core/`: Configuration, security logic, celery app
- `app/db/`: Database connection and sessions
- `app/models/`: SQLAlchemy ORM models (including `DocumentChunk`)
- `app/schemas/`: Pydantic input/output schemas
- `app/repositories/`: Database interaction layer
- `app/services/`: Business logic layer (storage, chunking, extraction, celery tasks)
- `app/dependencies/`: Reusable dependencies (like auth context)

### Frontend Structure
- `src/app/`: Next.js App Router pages (`/login`, `/register`, `/dashboard`, `/dashboard/documents`)
- `src/components/ui/`: Reusable ShadCN UI components

## Document Ingestion Workflow
1. User logs in and uploads a document via the Frontend (`/dashboard/documents`).
2. The file is sent via API (`POST /api/v1/documents/upload`), saved locally using `LocalStorageProvider`, and a database record is created.
3. A Celery task (`process_document_task`) is queued.
4. The Celery worker picks up the task, reads the file, extracts the text using `pdfplumber`/`docx`, and splits it into chunks using the `RecursiveTextSplitter`.
5. The extracted chunks are saved to the `DocumentChunk` table.
6. The frontend polls the API (`GET /api/v1/documents`) and updates the document status to `processed`.

## Next Steps
- **Week 3**: Gemini Embeddings and pgvector chunks integration.
- **Week 4**: Retrieval and LLM answering setup.
