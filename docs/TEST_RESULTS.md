# Test evidence

Current results and actual failures are in [the release evidence log](RELEASE_TEST_EVIDENCE.md). Historical counts below refer to earlier revisions.

## Independent audit recheck

On Windows the isolated backend suite passed 48 tests in 187.50 s with one Starlette AnyIO deprecation warning. All 9 frontend tests passed. Lint returned zero warnings, TypeScript passed and the Next.js build generated 30 pages. All 6 Chromium tests passed in 1.6 minutes with the disposable file connector enabled. The final browser run included the new customer and viewer invitation journey. The web build used localhost port 13274 and a disposable API on port 8001. The test monitor used the same isolated SQLite database and synthetic source.

Separate from Playwright regression, the customer walkthrough recorded 30 states across seven widths and nine nonempty downloads. No uncaught failures, document overflow or selected desktop axe violations remained in [the final observations](audit-screenshots/after/observations.json). The [gallery](audit-screenshots/README.md) includes 52 baseline and 210 revised images. Chromium opened all 30 gallery states and verified mobile switching. See [audit matrix](INDEPENDENT_PRODUCT_AUDIT.md) for coverage, limitations and next steps.

## Earlier Docker acceptance

The prior run recorded 43 backend tests, 9 frontend tests, 5 Chromium journeys, 30 production pages and 8 healthy containers. Docker Desktop was offline for the independent recheck. See [private beta checks](#private-beta-regression-and-recovery) and [clean local handoff](#clean-local-handoff). Earlier sections are historical.

## Baseline 27120c3 before implementation

Windows, existing venv and node_modules. No production writes. Pytest temporary SQLite and private files. Playwright used a separate temporary API on loopback 18271, Next production server on 13271, synthetic account and sample_churn_dataset.csv.

| Command | Outcome |
|---|---|
| python -m pytest tests -q --tb=short | 11 passed in 74.82s. Starlette/AnyIO and pytest-asyncio deprecation notices. |
| npm test | 7 passed, 3 files in 13.99s. Vite CJS notice. |
| tsc --noEmit --incremental false | Exit 0 |
| npm run lint | Exit 1, Next asked for ESLint configuration. No lint pass. |
| npm run build | Exit 0, 20 static pages generated |
| npm run test:e2e | 1 Chromium journey passed in 36.1s |
| docker info | Docker Desktop Linux engine pipe absent. Container execution unverified. |

## Implementation evidence

P0 ran 16 backend tests in 65.92s. Subsequent runs included 5 workspace cases, 2 worker and drift tests and 2 subscription cases. A full run with readiness and subscription changes passed 25 tests in 76.94s. Deprecation warnings remain. Frontend had 7 Vitest passes, type check exit 0, lint exit 0 with 15 warnings, Next production build exit 0 and 25 static outputs.

In a private loopback PostgreSQL 19 instance, Alembic upgraded through 0004_subscriptions and alembic check reported no pending operations. A read-only backup of the synthetic pre-upgrade SQLite database migrated to a fresh destination. Copy checked counts, storage keys and constraints. One user, one dataset, two versions, one report, one optimization run, two experiments and two metric rows transferred. A separate earlier rehearsal through 0002 also checked login, versions, report bytes and experiments through the API. A custom pg_dump via scripts/backup-postgres.ps1 and pg_restore into a third empty database returned 1 user, 2 versions, 2 metric rows and 1 report. No object store restore was attempted.

A TestClient exercise against a dedicated PostgreSQL reader confirmed transaction_read_only on and no UPDATE permission, encrypted password storage and redaction, 100 synthetic orders, hourly schedule, added column, minimum rule, cardinality and Wasserstein findings, repeat deduplication, acknowledgment and automatic recovery. The fixture writer restored synthetic values. Verified again after 0004. Worker unit cases cover exclusion, stale results, pause and failed scan retry. No wall-clock weekly soak.

Compose config validated with the root example. The initial engine connection failed. Later component verification is recorded below. Playwright first passed the full upload → model → optimization → report → rollback path and responsive team flow. The connector locator timed out on a wrapped select label, then matched both Next's route announcer and the product alert. Reruns use accessible combobox names and scope the error assertion to main.

## Synthetic upload cost

Run python -m tests.benchmark_upload from backend. Each size starts a new Windows process. Columns are integer ID, amount with 5% missing and a seven-value numeric bucket. Timings are a single parse plus full profile, then a separate in-process FastAPI upload through TestClient with temporary SQLite and private local storage. Process peak includes imports and both operations. The initial Windows process handle measurement failed. Corrected pointer width and disposal, then reran all sizes.

| Rows | CSV bytes | Parse and profile seconds | API seconds | Peak working set MiB | Status |
|---:|---:|---:|---:|---:|---:|
| 1,000 | 9,639 | 0.044 | 0.092 | 206.9 | 201 |
| 10,000 | 106,271 | 0.085 | 0.138 | 209.9 | 201 |
| 100,000 | 1,163,357 | 0.326 | 0.429 | 232.1 | 201 |
| 1,000,000 | 12,633,385 | 3.524 | 3.446 | 437.8 | 201 |

Each run checked row and missing counts. Uploads use all rows. No network, concurrent traffic, wide strings or ML workloads are represented. Configured defaults cap uploads at 25 MiB and five million cells. The ML service has separate limits. Results do not establish a supported production capacity.

## Final regression checks

| Scope | Observed result |
|---|---|
| Backend | 28 passed in 105.31s after Redis client upgrade. One Starlette/AnyIO deprecation warning and pytest-asyncio configuration notice. A preceding run had 27 passes and 1 simulator setup failure. Fixed by testing both denial in test/production and grant in explicit development. |
| Frontend | 9 Vitest cases passed in 4 files, including loading, retry, pricing and recovery errors. TypeScript exit 0. Next lint exit 0 with 14 warnings about hook dependencies and image tags. Production build succeeded with 25 static outputs. Rebuilt with the normal local configuration after QA. |
| Full browser suite | 4 passed in 1.3 minutes. Chromium against the Next production build, API, PostgreSQL 19 and separate monitor process. No skips. |
| Schema | Revision 0005_account_controls upgraded on both PostgreSQL 19 and Dockerized PostgreSQL 16. Alembic check clean on 19. Repeated populated SQLite import through 0005 into a fresh target, retaining counts. |
| Live source | python -m tests.postgres_scenario passed with a dedicated loopback PostgreSQL writer and a separate restricted reader. Confirms access restrictions, drift, deduplication, acknowledgment, recovery, schema change and redaction. |
| Self-host components | Docker Compose project with memory-backed data and cached postgres:16-alpine and redis:7-alpine reached healthy on isolated loopback ports. Native Python API TestClient under production settings verified readiness and Secure plus HttpOnly cookie flags. A real Celery solo worker completed asynchronous profiling and ridge training through Redis, both at 100% progress. Held-out R² exceeded 0.99 on a synthetic linear relation. |
| Dependency check | Redis client 5.3.1 was rejected at worker startup by Kombu. Verified redis-py 6.4.0 package metadata, installed and constrained compatible major. python -m pip check passed. |
| Deployment gaps | At build time, the Docker Desktop disk was on C with about 490 MiB free. No full image builds, MinIO or hosted tests. No live emails or payments. No production writes. |

The browser suite covers registration and repeat login, organizations and workspaces, mobile menu and document width at 375 and 768 px for four routes, subscription usage, trial cap, source discovery, scheduled scan, investigation download, acknowledgment, snapshot comparison, pause, dashboard counts, chronological regression and pending account deletion withdrawal. The main desktop journey also covers the existing analytics, preview, explicit apply, comparison, report and rollback. This is functional browser coverage, not complete visual or accessibility certification.

### Reproduction notes

Use an isolated backend configuration, separate storage and a fresh database. Set NEXT_PUBLIC_API_URL before building, allow the exact frontend origin in CORS_ORIGINS and use the same hostname in PLAYWRIGHT_BASE_URL. Run the monitor process alongside API and Next. Use npm.cmd run test:e2e. Without DD_DEMO_PASSWORD the database-specific browser case is explicitly skipped. The local fixture requires a development alias orders-demo with an approved reader for a synthetic orders table, 100 rows, integer amount between 10 and 14. Use loopback only. Do not supply production credentials.

For the separate source scenario use an expendable local PostgreSQL cluster, PGHOST 127.0.0.1, PGUSER ddtest, PGDATABASE ddqa_source, explicit PGPORT, a dedicated ddqa_reader login and DD_DEMO_PASSWORD. The fixture writer needs schema creation rights. It creates a new randomly named test schema on each invocation. The app metadata goes into a temporary SQLite database. Retire the disposable cluster after the exercise. Never point this harness at a customer database.

### Comparison follow-up

After centralizing matching rules and adding the compatibility regression, all 29 backend tests passed in 115.94 seconds. TypeScript passed again. Three browser journeys passed in 43.0 seconds against the final local production build and a fresh SQLite database. This rerun intentionally excluded the PostgreSQL connector journey, which passed in the earlier four-test PostgreSQL run. The final frontend unit run passed all nine cases and the build produced 25 static outputs with 14 lint warnings.

## Commercialization baseline rerun

29 pytest cases passed in 69.45 s with deprecation warnings. Vitest passed 9 before and after the changes. Next lint reproduced 11 effect and 3 image warnings, then passed with zero warnings. TypeScript passed and Next built 25 pages. All 4 Chromium cases passed in 1.6 minutes against a loopback production web build, development API, isolated PostgreSQL 16, local files and a monitor worker. This includes a restricted 100-row orders table, two scans, a critical rule, plan cap and mobile navigation.

## Infrastructure verification

Docker reported 3,954,401,280 bytes RAM and 12 CPUs. Initial image usage was 493.7 MB. C had about 3.9 GB free, then 3.58 GB with three images at 674.8 MB. Both Compose configurations parsed and BuildKit --check passed for api and web. These are definition checks only. Full image extraction and the second copy of scientific packages during the multi-stage build risk exhausting C. No Docker data was pruned.

MinIO image pulls failed on Docker Hub and Quay. The separate SeaweedFS 3.85 overlay ran with disposable storage, PostgreSQL 16 and Redis 7. tests.storage_scenario passed with a Windows Celery solo worker. Anonymous object GET returned 403. Checked cross-user isolation, expired and valid CSV links, cleanup after an injected write error, zero quota denial, two queued profiles and deletion. The two jobs ran sequentially on one worker. No durability guarantee follows from tmpfs tests.

Before the notification migration, pg_dump/pg_restore into an empty database matched counts for users (6), datasets (2), scans (2), incidents (1) and experiments (3). This verifies SQL only. Migration 0006 upgraded the QA database and Alembic check reported no differences. A scheduler import regression was fixed and the separate PostgreSQL source access, drift, schema, acknowledgment, deduplication and recovery scenario passed.

Notification and monitoring tests passed (3). The test mailbox initially mishandled uppercase SMTP QUIT. Fixed command handling and prevented a disconnect after accepted mail from causing a retry. Local TCP SMTP, a webhook 503 then 204 with the same idempotency key, overnight quiet hours, severity, daily/weekly schedules, trial notice, recovery and failure history are covered. Live outbound delivery was disabled.

Time Machine tests passed with the notification tests (3 cases). Verified authorization, first anomaly, numeric quartiles, failed checks, date range rejection, empty range, configured history cutoff and exclusion of categorical digests. TypeScript and lint passed. The window limits history visibility and comparisons. Archives, reference scans and incident evidence remain in SQL until an operator applies a separately approved erasure policy.

27-page build and a targeted Chromium journey passed with PostgreSQL, a monitor process, S3 and a 375px viewport. Verified inbox read state, preferences, scan pair selection, JSON download and page width.

Smart Prescriptions and optimization tests passed (3 cases) and TypeScript passed. Covered repeated records, missingness, constants, class imbalance, signed confirmation, before/after measurement and reopening the original. Fixed all-constant variance selection and skipped imputation when the training partition has no observed values.

Readiness endpoint test passed for BI, classification, regression, clustering, forecasting and reporting, including missing target, minority support, copied labels, unsorted dates and isolation. TypeScript and lint passed.

Disposable MySQL 8.4.13 on loopback passed tests.mysql_scenario with a 100-row table, 50-row cap, excluded field, missingness drift and writable role rejection. Tests for recurring CSV and Excel drops and monitoring passed (4) with replacement files, exclusions, scope isolation and row count drift. The PostgreSQL integration scenario passed again after the registry change.

MongoDB 8.0.12 was run from a SHA-256 verified Windows archive on loopback. tests.mongo_scenario passed on 100 synthetic documents with 50 sampled, a restricted field projection, missing values and rejection after adding write access. PostgreSQL window integration passed with 40-row increments, 100/60/20/0 remaining, an excluded field and a 3-hour rolling window.

Validation migration 0007 applied to PostgreSQL. Five file and observation cases passed, covering rule tests, persisted revisions, stale writer rejection, constrained checks, drift and recovery. TypeScript and lint passed. Column membership checks are sample-local and cannot prove referential integrity across source tables.

PostgreSQL migration 0008 applied. Binary prediction monitoring endpoint test passed with 40 observations, cross-workspace rejection, duplicate retry, conflicting ID, aligned labels, two populated calibration bins and numeric feature distance. Regression metrics require additional coverage.

Two prediction and forecast tests passed. Forecasts require 24 comparable nonempty scans with regular cadence. Synthetic linear volume was predicted within 0.000001 and beat persistence on the held-out tail. Insufficient, irregular and failed histories were rejected. These are synthetic correctness checks. TypeScript and lint passed.

Migration 0009 applied to PostgreSQL. Three subscription tests and TypeScript passed. Covered annual/monthly changes, a retried grant, conflicting reuse, cancellation and grace, training and monitor enforcement, owner request and withdrawal. Invoice schema is dormant. No transaction, checkout or revenue event was generated.

Operator migration 0010 applied. Four backend platform and subscription tests passed. Unlisted and unverified users were denied. Checked password confirmation, stale decision rejection, role change audit and absence of uploaded file name, contents and customer email. Plan limits remain environment managed.

The public in-memory demo test passed. 180 generated deliveries yielded 45 missing distances in the faulty import and no failures on the corrected import. Five-fold Ridge error increased for the faulty data. SQL dataset count stayed unchanged. TypeScript, lint and PostgreSQL Alembic check passed.

Executive API test passed for real upload measurements, owner scope, absent denominators, threshold comparison and refusal of unknown calculation methods. No revenue or inferred loss is reported.

## Private beta regression and recovery

Windows with synthetic test data, a separate local Docker project and isolated environment variables. Earlier observations above describe intermediate revisions.

| Check | Outcome |
|---|---|
| Backend test suite | 43 passed in 132.99 s. Includes stale job fencing, concurrent execution of the same job, lease recovery, cross-workspace tests, trial cap, storage accounting, a critical data incident after a failed read and the regression batch endpoint. pytest-asyncio and Starlette reported deprecations. |
| Prediction monitoring | Verified 30 aligned regression observations, MAE and RMSE of 2, a prediction distance of 2 and absent scores without labels. Rejected short, oversized and misaligned vectors, target and unknown columns. |
| Frontend checks | 9 Vitest tests passed. TypeScript passed. Lint had zero warnings or errors after the 14 baseline warnings. |
| Native browser integration | Four journeys passed together and the fifth passed in a focused rerun after changing a form selector. Covered sign-in and workspace switching, trial and incidents with PostgreSQL, chronological regression and withdrawal of a deletion request, the synthetic mobile demo and the upload-to-report flow. |
| Database and private object restore | Populated a fresh SQLite schema through 0010 with synthetic data, confirmed optimization and report, then copied to an empty PostgreSQL 16 database. Restored its SQL dump into another empty database and four archived objects into a separate bucket. Verified manifest, authenticated and downloaded the transformed dataset and PDF. No production restore or destructive migration. |
| Windows launcher | Parsed with PowerShell. The validation-only path generated four local secrets in a new private test settings file and Compose accepted the two-file configuration. |
| Build troubleshooting | First pip attempt stalled during dependency download. Two Docker npm attempts hit registry idle timeouts. A separate npm cache populated from the lockfile allowed installation. Remote font loading then failed inside Next during compilation. Bundled the original font families with OFL notices. The Linux wheel cache contained 82 files checked against PyPI digests, including pip. |

### Shape measurements

Run `python -m tests.benchmark_shapes` from backend in the test environment. Each case used a separate process, synthetic CSV data, local private files, SQLite and an in-process HTTP test client. All three returned HTTP 201. Each run checked shape and the missing cell count against the generated input. The two timings are separate paths. Process peak includes imports, generation and the API path.

| Case | Rows × columns | Bytes | Missing cells | Parse and profile (s) | API upload (s) | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| Wide numeric | 2,000 × 150 | 2,066,801 | 24,061 | 5.660 | 7.286 | 228.9 |
| Repeated long text, IDs and regions | 12,000 × 3 | 3,805,779 | 1,200 | 1.067 | 2.823 | 273.4 |
| Mixed numeric, timestamp, categorical and boolean | 30,000 × 6 | 1,343,804 | 10,000 | 0.655 | 0.724 | 228.0 |

These are individual observations on a host also running Docker. The wide case was the slowest despite having fewer rows. Test actual customer shapes and parallel workloads before selecting file limits.

### Container operation

The isolated eight-service Compose project used PostgreSQL 16, Redis 7, SeaweedFS 3.85 with a dedicated persistent volume, a shared non-root Python runtime, prefork Celery with concurrency one, a database-backed monitor scheduler, a notification dispatcher and a Next standalone container. All eight services reported healthy. API readiness returned ready. Alembic applied through 0010_operations and check reported no new operations. Port publishing was restricted to loopback. No production instance was contacted.

In tests.restart_scenario the worker and monitor were stopped before two asynchronous profiles were submitted and one scheduled scan became due. Both jobs were pending and the scan list was empty before restart. Both jobs subsequently completed against private storage, one successful scan appeared and the synthetic schedule was paused. The scheduler required the Docker stop timeout when running as PID 1, so the launcher now uses an init process for both long-running polling services. This drill covers a consumer outage. In-flight loss and simultaneous claims were tested separately by simulating stale records and competing workers.

### Final end-to-end run

All **5 Chromium journeys passed together in 2.7 minutes** on the isolated eight-container stack using a single browser worker, a 240-second per-test limit and DD_FILE_DEMO=1. There were no skips. The mounted CSV fixture contained 100 synthetic orders. Exercised rule template, duplication, bulk disable and activation, export and reimport, critical incident and investigation download, acknowledgment, rescan, comparison, inbox, subscription cap, Time Machine and unavailable forecast. Other journeys covered upload through rollback and report, executive metric, chronological diagnostics, request withdrawal, synthetic demo and organization switching. The mobile menu opened by keyboard, moved focus into the panel, closed with Escape and restored focus at 375px and 768px.

After stopping writers, the QA API archived six SQL-referenced objects. Stopped the API and restarted PostgreSQL, Redis and SeaweedFS. The restarted API verified the same six object checksums and SQL still contained three datasets. The QA stack was then stopped. No named volume was pruned.

The final native Next production build generated 30 pages. The subsequent Vitest run passed 9 tests, lint had zero warnings or errors and the TypeScript check exited successfully.

### Clean local handoff

Created a new ignored root .env.local with random local secrets. Reused the verified API image, rebuilt the standalone web image with localhost origins and ran scripts/start-beta.ps1 -NoBuild in a separate dd-private-beta project. All eight services were healthy. GET /api/v1/ready returned ready and /demo returned HTTP 200. The generated demo returned three observations. SQL had zero users and zero datasets at 0010_operations. The phone demo passed again in Chromium against http://localhost:3000. No development orders alias is present in this clean instance. Keep the settings file with the local instance, separate from version control.
