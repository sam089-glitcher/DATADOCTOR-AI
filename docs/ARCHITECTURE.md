# DataDoctor AI — Technical Architecture

The release keeps the existing service boundaries. Next requests the versioned API. FastAPI validates identity, workspace and roles. Organization usage is read under the subscription lock for metered writes. Persisted jobs recheck membership before committing. S3 cleanup intents commit with SQL removal and the notification process retries deletions. The monitor has separate leases. The web service never runs a scheduler. See [decisions](RELEASE_DECISIONS.md).

## System Overview

```
Next.js Frontend (App Router, Port 3000)
   │  HttpOnly session or API Bearer + REST JSON / Multipart / Blob Downloads
   ▼
FastAPI Backend (Port 8000)
   ├── Auth & Security Layer (bcrypt + JWT, rate limiter, workspace membership and organization plans)
   ├── Ingestion & Storage Layer (CSV/XLSX/JSON validation, Private Local or S3/MinIO)
   ├── Analytics & ML Engines
   │     ├── profiling.py (Missingness, Duplicates, IQR/Z/MAD Outliers, Health Score)
   │     ├── imbalance.py (Binary/Multiclass + Inside-CV Resampling Benchmarks)
   │     ├── fairness.py (Representation/Sampling/Label/Measurement + Fairlearn)
   │     ├── model_diagnostics.py (Train/Val/Test, CV, Learning Curves, SHAP, Bias/Var)
   │     ├── optimization.py (Train-split-fitted Pipelines, Versioning, Rollback)
   │     ├── comparison.py (Original vs Optimized, Baseline vs Tuned, Trade-offs)
   │     ├── assistant.py (Deterministic explanations from local results)
   │     └── reports.py (PDF via ReportLab, XLSX, CSV, JSON)
   └── Persistence & Background Queue
         ├── SQLAlchemy ORM + Alembic Migrations (PostgreSQL or SQLite)
         └── Celery Worker + Redis (or ThreadPoolExecutor fallback in local dev)
```

## Database Schema

The original 11 entities remain. Workspace access now follows dataset_scopes. See [the persistent model](DATABASE_SCHEMA.md) for the additional tables.
- `users`
- `datasets`
- `dataset_versions`
- `analysis_jobs`
- `analysis_results`
- `optimization_runs`
- `transformation_records`
- `model_experiments`
- `model_metrics`
- `fairness_results`
- `reports`

## Data Leakage & Security Safeguards

1. **Immutable Raw Data**: Uploaded raw bytes are stored under `raw/{user_id}/{dataset_id}/...` (`v0`, `is_original=True`) and are never modified. Optimization outputs write to `versions/{user_id}/{dataset_id}/v{n}.csv`.
2. **Preparation split** Supervised/fitted transformers (`SimpleImputer`, `Winsorization`, `StandardScaler`, `MinMaxScaler`, `RobustScaler`, `SelectKBest`, `PCA`) fit strictly on the 80% training partition (`random_state=42`).
3. **Training-Fold-Only Resampling**: `SMOTE`, `SMOTENC`, `ADASYN`, `RandomOverSampler`, and `RandomUnderSampler` execute strictly inside `imblearn.pipeline.Pipeline` training folds during cross-validation and model fitting—never on validation, test, or exported datasets.
4. **Macro & Payload Guardrails**: Rejects `.xlsm`, `vbaProject.bin`, null bytes, and executable headers (`MZ`, `\x7fELF`, `#!`).
5. **Default score when all checks apply**
   `HealthScore = 0.35*Completeness + 0.20*Uniqueness + 0.20*Consistency + 0.15*OutlierStability + 0.10*StructuralReadiness`

## Boundaries and data flow

The API owns authorization, billing checks and history. A browser carries a signed HttpOnly cookie and a tab-specific workspace header. Login sessions must also exist in SQL. A membership is checked before resolving datasets, jobs, experiments, downloads or sources. Owners can remove members. Administrators can invite engineers, analysts and viewers. Engineers can upload, transform and configure monitoring. Analysts may run analyses and acknowledge incidents. Viewers have read access. Organization quotas are checked on the server. API workers recheck role and plan before training. UI visibility alone conveys no authority.

Uploads retain original bytes, a version record, a profile and a scope. Spreadsheet exports escape formulas. New versions require an actor-bound, expiring preview receipt. The preparation partition is independent of any future split. An exported, previously fitted version can leak information into an unrelated evaluation. Use raw rows and fold-fitted pipelines for new experiments. Group splits keep keys together. Chronological splits require ISO dates, keep equal timestamps together and evaluate later dates. Both exclude the key from training. Tuning refits search inside evaluation folds. Learning curves measure the base pipeline. No generalization guarantee follows from a score.

The monitoring worker polls SQL every five seconds when idle. It locks an available source, claims a due monitor with a three-minute lease and commits before opening the remote read transaction. Only the current claim can publish results. One initial attempt and up to two retries use one- and two-minute waits. The next normal interval starts after completion. A pause invalidates a claim without terminating a statement already in progress. Query timeouts bound individual statements. Fixed references use the first successful scan. Rolling references use the most recent successful scan, even if it contained findings. Recurring findings update one open incident per monitor. A clean scan resolves it. History retains per-scan evidence.

A sample quality score measures filled-cell fraction times distinct-row fraction times 100. The upload score uses separate normalized component weights. Never compare those two scales as identical measures. Numerical drift uses Wasserstein distance on 101 empirical quantiles divided by reference IQR, with a fallback of max(abs(median), 1). Categorical distance uses base-2 Jensen–Shannon distance on at most 50 keyed categories. Both require 30 observations per column on both sides. These are thresholded effect sizes. No hypothesis test, prediction drift or concept drift is inferred. The detailed incident report distinguishes observed changes, hypotheses and next checks, with a previous clean scan when available.
