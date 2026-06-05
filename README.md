# Personal Knowledge OS (PKOS)

A robust, production-grade Retrieval-Augmented Generation (RAG) system for integrating diverse personal data, managing a vector store, and providing context-rich answers via an LLM.

Currently in **Week 2.1** development: Document Ingestion Pipeline Stabilization, Chunking Settings, Celery Retries, UI Improvements, and Metadata Integration.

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
2. Adjust the variables in `.env` as needed (e.g., `SECRET_KEY`, `MAX_FILE_SIZE_MB`).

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

## Document Ingestion Workflow
1. User logs in and uploads a document via the Frontend (`/dashboard/documents`).
2. The file is sent via API (`POST /api/v1/documents/upload`), saved locally using `LocalStorageProvider` (via DI), and a database record is created.
   * Note: The endpoint enforces a maximum file size constraint.
3. A Celery task (`process_document_task`) is queued with retry handling built in.
4. The Celery worker picks up the task, reads the file, extracts the text using `pdfplumber`/`docx`, and splits it into chunks using the `RecursiveTextSplitter`.
5. The extracted chunks (and metadata) are saved to the `DocumentChunk` table.
6. The frontend polls the API (`GET /api/v1/documents`) and updates the document status to `processed`.
7. You can inspect chunks created via `GET /api/v1/documents/{document_id}/chunks`.

## Next Steps
- **Week 3**: Gemini Embeddings and pgvector chunks integration.
- **Week 4**: Retrieval and LLM answering setup.
