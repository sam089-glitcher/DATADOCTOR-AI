# DataDoctor AI — Technical Architecture

## System Overview

```
Next.js Frontend (App Router, Port 3000)
   │  JWT Bearer Auth + REST JSON / Multipart / Blob Downloads
   ▼
FastAPI Backend (Port 8000)
   ├── Auth & Security Layer (bcrypt + JWT, rate limiter, user ownership isolation)
   ├── Ingestion & Storage Layer (CSV/XLSX/JSON validation, Private Local or S3/MinIO)
   ├── Analytics & ML Engines
   │     ├── profiling.py (Missingness, Duplicates, IQR/Z/MAD Outliers, Health Score)
   │     ├── imbalance.py (Binary/Multiclass + Inside-CV Resampling Benchmarks)
   │     ├── fairness.py (Representation/Sampling/Label/Measurement + Fairlearn)
   │     ├── model_diagnostics.py (Train/Val/Test, CV, Learning Curves, SHAP, Bias/Var)
   │     ├── optimization.py (Train-split-fitted Pipelines, Versioning, Rollback)
   │     ├── comparison.py (Original vs Optimized, Baseline vs Tuned, Trade-offs)
   │     ├── assistant.py (Deterministic Grounded Explanations + Optional LLM Adapter)
   │     └── reports.py (PDF via ReportLab, XLSX, CSV, JSON)
   └── Persistence & Background Queue
         ├── SQLAlchemy ORM + Alembic Migrations (PostgreSQL or SQLite)
         └── Celery Worker + Redis (or ThreadPoolExecutor fallback in local dev)
```

## Database Schema

All user-owned data is persisted with strict `user_id` isolation across 11 normalized entities:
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
2. **Train-Only Fitting**: Supervised/fitted transformers (`SimpleImputer`, `Winsorization`, `StandardScaler`, `MinMaxScaler`, `RobustScaler`, `SelectKBest`, `PCA`) fit strictly on the 80% training partition (`random_state=42`).
3. **Training-Fold-Only Resampling**: `SMOTE`, `SMOTENC`, `ADASYN`, `RandomOverSampler`, and `RandomUnderSampler` execute strictly inside `imblearn.pipeline.Pipeline` training folds during cross-validation and model fitting—never on validation, test, or exported datasets.
4. **Macro & Payload Guardrails**: Rejects `.xlsm`, `vbaProject.bin`, null bytes, and executable headers (`MZ`, `\x7fELF`, `#!`).
5. **Health Score Formula**:
   `HealthScore = 0.35*Completeness + 0.20*Uniqueness + 0.20*Consistency + 0.15*OutlierStability + 0.10*StructuralReadiness`
