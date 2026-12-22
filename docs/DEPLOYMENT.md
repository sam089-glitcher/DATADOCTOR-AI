# DataDoctor AI — Deployment Guide

For the verified local configuration see [the private beta deployment guide](DEPLOYMENT_GUIDE.md). The topology below is historical guidance. Review the [production checklist](PRODUCTION_CHECKLIST.md) before staging changes.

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
6. Run the monitor process with a protected connector key and an explicit source registry. Diagnostics run locally.
7. Review expiry dates and deletion requests with the data owner. No automatic purge is enabled.

## Containerized Launch

```bash
test -e .env || cp .env.example .env
# Edit .env with strong production secrets
docker compose up -d --build
```

## Cloud Hosting: Vercel (Frontend) + Render / Railway (Backend)

### 1. Render API blueprint for an approved deployment
1. Push your repository to GitHub (`origin/main`).
2. In [Render Dashboard](https://dashboard.render.com/), click **New + -> Blueprint** and select `sam089-glitcher/DATADOCTOR-AI`.
3. Render reads [`render.yaml`](../render.yaml) automatically, builds `backend/Dockerfile`, runs `alembic upgrade head`, and starts FastAPI on `$PORT`.
4. Copy the live backend URL (for example `https://datadoctor-ai-api.onrender.com`) and verify `/api/v1/health`.

The blueprint requires PostgreSQL, S3-compatible storage and exact HTTPS origins. It covers only the API. Provision persistent workers and a broker separately before enabling scheduled processing. Automatic deployment is disabled.

### 2. Deploy Frontend on Vercel
1. In [Vercel Dashboard](https://vercel.com/new), import `sam089-glitcher/DATADOCTOR-AI`.
2. Set **Root Directory** to `frontend`.
3. Add Environment Variable:
   - `NEXT_PUBLIC_API_URL` = `https://<your-render-backend-url>` (no trailing slash).
4. Click **Deploy**.
5. Restrict `CORS_ORIGINS` on Render to your exact Vercel production URL once deployed.

## Database Migrations

The backend Docker command automatically runs `alembic upgrade head` on startup. To apply migrations manually:

```bash
cd backend
alembic upgrade head
```

## Local Windows runbook

Use a fresh local database and separate test files. Never point automated tests at a live site. Keep API and frontend hostnames consistent for cookies. Use Python 3.11 and Node compatible with the lockfile. The example environments are for local development. Keep real .env files outside version control. Set a separate random signing secret in local use.

```powershell
Set-Location D:\datadoctor-ai\backend
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

In a second PowerShell from backend, run the persistent scheduler.

```powershell
.\.venv\Scripts\python.exe -m app.monitor_worker
```

In a third PowerShell start the web app.

```powershell
Set-Location D:\datadoctor-ai\frontend
if (-not (Test-Path .env.local)) { Copy-Item .env.example .env.local }
npm.cmd ci
npm.cmd run dev
```

Open http://localhost:3000. Verify /api/v1/health and /api/v1/ready on the API. Readiness checks the subscription table, production migration head and local storage access or bucket visibility. Monitor worker health separately by comparing scheduled due times with successful scans. A development thread pool can run ML work. For a durable broker deploy Celery separately. The web and API processes alone cannot execute schedules.

## Private PostgreSQL connector

Keep the API and monitor worker on a network that can reach the approved endpoint. Restrict egress to the source address, database and private storage. The registry is controlled by the server operator. Give a dedicated reader CONNECT, schema USAGE and SELECT on required ordinary tables only. Deny writes, ownership, elevated privileges and inherited administration. Use a dedicated certificate authority file readable by both processes and pin the intended address. No arbitrary SQL field or client-controlled network address is accepted.

Set CONNECTOR_KEY to a fresh Fernet key via a secret manager on API and monitor worker. It is distinct from SECRET_KEY. Back it up away from the database. Preserve it when restoring or changing environments. Changing SECRET_KEY also changes the category fingerprints. Use this shape for POSTGRES_SOURCES, replacing identifiers and the example address.

```json
{"warehouse":{"workspace":"workspace-uuid","host":"warehouse.internal","address":"192.0.2.10","port":5432,"database":"warehouse","user":"quality_reader","schema":"sales","ca":"/run/secrets/warehouse-ca.pem"}}
```

Only development loopback permits a non-TLS source. Only development accepts the special workspace local-demo, shared across local test workspaces. Never configure that alias for real data. Set an actual workspace UUID in deployments. Enter the reader password only in the connection form over a trusted channel. Set password management and rotation procedures before use. PostgreSQL scans count the selected ordinary table exactly, then take up to 2,000 rows, at most 80 columns and at most 256 characters per supported field. The first rows can be biased. Exact counts may time out on large tables. Timeouts are 5s connect, 10s statement and 1.5s lock.

## Subscription and account operations

Server operators can grant terms using the organization ID shown on Usage & subscription. Each grant starts a new term and resets term-based metering. No charge, proration, renewal or refund occurs. The development-only --simulate flag also changes access and writes a labeled history event, so use it only with synthetic accounts.

```powershell
.\.venv\Scripts\python.exe -m app.billing_admin ORGANIZATION_ID professional monthly
.\.venv\Scripts\python.exe -m app.billing_admin ORGANIZATION_ID business annual --simulate
```

Use PLAN_OVERRIDES as a JSON map, for example {"professional":{"price":2999,"monitors":5}}. The default GRACE_DAYS is 3 for an uncanceled paid term. A downgrade can pause existing monitors above the new allowance. Review limits and manually resume eligible monitors. Raw byte limits cover original uploads. Training quotas count accepted jobs per term.

For recovery and verification, set SMTP_HOST, SMTP_PORT, SMTP_SENDER and any required SMTP_USER and SMTP_PASSWORD. The current transport requires implicit TLS. Delivery is disabled by default. Verify with a dedicated staging mailbox before enabling. Monitor failures and review pending deletion requests in account_controls where deletion_requested_at is non-null. Verify ownership and handle shared resources before any approved erasure. Avoid deleting user rows by hand because legacy foreign keys cascade to datasets.

## Migrate an existing SQLite installation

1. Quiesce writers. Preserve the SQLite file with its WAL using a consistent backup and copy the private storage tree, including version sidecars and reports, to a protected target. The migration command copies SQL records only. Configure the target storage and verify its keys separately. Retain the connector key if sources already exist.
2. In a dedicated backend shell set DATABASE_URL to a new empty PostgreSQL database through psycopg. Do not deploy workers or route live traffic there yet. Run the commands below. The copy command upgrades a private SQLite snapshot, checks references and counts, and rejects populated targets. Do not run the initial creation migration against an unversioned existing SQLite file.
3. Compare counts, sign in, test representative historical downloads and check membership boundaries. Sessions and verification codes intentionally require fresh authentication. Rehearse rollback by reverting traffic to the intact original while writes are still paused. Obtain deployment authorization before any cutover.

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m app.migrate_sqlite D:\isolated-backup\datadoctor.db
```

## Backup and recovery

With writes paused, point PGHOST, PGPORT and PGUSER at the intended database server, use a private password file, and run the script from the repository root. Use matching PostgreSQL tools on PATH or specify -Bin. Keep the dump, the private file snapshot and key backup protected and access-controlled. A readable dump catalog alone does not demonstrate recoverability.

```powershell
$archive = .\scripts\backup-postgres.ps1 -Directory D:\protected-backups -Database datadoctor
createdb datadoctor_restore_check
if ($LASTEXITCODE -ne 0) { throw 'Choose a new, empty destination' }
pg_restore --exit-on-error --no-owner --dbname=datadoctor_restore_check $archive
```

Restore files to a separate private location, verify checksums and representative downloads, validate SQL counts and run isolation checks before using the recovered service. Keep source connectivity disabled during rehearsal. Invalidate restored sessions before any real recovery.

## Compose and hosting limits

Use docker compose --env-file .env.example config --quiet for structural validation. Before local startup replace example secrets, use URL-safe database credentials and confirm the volume names refer to an isolated installation. Ports bind to loopback. Production requires ENVIRONMENT=production, PostgreSQL, HTTPS, restricted network access, persistent storage, secret injection and explicit CORS_ORIGINS. Set NEXT_PUBLIC_API_URL and NEXT_PUBLIC_SITE_URL at build time. Use same-site frontend and API hostnames behind TLS. Cross-site Vercel and Render cookies may be blocked by the browser. Never pass server secrets to Next.

Compose starts Redis, PostgreSQL, MinIO, API, Celery, the monitor worker and Next. The example MinIO credentials are for development only. Provision a private bucket and restricted application identity for production. Confirm version pinning, third-party licenses and internal TLS before distribution. Self-hosted software still requires compute, persistent disk, backup, bandwidth and operations. Email, managed services and future payment processing may incur fees. The supplied infrastructure has no assumed uptime or free-tier guarantee.

### Local port selection

The setup examples assume a new environment. This checkout had an existing frontend API setting on localhost port 8001 during verification. Keep existing configuration files intact. For that setting start Uvicorn with --port 8001 and open the frontend at http://localhost:3000. After any client URL change, restart the development server or rebuild the production bundle. The tests used independent databases and storage paths.
