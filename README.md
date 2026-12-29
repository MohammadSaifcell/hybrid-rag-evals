# Hybrid RAG Evals
### AI-Powered Document Intelligence & Medical Report Assistant

A full-stack Retrieval-Augmented Generation (RAG) application designed to process, index, retrieve, and answer questions from uploaded documents using hybrid search and AI-powered response generation.

**Repository:** [MohammadSaifcell/hybrid-rag-evals](https://github.com/MohammadSaifcell/hybrid-rag-evals)

**Project Status:** Active Development

---

## Overview

Hybrid RAG Evals combines semantic vector retrieval and keyword-based retrieval to provide context-aware answers from uploaded documents.

The application includes a React frontend, FastAPI backend, PostgreSQL database with pgvector support, document processing, OCR capabilities, authentication, and evaluation utilities.

The system is designed with modular backend services and an extensible architecture.

## Key Features

### Document Intelligence
- PDF document upload and processing.
- Document text extraction and chunking.
- OCR support for scanned documents using Tesseract.
- Document indexing and retrieval.
- Document search and management.

### Hybrid Retrieval
- BM25 keyword-based retrieval.
- Vector similarity search using embeddings.
- Reciprocal Rank Fusion (RRF).
- Configurable top-K retrieval.
- Optional cross-encoder reranking.

### AI Question Answering
- Context-aware question answering.
- Grounded response generation.
- Source citations with document and page references.
- Response latency information.
- Response caching.

### Authentication & Organization
- User registration and login.
- JWT-based authentication.
- Organization-based membership.
- Role-based authorization.
- Organization-scoped document access.

### Frontend
- React and TypeScript application.
- Authentication interface.
- Dashboard.
- Document management interface.
- Document upload interface.
- AI chat interface.
- Citation display.
- Responsive user interface.

### Evaluation
- RAGAS evaluation utility.
- Sample evaluation questions.
- Retrieval and answer-quality evaluation workflow.

Note: Evaluation utilities are included in the repository; actual benchmark scores should be reported only after running evaluations.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Language | Python 3.12+ |
| Backend | FastAPI |
| Frontend | React 19, TypeScript |
| Build Tool | Vite |
| Styling | CSS, Tailwind CSS |
| Database | PostgreSQL 16 |
| Vector Search | pgvector |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Authentication | JWT |
| AI Model | Gemini |
| Embeddings | Google / OpenAI configurable |
| Keyword Retrieval | BM25 |
| Ranking | Reciprocal Rank Fusion |
| Reranking | Sentence Transformers |
| OCR | Tesseract |
| PDF Processing | PyMuPDF |
| Evaluation | RAGAS |
| Containerization | Docker, Docker Compose |

---

## System Architecture

The application follows a modular full-stack architecture.

```text
                 USER
                   |
                   v
          REACT + TYPESCRIPT
              FRONTEND
                   |
             REST API / HTTP
                   |
                   v
             FASTAPI BACKEND
                   |
       +-----------+-----------+
       |           |           |
       v           v           v
 Authentication  Document    AI Question
 & Authorization Processing  Answering
                   |           |
             +-----+-----+     |
             |           |     |
             v           v     v
           OCR       Text      Hybrid
         Processing  Chunking  Retrieval
                               |
                    +----------+----------+
                    |                     |
                    v                     v
                BM25 Search          Vector Search
                    |                     |
                    +----------+----------+
                               |
                               v
                         RRF RANKING
                               |
                               v
                         RERANKING
                               |
                               v
                       CONTEXT ASSEMBLY
                               |
                               v
                        AI GENERATION
                               |
                               v
                      ANSWER + CITATIONS
                               |
                               v
                         USER RESPONSE

             POSTGRESQL + PGVECTOR
              Persistent Data Layer
```

Architecture diagram: [`docs/architecture.svg`](docs/architecture.svg)

---

## Project Structure

```text
hybrid-rag-evals/
|
|-- backend/
|   |-- app/
|   |   |-- services/
|   |   |   |-- answer.py
|   |   |   |-- embeddings.py
|   |   |   |-- ocr.py
|   |   |   `-- retrieval.py
|   |   |
|   |   |-- __init__.py
|   |   |-- auth_routes.py
|   |   |-- config.py
|   |   |-- db.py
|   |   |-- dependencies.py
|   |   |-- main.py
|   |   |-- models.py
|   |   |-- routes.py
|   |   |-- schemas.py
|   |   `-- security.py
|   |
|   `-- migrations/
|       `-- versions/
|
|-- frontend/
|   |-- public/
|   |-- src/
|   |   |-- assets/
|   |   |-- App.tsx
|   |   |-- App.css
|   |   |-- index.css
|   |   `-- main.tsx
|   |
|   |-- index.html
|   |-- package.json
|   |-- package-lock.json
|   `-- vite.config.ts
|
|-- docs/
|   `-- architecture.svg
|
|-- evals/
|   |-- run_ragas_eval.py
|   `-- sample_questions.json
|
|-- .env.example
|-- .gitignore
|-- alembic.ini
|-- Dockerfile
|-- docker-compose.yml
|-- requirements.txt
`-- README.md
```

---

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js and npm
- Docker Desktop
- Git
- Tesseract OCR (for scanned PDF OCR)

### 1. Clone Repository

```bash
git clone https://github.com/MohammadSaifcell/hybrid-rag-evals.git
cd hybrid-rag-evals
```

### 2. Configure Environment

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Configure the required AI provider API key and other environment variables in `.env`.

Never commit your actual `.env` file or API keys.

### 3. Start PostgreSQL

```bash
docker compose up -d db
```

### 4. Install Backend Dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 5. Run Database Migrations

```bash
alembic upgrade head
```

### 6. Start Backend

```bash
uvicorn app.main:app --app-dir backend --reload --port 8000
```

API documentation:

http://localhost:8000/docs

### 7. Start Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend:

http://localhost:5173/

### 8. Build Frontend

```bash
npm run build
```

---

## API Overview

The backend exposes REST API endpoints under `/api/v1`.

| Endpoint | Purpose |
|---|---|
| `/auth/register` | User registration |
| `/auth/login` | User authentication |
| `/auth/me` | Current authenticated user |
| `/documents` | Document listing and search |
| `/documents/upload` | Upload and index documents |
| `/documents/{id}` | Retrieve document details |
| `/documents/{id}` | Document deletion |
| `/ask` | Ask questions against indexed documents |

Refer to the FastAPI Swagger interface for request schemas, authentication requirements, and response details.

---

## Hybrid RAG Workflow

1. User uploads a document.
2. Document text is extracted.
3. OCR is used where scanned-document processing is required.
4. Extracted text is divided into chunks.
5. Chunks are embedded and indexed.
6. User submits a question.
7. BM25 and vector retrieval independently find relevant chunks.
8. Reciprocal Rank Fusion combines retrieval results.
9. Optional reranking improves candidate ordering.
10. Relevant context is passed to the AI model.
11. The application returns an answer with source citations.

---

## Security Considerations

- JWT-based authentication.
- Organization-scoped data access.
- Role-based authorization.
- Environment-based configuration.
- API credentials excluded from version control.
- Database-backed persistence.

Production deployment requires additional configuration and security review, including production secrets, HTTPS, database access controls, and privacy safeguards.

---

## Current Development Scope

The repository contains the initial full-stack application implementation, including the frontend, backend APIs, document-processing services, authentication, database migrations, and evaluation utilities.

Further development may include:
- Expanded automated test coverage.
- Advanced RAGAS evaluation reporting.
- Production deployment configuration.
- Monitoring and observability.
- Additional document-processing capabilities.
- Further frontend improvements.

---

## License

This project is currently maintained as a development and portfolio project.

A formal open-source license can be added separately.

---

## Author

**Mohammad Saif Moinuddin**

GitHub: [@MohammadSaifcell](https://github.com/MohammadSaifcell)

Project Repository: [Hybrid RAG Evals](https://github.com/MohammadSaifcell/hybrid-rag-evals)

---

*Built with Python, FastAPI, React, PostgreSQL, and modern Retrieval-Augmented Generation techniques.*
