# DataDoctor AI — REST API Reference (`/api/v1`)

See [current auth, workspace and monitoring contracts](API_DOCUMENTATION.md). Browser authentication uses a session cookie. Programmatic clients can send a bearer token. Full interactive OpenAPI documentation is available at `/docs` when running the API server.

## Authentication & Settings
- `POST /api/v1/auth/register` — Register user account (`email`, `full_name`, `password`) -> returns JWT + user profile.
- `POST /api/v1/auth/login` — Authenticate (`email`, `password`) -> returns JWT + user profile.
- `GET /api/v1/auth/me` — Current authenticated user profile.
- `PATCH /api/v1/settings/retention` — Update retention policy (`retention_days`: 1–3650).

## Datasets
- `POST /api/v1/datasets/upload` — Multipart upload (`file`, optional `name`, `target_column`, `sensitive_column`, `task_type`). Validates format/MIME/macros, detects duplicate SHA-256 hash, infers schema, creates `v0`, runs initial profile.
- `GET /api/v1/datasets` — List datasets owned by authenticated user.
- `GET /api/v1/datasets/{id}` — Dataset metadata, schema, and version history.
- `PATCH /api/v1/datasets/{id}` — Update default target/sensitive/task configuration.
- `GET /api/v1/datasets/{id}/preview` — Paginated row preview (`page`, `page_size`, `version_id`, `search`, `sort_by`, `sort_dir`).
- `GET /api/v1/datasets/{id}/download` — Authorized download (`version_id`, `export_format`: `csv|xlsx|json`).
- `DELETE /api/v1/datasets/{id}` — Delete dataset, versions, experiments, reports, and stored private objects.

## Profiling, Quality, Imbalance & Fairness
- `POST /api/v1/datasets/{id}/profile` — Compute dataset profile (`run_async` optional).
- `GET /api/v1/datasets/{id}/profile` — Retrieve latest dataset profile.
- `POST /api/v1/datasets/{id}/quality-analysis` — Deep quality breakdown & weighted Health Score.
- `POST /api/v1/datasets/{id}/imbalance-analysis` — Target class frequencies, ratio, severity, and optional inside-CV resampling comparison.
- `POST /api/v1/datasets/{id}/fairness-analysis` — Representation, sampling, label, measurement bias + Fairlearn model metrics (`DPD`, `DPR`, `EOD`, `TPR/FPR diff`).

## ML Diagnostics & Models
- `POST /api/v1/datasets/{id}/train-baseline` — Dispatch baseline training suite (returns `job_id`).
- `GET /api/v1/datasets/{id}/diagnostics` — Retrieve persisted diagnostics & experiments.
- `POST /api/v1/datasets/{id}/models/train` — Train selected models with optional imbalance handler & hyperparameter search.
- `GET /api/v1/datasets/{id}/models` — List all trained experiments for a dataset.
- `GET /api/v1/models/{model_id}/metrics` — Detailed metrics, learning curve, confusion matrix, and feature importance/SHAP.

## Optimization, Comparison, AI Assistant & Reports
- `GET /api/v1/datasets/{id}/optimization/recommendations` — Suggested pipeline steps.
- `POST /api/v1/datasets/{id}/optimization/preview` — Dry-run optimization preview.
- `POST /api/v1/datasets/{id}/optimization/apply` — Execute pipeline and create immutable `DatasetVersion`.
- `GET /api/v1/datasets/{id}/optimization/history` — List versions, runs, and transformation records.
- `POST /api/v1/datasets/{id}/optimization/rollback` — Roll back active dataset version.
- `GET /api/v1/datasets/{id}/comparison` — Before/after dataset, model, and fairness comparison with trade-offs.
- `POST /api/v1/datasets/{id}/assistant/explain` — Grounded structured explanation & Q&A.
- `POST /api/v1/datasets/{id}/reports` — Generate report (`profiling|quality|imbalance|fairness|diagnostics|optimization|comparison` in `pdf|csv|xlsx|json`).
- `GET /api/v1/datasets/{id}/reports` — List reports for dataset.
- `GET /api/v1/reports/{report_id}/download` — Authorized report download.

## Background Jobs
- `GET /api/v1/jobs` — List user's recent background jobs.
- `GET /api/v1/jobs/{job_id}` — Full job payload.
- `GET /api/v1/jobs/{job_id}/status` — Lightweight status & progress percentage.
- `GET /api/v1/jobs/{job_id}/events` — Server-Sent Events progress stream (`text/event-stream`).

## Prediction monitoring

POST /api/v1/models/{experiment_id}/predictions with a session bearer token from login and X-Workspace-Id. Owner, administrator or data engineer with training access only. Supply a unique batch identifier of 1–64 letters, digits, underscores or hyphens, predictions (30–1,000 finite numbers), optional aligned labels and up to 12 aligned numeric features keyed by input column. For binary classification use probability of the second class and encode labels as 0/1. Regression uses numeric predictions and numeric labels. Multiclass probability vectors and retroactive labels are unsupported. The 500-batch experiment limit and the configured per-IP request limiter apply. Identical retries return duplicate=true. Changed content under the same ID returns 409.

GET on the same path lists the latest 50 summaries with approximate Wasserstein distances based on 21 quantiles relative to the first batch. Each distance is in the original field units. Binary metrics include accuracy at 0.5, Brier loss and five calibration bins with empty bins omitted. Regression uses MAE and RMSE. Label provenance and representativeness remain the caller's responsibility. Distribution changes alone cannot establish degradation.
