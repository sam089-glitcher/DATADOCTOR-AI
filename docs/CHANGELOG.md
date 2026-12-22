# Local changes since 27120c3

## P0

- backend/app/services and api, core/config.py, core/tasks.py, schemas, main.py. Strict version lookup, parser consistency, guarded exports, score transparency, job deduplication, local assistant, preview receipts and limits.
- frontend/src/app. Corrected absolute claims, prepared-data warning and enforced preview. Added ESLint configuration and pinned development dependencies.
- backend/tests. Added guardrail tests and updated optimization callers to acquire preview receipts while retaining the original assertions.
- No P0 schema change. New settings HEALTH_WEIGHTS and MAX_DATASET_CELLS. See TEST_RESULTS.md for verification.

## P1–P2

- Added tenancy.py, workspaces.py, cookie authentication, membership checks in security.py, storage and job scoping, Team and the workspace selector. 0002_workspaces maps legacy personal resources without changing original files.
- Added migrate_sqlite.py for a quiescent SQLite source and empty PostgreSQL destination. No new service dependency for local development. PostgreSQL uses the existing psycopg driver.

## P3–P8

- Added monitoring models, API and page, postgres_source.py, monitor_worker.py, observations.py and 0003_monitoring. New POSTGRES_SOURCES and CONNECTOR_KEY settings and cryptography dependency. Run the monitor separately.
- Added fixed and previous-success comparisons, seven constrained rule types, evidence, acknowledgments and recovery. See tests/test_observations.py and TEST_RESULTS.md for bounds.

## P9–P11

- Added 0004_subscriptions, billing models, plans.py, billing_admin.py, subscription routes, PlanList, usage UI and tests/test_subscriptions.py. PLAN_OVERRIDES and GRACE_DAYS are server settings. No payment calls.
- Dashboard, landing, metadata, robots, sitemap, shell, CSP and browser coverage changed. NEXT_PUBLIC_SITE_URL configures canonical host. API adds readiness, redacted structured logs and production settings validation. Updated Docker build contexts, Compose, Render blueprint, example environments and scripts/backup-postgres.ps1. No changes to running cloud services.

## Verification follow-up

- Added services/partitions.py, split options in both training contracts, nested search and group/time controls in Diagnostics. Added test_partitions.py.
- Monitoring adds incident JSON download and comparison of selected snapshots. Added API and browser coverage.
- 0005_account_controls adds hashed expiring codes, email verification and review requests. Added api/accounts.py, models/accounts.py, AccountControls.tsx and tests/test_accounts.py. Optional SMTP_HOST, SMTP_SENDER, SMTP_PORT, SMTP_USER and SMTP_PASSWORD use standard library TLS. No new library. Copies exclude verification and recovery codes.
- Added tests/benchmark_upload.py and frontend access component tests. Updated docs, example settings, readiness, login and Settings.

## Worker compatibility

Docker integration revealed that redis-py 5.3.1 could not start the installed Celery transport. backend/requirements.txt now requires redis 6.4 or later within major 6. A real worker and the full pytest regression passed with 6.4.0. Added tests/postgres_scenario.py for repeatable controlled changes to synthetic data.

## Comparison review

Centralized model and fairness selection in services/comparison.py for api/optimization.py and api/reports.py. Added holdout sizes to new experiment metadata. Removed remaining broad readiness and leakage claims, adjusted health indicator status in Settings and added regression coverage in tests/test_guardrails.py.
