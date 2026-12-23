# Private beta feature matrix

## Freeze verification

VERIFIED means exercised within the named test scope. Lower sections include historical infrastructure evidence. Priorities and gaps are tracked in [release blockers](RELEASE_BLOCKERS.md).

| Capability | Status | Evidence or boundary |
|---|---|---|
| Registration, cookie session, recovery and workspace selection | VERIFIED | Local API account and CSRF tests plus Chromium |
| Role change, invitation, access revocation and download isolation | VERIFIED | Four role cases, live viewer to analyst, stale membership checks |
| Enterprise identity and MFA | MISSING | Separate identity review required |
| Upload, profile, score, version selection, preview, comparisons and rollback | VERIFIED | Ingestion, guardrails, optimization, E2E and reference tests |
| ML preprocessing, diagnostics, imbalance, fairness, temporal and group splits | VERIFIED | Controlled ML and partition cases only |
| Readiness and predictions | VERIFIED | Purpose-specific and observed prediction tests. No live business outcome claim |
| Smart Prescriptions, Data Autopsy and Time Machine | VERIFIED | Synthetic reference calculations, incident and comparison downloads |
| One-step forecast | VERIFIED | Known series, baseline and insufficient-history tests |
| Local assistant and exports | VERIFIED | Report tests and browser PDF, XLSX, CSV and JSON |
| Optional external narration | IMPLEMENTED BUT UNVERIFIED | Disabled in this run |
| File connector, scheduling, alert and acknowledgment | VERIFIED | Chromium, local fixture and restart scenario |
| PostgreSQL, MySQL, MongoDB | VERIFIED | Local PostgreSQL incident, recovery, schema and windows. MySQL and MongoDB bounded reads, restricted fields and writable-account rejection. Full scheduled lifecycle for the latter two remains unverified |
| Universal incremental scans and arbitrary column selection | PARTIAL | Connector-specific bounds and source allowlists |
| SQL Server and separate project hierarchy | INTENTIONALLY DEFERRED | Workspace is the current isolation boundary |
| Notification retry, preferences, local mail and webhook | VERIFIED | Loopback mailbox, failed webhook then recovery |
| Real relay and external receivers | EXTERNALLY BLOCKED | No approved destination |
| Trial, term, grace, cancellation, access requests, caps, usage | VERIFIED | Local subscription tests and Chromium. Manual grants only |
| Payment collection, settlement and refunds | INTENTIONALLY DEFERRED | No financial provider connected |
| Deletion and configurable report expiry | VERIFIED | Rollback, simulated outage, retry, expiry and original preservation |
| Organization and account erasure | PARTIAL | Reversible intake. Final erasure requires review |
| Operator dashboard | VERIFIED | Verified operator and ordinary user denial |
| Docker, PostgreSQL, S3-compatible storage, broker and consumers | VERIFIED | Separate eight-service run, restart and restore copy |
| Host failover and distributed monitoring | MISSING | Single-host profile |
| Keyboard, themes and mobile access | PARTIAL | Selected Chromium workflows, seven widths and desktop axe. Human checks outstanding |
| Hosted rollout and rollback | IMPLEMENTED BUT UNVERIFIED | Profiles rendered. No deployment |

## Historical product matrix

The [independent audit matrix](INDEPENDENT_PRODUCT_AUDIT.md#verification-matrix) covers the latest recheck, onboarding and the order incident demo. The table below includes earlier infrastructure evidence. A verified entry means that the stated path was exercised with synthetic data. See [test evidence](TEST_RESULTS.md) for scope and exceptions. [Entry audit](GAP_ANALYSIS.md) documents the starting gaps.

| Capability | Classification | Evidence or boundary |
|---|---|---|
| Registration, login, sign-out, settings, invitations, roles and workspace selection | Implemented and verified | Account, isolation and workspace tests, Chromium switching and re-login |
| Verification, reset and account deletion requests | Implemented and verified | Local test delivery, submit and withdraw in browser |
| Production identity assurance and completed erasure | Partially implemented | No MFA, privileged erasure runbook needs approval |
| CSV, XLSX, JSON, encoding, pagination, reopening, profiling and scoring | Implemented and verified | Ingestion and guardrails suites, shape benchmarks |
| Imbalance, protected group comparisons and fairness | Implemented and verified | Synthetic subgroup cases only |
| Confirmed optimization, new versions, original preservation, rollback, PCA, comparisons | Implemented and verified | Optimization, guardrail, prescription and browser checks |
| Local assistant and four report formats | Implemented and verified | Report and assistant tests, restored PDF |
| Optional external narration and job event streaming | Implemented but unverified | Polling tested. No external AI needed |
| PostgreSQL schema upgrade, SQLite copy, SQL and private object recovery | Implemented and verified | Migration 0010 and separate restore destinations |
| Private S3, worker reads, access checks, link expiry, quotas, interrupted writes and deletion | Implemented and verified | SeaweedFS storage scenario. Legacy sizes can be unknown |
| MinIO image path | Blocked | Registry refused access in this environment |
| Compose images, dependency ordering, probes and resource limits | Implemented and verified | Eight healthy services, Alembic schema check, restart drill |
| Broker-backed jobs, retry fencing and scheduler leases | Implemented and verified | Storage and recovery scenarios, duplicate worker test |
| Fault tolerance under host loss, capacity limits, continuous recovery | Partially implemented | Single host, bounded retries and manual recovery |
| In-app notifications, history, filters, UTC quiet hours, preferences, retries, deduplication and diagnostics | Implemented and verified | Test mailbox, local webhook with 503 then success, inbox browser flow |
| Critical, scan failure and recovery alerts, daily and weekly reports, expiry reminders | Implemented and verified | Synthetic events and controlled summary clock |
| External SMTP and HTTPS destinations | Implemented but unverified | No real outbound messages |
| Data Time Machine, date range, two scans, change markers, first observed anomaly and JSON export | Implemented and verified | Observation tests and mobile browser. Compares counts, schema, quality, nulls, quartiles and checks |
| Historical retention | Partially implemented | Configurable access window. No automatic physical purge |
| Smart Prescriptions for profile issues, evidence, cautions and measured preview | Implemented and verified | Prescription tests and signed version creation |
| Universal automated remediation | Partially implemented | Some issues require domain review. No source writes |
| BI, classification, regression, clustering, time-series and general reporting readiness | Implemented and verified | Six purposes, missing information, target leakage, imbalance and timestamp ordering |
| PostgreSQL discovery, manual and scheduled scans, drift, incidents, acknowledgment, recovery, Data Autopsy | Implemented and verified | PostgreSQL scenario, worker and browser tests |
| MySQL, MongoDB and recurring CSV and XLSX | Implemented and verified | Separate read-only fixtures and replacement files |
| Aggregate-only processing and connection history | Partially implemented | Scan history and current health stored. Bounded samples still enter the worker. No database-only aggregation or full connection event log |
| Exclusions and PostgreSQL incremental and rolling windows | Implemented and verified | Keyset batches, three-hour filter and excluded columns |
| Incremental processing across all engines, hard scan cancellation and private relay | Missing | Non-PostgreSQL readers use bounded snapshots |
| Microsoft SQL Server | Blocked | No suitable isolated instance and current driver available for validation |
| Sixteen constrained validation checks, severity, limits, dates, conditions, composite keys, sample membership, freshness, volume and mean | Implemented and verified | Observation and file suites, single rule browser path |
| Templates, duplicate, bulk toggle, import, export, revision history and test editor | Implemented and verified | Chromium rule round trip, API dry run, revision history and stale write rejection |
| Cross-table referential integrity | Missing | Sample-local membership cannot prove this property |
| Experiment history, configuration, dataset dependencies, model comparisons, grouped and chronological splits | Implemented and verified | Diagnostics, partition and comparison tests |
| Post-selection independence and estimator explanations | Partially implemented | Prepared input and tuning caveats, fallback feature importance |
| Authenticated prediction ingestion, retry handling, numeric feature and prediction drift, binary labels and calibration | Implemented and verified | Two-window synthetic API scenario |
| Regression batch performance | Implemented and verified | MAE, RMSE, missing ground truth and input boundary tests |
| Next-scan forecasts for volume, quality, missingness, duplicates and anomalies | Implemented and verified | Minimum history, cadence gate, backtest and baseline checks. No real-world accuracy claim |
| Trial, monthly and annual terms, usage, plan limits, change requests, operator decisions, history, cancellation, grace and idempotency | Implemented and verified | Subscription and platform suites, browser trial limit |
| Development provider simulation and invoice schema | Partially implemented | Manual development grants. No settlement or issued invoice |
| Automatic collection and paid renewals | Missing | Intentionally inactive |
| Restricted operator console, organizations, plan state, deletion intake, usage and audited decisions | Implemented and verified | API authorization and redaction tests |
| System status, error reporting, flags, compute and plan administration | Partially implemented | Process counters, job counts and environment configuration. No centralized observability or live flag editor |
| Responsive navigation, theme controls and onboarding | Implemented and verified | Selected desktop, tablet and phone workflows in Chromium |
| Full accessibility and visual audit | Partially implemented | Selected labels, focus paths and overflow checks. No conformance claim |
| Synthetic demo profiling, drift, investigation, time comparison, prescriptions, rule failure and ML | Implemented and verified | Computed in memory. Faulty and corrected samples tested |
| Executive overview, trends, incidents, resolution, recurrence, coverage, validation rates, threshold metrics and period export | Implemented and verified | Executive API tests and browser metric path. No invented financial impact |
| Public service, production secrets and operational acceptance | Blocked | Separate environment, approval and release checks required |

## Historical record before this pass

# Feature matrix

Baseline status refers to synthetic checks in TEST_RESULTS.md. Rows with limited coverage do not certify every edge case.

| Feature | Status | Source and evidence |
|---|---|---|
| Registration, login, profile read, retention default, user isolation and deletion | Working and verified | backend/app/api/auth.py, datasets.py, tests/test_auth_and_isolation.py |
| CSV, Excel, JSON ingestion, duplicate flag, pagination and profile | Working and verified | services/loader.py, profiling.py, tests/test_ingestion_and_profiling.py |
| Mixed delimiters, large files, configurable scoring | Partially implemented | loader.py and profiling.py audit |
| Imbalance and fairness | Working and verified | tests/test_imbalance_and_fairness.py, synthetic binary/multiclass and group audits |
| Classification, regression, job polling and experiment metrics | Working and verified | tests/test_ml_diagnostics.py and frontend/e2e/workflow.spec.ts |
| SHAP on every estimator, tuned CV independence, temporal/group splits | Partially implemented | services/model_diagnostics.py |
| Optimization, version history, rollback, PCA and comparison | Working and verified | tests/test_optimization_and_leakage.py and test_comparison_reports_assistant.py |
| Historical isolation, forced preview | Broken | services/job_runner.py, api/reports.py, api/optimization.py |
| Assistant, report generation and download in four formats | Working and verified | tests/test_comparison_reports_assistant.py. Summary only for PDF. |
| Landing, dashboard, explorer and onboarding | Working and verified | frontend/e2e/workflow.spec.ts, src/app/__tests__/landing.test.tsx |
| Settings UI, SSE, optional external narration | Implemented but unverified | settings/page.tsx, api/jobs.py, services/assistant.py |
| Marketing guarantees | Placeholder | frontend/src/app/page.tsx. No measured universal guarantee. |
| PostgreSQL driver, Alembic | Implemented but unverified | backend/alembic, core/database.py |
| Compose, Redis/Celery and MinIO integration | Blocked by external dependency | Docker daemon unavailable |
| Organization membership, sessions, invitations, recovery, deletion workflow | Missing | baseline models/entities.py |
| Live connectors, monitoring, drift, rules, incidents, autopsy, notifications | Missing | baseline api/router.py |
| Subscription, billing, BI, forecasting, readiness, prediction monitoring | Missing | baseline api/router.py |

## Current implementation after local work

These entries supersede the baseline classification for the named workflows. Verification covers the exercised path. Wider features remain open where noted.

| Feature | Status | Source and evidence |
|---|---|---|
| CSV separators and UTF-16, score evidence, receipt enforcement, historical score and spreadsheet protection | Working and verified | services/loader.py, profiling.py, exports.py and preview.py, tests/test_guardrails.py |
| Classification and regression, group and chronological holdout with pipeline CV | Working and verified | services/partitions.py, tests/test_partitions.py and test_ml_diagnostics.py, chronological browser flow |
| Independent evaluation of already-prepared versions and universal SHAP | Partially implemented | diagnostics/page.tsx warning, base-pipeline learning curves and fallback feature importances |
| Session logout, workspaces, invitations, five membership roles, team switching | Working and verified | tests/test_workspaces.py and e2e/organization.spec.ts |
| Verification, recovery and manual account deletion intake | Partially implemented | tests/test_accounts.py with test mailbox, component tests, browser submission and withdrawal. No production SMTP or automated erasure |
| SQL migrations and legacy import to empty PostgreSQL | Working and verified | app/migrate_sqlite.py, empty PostgreSQL 16 and 19 upgrades, populated synthetic legacy copy in TEST_RESULTS |
| Read-only PostgreSQL discovery and bounded scans | Working and verified | services/postgres_source.py, tests/postgres_scenario.py, browser connector test |
| Persistent scheduling, historical scan comparison, failure and recovery | Partially implemented | monitor_worker.py, api/monitoring.py, tests/test_observations.py, e2e/organization.spec.ts |
| Incremental scans, hard cancellation, private relay agent, other engines | Missing | Only approved direct PostgreSQL endpoints and bounded statements |
| Schema and sample drift, fixed and rolling references | Partially implemented | observations.py, tests/test_observations.py and postgres_scenario.py exercise fixed references. No correlation or prediction drift |
| Seven rule types, incident acknowledgment, investigation report, deduplication | Working and verified | api/monitoring.py, monitoring/page.tsx, dedicated scenario and browser tests |
| Arbitrary snapshot selection over all history, rule editing and reusable contracts | Partially implemented | Compare two successful scans among latest 30. Rules saved at creation |
| Terms, trial, quotas, access history, administrator grants, usage page | Working and verified | billing_admin.py, services/plans.py, tests/test_subscriptions.py and trial UI/browser enforcement |
| Automated payment collection, receipts and renewals | Missing | Intentionally operator-managed initial release |
| Overview, onboarding, pricing and responsive navigation | Working and verified | dashboard/page.tsx, PlanList.tsx, frontend/e2e and Vitest |
| Accessibility certification, comprehensive responsive audit, dark theme and global command palette | Partially implemented | Focusable controls and four routes checked for overflow. No AA attestation |
| Live incident state and recovery on monitoring page | Working and verified | Monitoring route, worker and recovery scenario |
| External notification delivery, quiet hours, summaries, BI, forecasts, purpose-specific readiness, model monitoring | Missing | No public claims or navigation |
| Private S3, MinIO, complete Compose, reverse proxy and live Vercel | Blocked by external dependency | Docker image space and production credentials. No live deployment |
| PostgreSQL and Redis containers with a native Celery worker | Working and verified | Isolated Compose subset and async profile and ridge jobs in TEST_RESULTS.md |
| Structured incident investigation and pairwise snapshot comparison | Working and verified | tests/test_observations.py and e2e/organization.spec.ts, authenticated JSON and successful scans from the same monitor |
