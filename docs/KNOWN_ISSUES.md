# Current issues

Use [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) and [TEST_RESULTS.md](TEST_RESULTS.md) for current findings. The older observations below predate the revised storage meter, lint cleanup, private S3 and Compose verification.

## Earlier findings

# Known limitations

Do not certify production readiness. Full container builds, remote deployment, private object recovery, real mail delivery, reverse proxy and production operating limits remain open. PostgreSQL and Redis containers ran locally. Dev SQLite, local thread pool, in-process throttling and filesystem are single-host conveniences. Re-evaluating a prepared export can leak fitted information across partitions. Refit from original rows for independent model validation. Loader and profile still require memory for a complete dataframe. Hook dependencies, image optimization and small-screen accessibility need review.

- Uploaded CSV, JSON and XLSX content still materializes in memory. Preview search loads the complete file. Wide or sparse sheets, high-cardinality input, concurrent uploads and expensive tuning need production sizing. Raw-file quotas exclude generated versions and reports. No automatic cleanup of expired datasets or inactive account records is enabled.
- Workspace scopes protect server routes. A member can see data within a shared workspace and download permitted exports. Column-level redaction, sensitive field policy, verified-email enforcement and account erasure administration remain open. SMTP delivery tasks are in-process and can be lost on restart. A real staging mailbox is required before enabling account mail.
- QA used Chromium on Windows and local services. The 14 frontend lint warnings remain. The existing Next and ESLint versions require a planned compatibility and security review. CSP still permits inline scripts and styles. Production TLS, distributed rate limiting, workload isolation and secrets rotation need staging validation.
- PostgreSQL is the sole live source. Access requires an approved alias and a private network route for API and worker. Sampling uses unordered available rows and truncated strings. Scan summaries contain sensitive statistics and rule configurations. Key rotation and history retention need operator procedures. Counts exclude inherited tables. No hard termination of in-flight scans. Monitor retries and lease reclamation differ from ML jobs, which can remain pending or running after a broker or process failure.
- Latest 30 scans and 20 incidents per monitor are returned in the UI. Rules are saved with each configuration. No rule revision editor, database-wide referential checks, streaming ingestion, generic SQL execution, or arbitrary code execution is offered.
- Manual grants do not establish paid transactions. Trials are tied to account creation, with quota enforcement per organization. Multiple-account abuse controls, recurring payment integration, invoice processing and scheduled renewal are open. Basic diagnostic work outside model training has no full compute meter.
- Connected sources, account codes, storage and monitoring were exercised with synthetic local data only. Full-stack Compose, private bucket restore, rolling maintenance, worker crash testing, independent security and accessibility assessments, payment and mail providers remain release gates.
