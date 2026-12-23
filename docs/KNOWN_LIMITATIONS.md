# Known limitations for the private beta

See [remaining release gates](RELEASE_BLOCKERS.md). Automatic report expiry is opt-in. Organization deletion is reversible intake. The offline maintenance command covers only explicitly reviewed, eligible records. Physical erasure across all copies remains incomplete. A cancelled running task can consume CPU until it returns or hits its limit.

## Access and operations

- Use a dedicated development instance and synthetic data. Production tenant access needs a separate environment with TLS, secured secrets, verified outbound identities, request limits, operator controls, logging and tested backups.
- This is a single-host deployment. A process that stays alive while unhealthy needs monitoring and intervention. Restart policies do not provide database or object replication. A cache, queue and database on the same host share a failure domain.
- Delivery is retryable. A crash after an external service accepts a message can duplicate delivery. Deduplicate webhooks with the supplied event key. Preferences and summaries use UTC. Real external destinations were not contacted.
- The operator view uses process-local error totals and job counters. It does not measure infrastructure spend or exact CPU time. Configuration changes require trusted environment access. MFA, a centralized immutable audit sink and a full role-by-route review remain open.
- Approval of a plan change starts a new term immediately. No live provider, automatic collections, proration, tax handling, paid receipts, reconciliation or revenue reporting. Expiry restricts access without deleting data. Account deletion is an intake and review workflow.
- History limits restrict available comparisons. Incident evidence, reference scans, SQL records and backups may outlive the display window. Agree on erasure and retention with operators before real ingestion. Legacy derived versions may have unknown size. Quotas do not measure database, backup, replication or filesystem overhead.

## Analytical boundaries

- Scheduled scans sample bounded observations. A scan can miss uncommon values or changes outside the window. File drops are re-read, and monitored files are not archived. A Time Machine comparison cannot reconstruct rows. A first visible anomaly is bounded by the available evidence. An incident is an investigation lead, without proven causality.
- Only approved PostgreSQL sources support rolling and incremental windows. Append-only key progression misses late edits and deletes. No SQL Server integration, arbitrary query interface, relay agent or cross-database join. Sample-local membership and uniqueness are insufficient to certify referential integrity. See [connector limits](CONNECTOR_GUIDE.md).
- Readiness is purpose-specific. Prescriptions may overlap. Affected counts cannot be summed as unique affected records. Imputation, removal, encoding or scaling may discard information. Review measured previews before saving a version. Some actions need domain knowledge.
- Diagnostics on already-transformed data can inherit upstream leakage. Use a genuinely unseen evaluation set. Explanations depend on estimator support. Prediction drift is an approximate quantile distance relative to the first batch. Only aligned labels permit error measurement. Distribution changes alone do not establish performance degradation.
- The forecast requires at least 24 comparable successful nonempty observations. The holdout has ten points. The error range comes from historical residuals with limited support. It is not a calibrated coverage guarantee. The forecast has a one-scan horizon and cannot estimate financial loss.
- Synthetic demo and benchmarks demonstrate reproducible code paths. They cannot predict customer accuracy, maximum supported file size, concurrent capacity, latency percentiles or realized savings.

## Remaining verification

Read [test results](TEST_RESULTS.md) and [release gates](PRODUCTION_CHECKLIST.md). Browser coverage is selective and Chromium-based. Keyboard, screen reader, high contrast, localization, theme combinations, timezone edges and other rendering engines need more coverage. A successful isolated restore does not establish a recovery time commitment. Dependency, licensing, backup and service reviews must cover the exact deployed versions.
