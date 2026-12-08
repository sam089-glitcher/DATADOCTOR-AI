# DataDoctor AI — Deployment Guide

## Production Topology

DataDoctor AI is designed for containerized deployment with separated web, API, worker, database, cache/broker, and private object storage services:

- **Web (`frontend`)**: Next.js 14 production server on port `3000`.
- **API (`backend`)**: FastAPI + Uvicorn behind TLS reverse proxy (Nginx / ALB / Cloudflare) on port `8000`.
- **Worker (`celery`)**: Celery worker executing long-running ML training and profiling jobs.
- **Database**: PostgreSQL 16 managed via Alembic migrations (`alembic upgrade head`).
- **Broker / Result Backend**: Redis 7.
- **Object Storage**: Private S3-compatible bucket (AWS S3, MinIO, or Cloudflare R2) with public access disabled.

## Environment Checklist Before Production

1. Generate a cryptographically random `SECRET_KEY` (at least 32+ random bytes).
2. Set `ENVIRONMENT=production` and restrict `CORS_ORIGINS` strictly to your frontend domain(s).
3. Configure `DATABASE_URL=postgresql+psycopg://user:password@host:5432/dbname`.
4. Configure `STORAGE_BACKEND=s3`, `S3_BUCKET_NAME`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, and `S3_ENDPOINT_URL` (for MinIO/R2).
5. Configure `USE_CELERY=true`, `CELERY_BROKER_URL`, and `CELERY_RESULT_BACKEND`.
6. Optionally configure `LLM_PROVIDER=openai` or `gemini` with server-side API keys (never expose keys to frontend).
7. Schedule periodic cleanup of expired datasets according to `expires_at` / `retention_days`.

## Containerized Launch

```bash
cp .env.example .env
# Edit .env with strong production secrets
docker compose up -d --build
```

## Database Migrations

The backend Docker command automatically runs `alembic upgrade head` on startup. To apply migrations manually:

```bash
cd backend
alembic upgrade head
```
