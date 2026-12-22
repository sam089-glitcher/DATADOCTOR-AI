# Baseline audit · 27120c3

The checkout was clean. Scope includes tracked code, docs, tests, sample fixture, configuration and asset references. No live customer data, environment secrets or production infrastructure were inspected. This is a source and synthetic runtime audit, not a deployment attestation.

## Paths through the system

| Entry in frontend/src/app | Backend path under backend/app | State and failure modes at baseline |
|---|---|---|
| page, auth, login, register, settings | api/auth.py → core/security.py → users | React Hook Form and Zod → src/lib/api.ts. Bcrypt and JWT. localStorage bearer, client-only logout, no revocation. Retention updates only the default for future uploads. |
| dashboard, layout/AppShell, context/workspace-context | api/datasets.py, jobs.py, diagnostics.py | Lists current user's datasets with all versions and example values, 50 jobs and active dataset experiments. Swallowed fetch errors resemble empty states. No tenant dimension. |
| upload, explorer | api/datasets.py → services/loader.py → core/storage.py, datasets, dataset_versions, analysis_results | Extension, MIME, macro and size checks, per-user duplicate hash flag. Reads entire body before limit. Re-parsing raw objects skips normalized headers. No delimiter inference. Large CSV materializes all chunks and concatenation. Search scans every row. File save precedes commit. |
| health-report | api/analysis.py → services/profiling.py | Full frame missingness, duplicates, category collisions, MAD/IQR, skew and kurtosis. First 20 numeric columns for Pearson, identical pairs only up to 60 columns. Fixed weights, undefined metrics can appear as zero. Reprofiling historical versions changes current score. |
| imbalance, fairness | api/analysis.py → services/imbalance.py, fairness.py | Resampling in stratified folds. Fairlearn evaluates a new holdout classifier, not an arbitrary saved experiment. Experiment reference unchecked. Latest responses ignore version. |
| diagnostics | api/diagnostics.py → core/tasks.py → services/job_runner.py, model_diagnostics.py | Polling, SQL jobs, Celery or local executor. Classifier/regressor pipelines, validation ranking, learning curves and conditional SHAP. Baseline DTO drops model selection. Invalid folds can masquerade as zero, duplicate dispatch unguarded, errors include exception text. No time/group mode. |
| optimization, comparison | api/optimization.py → services/optimization.py, comparison.py | Fit subset, preview, transformed CSV plus sidecar, run and steps, active pointer, rollback. Apply bypasses preview. Version key race. Precomputed transformations can leak across new CV splits. Best runs across incompatible versions can be compared. |
| reports, assistant | api/reports.py → services/reports.py, assistant.py | Stored report bytes and metadata or live deterministic response. Optional network adapters. Historical lookups can mix versions. Spreadsheet formula risk and PDF markup interpolation. PDF deliberately summarizes, list flattening truncates. |
| deployment | backend/alembic, Dockerfiles, docker-compose.yml, render.yaml | SQLite dev or PostgreSQL via psycopg. create_all masks migration gaps. Render defaults to ephemeral SQLite/files and broad CORS. Compose example secrets, no scheduler. Docker engine unavailable here. |

## Runtime

Python 3.11 venv, FastAPI 0.119.1, SQLAlchemy 2.0.59, Alembic 1.20.1, pandas 2.2.3, NumPy 1.26.4, SciPy 1.14.1, sklearn 1.5.2, imblearn 0.12.4, Fairlearn 0.11, XGBoost 2.1.4, SHAP 0.46, psycopg 3.2.13. Node 25.6, Next 14.2.15 App Router, React 18, Tailwind 3, Recharts, TypeScript, Vitest, Playwright. See requirements.txt and package-lock.json for constraints. pytest and httpx used for API tests. No second dataframe engine justified before measuring. No evidence of synthetic dashboard series. Absolute marketing promises and zero defaults require correction.

See TEST_RESULTS.md for baseline evidence and FEATURE_MATRIX.md for current scope.
