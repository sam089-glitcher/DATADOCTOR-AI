# Private beta gap analysis

Entry audit against IMPLEMENTATION_ROADMAP.md and the commercialization brief. The current matrix and test log record subsequent changes. Verified means a specific local path passed.

| Gate or capability at entry | Classification | Evidence and outstanding work |
|---|---|---|
| P0 upload, reopen, profiling, imbalance, fairness, optimization, preview, rollback, downloads | Implemented and verified | Ingestion, guardrails, comparison and leakage tests, full Chromium workflow. Large mixed files still need measurements. |
| P0 explainable scores, pipeline splits, classification, regression, assistant | Implemented and verified | Partition, ML and assistant suites and chronological browser case. Independent evaluation of preprocessed versions remains limited. |
| Optional narration and event streaming | Implemented but unverified | assistant.py and jobs.py. No external services used. |
| P1 sessions, roles, invitations, workspace switching | Implemented and verified | Workspace isolation suite and responsive organization journey. Route matrix incomplete. |
| Account verification, recovery, erasure | Partially implemented | Account tests, manual deletion intake only. Live delivery unverified. |
| P2 PostgreSQL migrations | Implemented and verified | Fresh PostgreSQL 16 upgrade through 0005. |
| Legacy import and disaster recovery | Implemented but unverified | Prior report, migrate_sqlite.py. Need repeat restore with objects and current schema. |
| P3 restricted PostgreSQL, table discovery, scheduled reads | Implemented and verified | Real disposable orders table in browser trial. |
| P4–5 leases, retries, history, recovery | Partially implemented | monitor_worker.py and observation tests. Need crash, concurrent worker and restart checks. |
| P6–8 sample drift, seven checks, investigation and acknowledgments | Implemented and verified | Observation tests plus two live scans and browser comparison. |
| Contracts, incremental scans and additional engines | Missing | Only PostgreSQL is available. No revision editor. |
| P9 terms, grace, limits, grants, cancellation | Implemented and verified | Subscription tests and browser trial cap. Counts original bytes only. |
| Invoices, provider abstraction, platform console | Missing | BillingEvent records access and usage. No payment records. |
| P10 onboarding and responsive layout | Partially implemented | Two smaller widths covered on four pages. No complete accessibility or theme audit. |
| P11 Compose and object storage | Blocked | MinIO pulls denied, limited system drive. PostgreSQL and Redis healthy. |
| Notification preferences, delivery and digests | Missing | Account email is independent. |
| Data Time Machine | Partially implemented | Last 30 scans with pair selection only. |
| Smart Prescriptions | Partially implemented | Recommended steps and signed preview exist. Need issue-level evidence. |
| Purpose-specific readiness, quality forecasts, prediction ingestion, executive metrics and synthetic demo workspace | Missing | No corresponding routes at entry. |
| Advanced ML reliability | Partially implemented | Stored experiments with version linkage. No label-based production monitoring. |
| Public release | Blocked | No approval, verified staging capacity, TLS, live email or operational signoff. |
