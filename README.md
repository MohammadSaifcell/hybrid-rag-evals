# Hybrid RAG Document & Medical Report Assistant

A deployable starter for PDF-grounded question answering using FastAPI, PostgreSQL/pgvector,
BM25, Reciprocal Rank Fusion (RRF), FlashRank reranking and Gemini.

## Architecture

`PDF upload -> PyMuPDF page extraction -> overlapping chunks -> embeddings -> PostgreSQL/pgvector`
`Question -> BM25 + vector search -> RRF -> reranker -> Gemini grounded answer -> page citations`

## Evaluation scorecard

| Metric | Reported value |
|---|---:|
| Context relevance | Not yet measured |
| Faithfulness | Not yet measured |
| Tool/citation accuracy | Not yet measured |
| Average latency | Measured by `evals/run_ragas_eval.py` |

Do not publish illustrative metrics as measured results. Run the benchmark against the actual
sample PDFs and human-verified references before adding percentages to a CV or README.

## Local setup

1. Copy `.env.example` to `.env` and set `GEMINI_API_KEY`.
2. Start services: `docker compose up --build`.
3. API docs: http://localhost:8000/docs
4. Upload a PDF using `POST /api/v1/documents/upload`.
5. Ask questions using `POST /api/v1/ask`.

For local Python development, create a Python 3.12 virtual environment, install
`requirements.txt`, start PostgreSQL with pgvector, then run:
`uvicorn app.main:app --reload --app-dir backend`

## API

- `GET /api/v1/health`
- `POST /api/v1/documents/upload` (multipart PDF)
- `POST /api/v1/ask` (`{"question":"..."}`)

## Deployment

Set `DATABASE_URL`, `GEMINI_API_KEY`, and other environment variables in Render, Railway or AWS.
Use a managed PostgreSQL instance with pgvector enabled. Run one API process per container;
persist uploads only if you intentionally use local file storage. For production, prefer object
storage and a background job queue for large ingestion jobs.

## Important production work before handling real medical data

This repository is a functional starter, not a certified medical device or a completed
compliance assessment. Add authentication, tenant isolation, encryption at rest, audit logs,
retention/deletion workflows, rate limiting, malware scanning, secrets management, backups,
and a privacy/legal review before real patient data. Do not use outputs for diagnosis or treatment.
