# DataDoctor AI commercial readiness

Updated release decision and measured evidence are in the [final release report](FINAL_RELEASE_REPORT.md). Earlier counts and deployment notes below are historical.

## Decision

**Ready for a supervised local pilot with synthetic data. Hold external customer onboarding and paid launch.** The tested setup runs locally on Windows with Docker Desktop. It has no required paid inference API. External delivery, customer data governance, capacity and payment operations remain separate gates.

Open [the local demo](http://localhost:3000/demo) to investigate missing customer IDs and duplicate orders or [the app](http://localhost:3000) to register a local account. The optional delivery scenario also demonstrates 45 failing distance checks in the faulty import and none in the corrected one. A new workspace is empty. For setup, recovery and shutdown use the [deployment guide](DEPLOYMENT_GUIDE.md).

## What a pilot can do

| Workflow | What was demonstrated |
|---|---|
| Diagnose an upload | Upload and reopen structured data, profile quality, inspect imbalance and fairness, and review purpose-specific readiness and evidence behind recommendations. |
| Evaluate a change | Compare model metrics, inspect affected fields, preview measured results, explicitly save a transformed version and roll back to the original. Export reports and datasets. |
| Monitor an approved source | Discover restricted data, select a table or recurring file, apply validation rules, run schedules, inspect drift, acknowledge incidents and download an investigation. |
| Review history | Compare two successful metadata snapshots, inspect missingness, distributions, schema, failures, quality and counts, and export JSON. No source restoration is implied. Forecasts require sufficient comparable history. |
| Keep a team informed | Switch workspaces, review incidents, set channel and severity preferences and receive in-app updates. Local SMTP and webhook fixtures exercised delivery and retries. |
| Track outcomes | Inspect experiment dependencies, ingest numeric prediction batches and measure labeled performance. Review executive indicators and user-defined thresholds based on actual measurements. |
| Manage access | Apply trial limits, request monthly or annual terms, review operator decisions, access history and usage, cancel or request account deletion. No real collection or automatic erasure. |

## Evidence

- The [independent recheck](INDEPENDENT_PRODUCT_AUDIT.md) passed 48 backend tests, 9 frontend tests and all 6 Chromium journeys. Container and recovery results below are from the earlier local drill. Type checking passed and lint reported no warnings. The production web build generated 30 pages.
- All eight services reached healthy. The API, scheduler, worker and notification dispatcher share a non-root runtime. The scheduler and two queued profiles recovered after the consumers restarted. A database schema check found no pending differences.
- PostgreSQL, MySQL, MongoDB and local files were exercised using disposable fixtures. SeaweedFS supplied the private S3 API. Anonymous reads, expired links and cross-user access were denied in the tested cases.
- A separate SQL and object restore recovered optimized data and a PDF. A second persistence check restarted the storage services with three datasets and reverified all six referenced objects.
- Single-process shape tests measured 0.724 to 7.286 seconds through the local upload API and peaks of 228.0 to 273.4 MiB. These results cover only three defined shapes. They are insufficient for a service-level commitment.

## Release boundaries

The current setup is one host. The Docker engine had about 3.68 GiB available, below the combined memory limits. Test representative concurrent traffic and keep encrypted off-host backups before hosting others. Provision production origins, TLS, service credentials, operator identities, approved reader accounts, external delivery settings, monitoring and a tested recovery procedure.

The default plan-management path uses operator decisions. Invoice storage is groundwork. No checkout, actual provider settlement or revenue exists. Decide fees and pricing after measuring costs. SQL Server, complete cross-table referential checks, database-only aggregation, automatic physical retention and a full accessibility audit remain open. No external customer email, real payment, production migration or public release was performed.

## Supporting material

- [Feature status](FEATURE_MATRIX.md), [entry audit](GAP_ANALYSIS.md), [test evidence](TEST_RESULTS.md) and [known limitations](KNOWN_LIMITATIONS.md)
- [User guide](USER_GUIDE.md), [connectors](CONNECTOR_GUIDE.md), [operator guide](ADMIN_GUIDE.md) and [API](API.md)
- [Infrastructure and costs](INFRASTRUCTURE_COST_MODEL.md), [production checklist](PRODUCTION_CHECKLIST.md) and [project state](PROJECT_STATE.md)
