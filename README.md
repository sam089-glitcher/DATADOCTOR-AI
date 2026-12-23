# DataDoctor AI

**Release candidate** · [Final assessment](docs/FINAL_RELEASE_REPORT.md) · [Current verification](docs/RELEASE_TEST_EVIDENCE.md) · [Setup](docs/DEPLOYMENT_GUIDE.md) · [Operator controls](docs/ADMIN_GUIDE.md) · [Browser evidence](docs/audit-screenshots/release/README.md). The supported pilot uses synthetic data. External hosting and paid launch remain gated.

For the **local private beta**, start with the [independent audit and feature checks](docs/INDEPENDENT_PRODUCT_AUDIT.md), [browser screenshots](docs/audit-screenshots/README.md), [Windows deployment guide](docs/DEPLOYMENT_GUIDE.md), [user guide](docs/USER_GUIDE.md) and [verified feature matrix](docs/FEATURE_MATRIX.md). The dedicated local stack uses PostgreSQL, Redis, private object storage and separate workers.

**Your AI-Powered Data Scientist** — a full-stack dataset quality profiling, class imbalance, fairness auditing, ML bias/variance diagnostics, and reversible optimization platform. See [implementation state](docs/PROJECT_STATE.md) for verified workflows and deployment limits.

## Core Capabilities

1. **Dataset Ingestion & Explorer**: Upload `.csv`, `.xlsx`, and `.json` datasets with MIME/extension checks, macro/executable rejection, encoding detection, SHA-256 duplicate detection, bounded CSV parsing, and paginated search/sort exploration.
2. **Data Profiling & Quality Health Score**: Computes missingness patterns, completely empty columns, duplicate rows & composite combinations, IQR / Z-score / MAD robust outliers, mixed-type and label inconsistencies, skewness, correlation matrices, and a transparent 5-factor weighted Health Score (`0–100`).
3. **Class Imbalance Engine**: Supports binary and multiclass targets, detects rare classes, and benchmarks `class_weight`, `RandomOverSampler`, `RandomUnderSampler`, `SMOTE`, `SMOTENC`, and `ADASYN` strictly inside stratified CV training folds.
4. **Statistical & Fairlearn Bias Engine**: Separates dataset-level Representation, Sampling (with external-population caveats), Label, and Measurement biases from Fairlearn model-level metrics (`demographic_parity_difference`, `demographic_parity_ratio`, `equalized_odds_difference`, TPR/FPR differences, per-group selection rates).
5. **ML Bias & Variance Diagnostics**: Trains real Classification (`LogisticRegression`, `DecisionTree`, `RandomForest`, `GradientBoosting`, `XGBoost`) and Regression (`LinearRegression`, `Ridge`, `Lasso`, `DecisionTreeRegressor`, `RandomForestRegressor`, `GradientBoostingRegressor`) models with train/val/test splits, K-fold CV, learning curves, confusion matrices, SHAP/feature importances, and multi-signal bias/variance diagnosis.
6. **Automatic Optimization Studio**: Preview and apply scikit-learn / imbalanced-learn pipelines fitted strictly on training partitions, preserve immutable original datasets (`v0`), track transformation history, and support rollback.
7. **Before & After Comparison + AI Assistant + Reports**: Side-by-side quality/model/fairness diffs with explicit trade-off warnings, grounded local deterministic recommendations, and downloadable PDF, XLSX, CSV, and JSON reports.

8. **Live quality monitoring** uses approved PostgreSQL readers, scheduled metadata snapshots, thresholds, seven rule types, incident acknowledgment and evidence reports.
9. **Organization controls** support role-based workspaces, usage limits, a 14-day trial and operator-managed monthly or annual access.

## Architecture & Stack

- **Frontend**: Next.js 14 (App Router), TypeScript, Tailwind CSS, Recharts, Lucide Icons, React Hook Form + Zod
- **Backend**: Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic
- **Data Science / ML**: Pandas, NumPy, SciPy, Scikit-learn, XGBoost, imbalanced-learn, Fairlearn, SHAP
- **Infrastructure**: PostgreSQL, Redis + Celery (with local SQLite + ThreadPool fallback for zero-dependency dev), Private Local / S3 Storage, Docker Compose
- **Testing**: Pytest, Vitest, Playwright

## Quick Start (Local Development — Windows PowerShell)

### 1) Backend API
```powershell
cd d:\datadoctor-ai\backend
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
API interactive docs: `http://localhost:8000/docs`

### 2) Frontend Web App
```powershell
cd d:\datadoctor-ai\frontend
if (-not (Test-Path .env.local)) { Copy-Item .env.example .env.local }
npm install
npm run dev
```
Web application: `http://localhost:3000`

### 3) Optional Full-Stack Docker (PostgreSQL + Redis + Celery + MinIO S3 + API + Web)
```bash
test -e .env || cp .env.example .env
# Replace the example secrets first
docker compose up --build
```

The commands above assume a fresh deployment. For existing data, PostgreSQL migration, the monitoring worker and backups, read [deployment](docs/DEPLOYMENT.md) first. Restart the API and the worker together after configuration changes.

## Running Tests

### Backend (Pytest)
```powershell
cd d:\datadoctor-ai\backend
.\.venv\Scripts\python.exe -m pytest -v tests
```

### Frontend Unit Tests (Vitest)
```powershell
cd d:\datadoctor-ai\frontend
npm test
```

### End-to-End Tests (Playwright)
```powershell
cd d:\datadoctor-ai\frontend
npx playwright test
```

## Documentation
- [Technical Architecture](docs/ARCHITECTURE.md)
- [API Reference](docs/API.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
