# Engineering decisions

- Keep FastAPI, Next, SQLAlchemy, PostgreSQL/SQLite, existing sklearn pipelines and private file store. No mandatory external API or GPU. The assistant uses deterministic local findings only to protect sensitive inputs.
- Preview approval is a short-lived PyJWT with a separate audience and no access-token subject. Bind actor, dataset, source, active version and normalized configuration. Save remains an explicit second request.
- Score weights are operator policy, normalized over applicable components. Full-frame limits apply. Outliers are review prompts, and prepared exports are exploratory for later validation.
- ESLint 8.57.1 and eslint-config-next 14.2.15 are MIT per npm registry. Preserve notices. Next 14 requires compatible legacy lint tooling. Upgrading the framework needs separate regression testing.
- cryptography 51.0.1 is Apache-2.0 OR BSD-3-Clause per PyPI. Retain license and notices with distributions, including bundled OpenSSL notices. Recheck transitive notices before redistribution. Existing MinIO images require separate AGPL distribution and network-use review.

- PostgreSQL serves as the schedule store. Use a separate single-process poller and conditional leases. Keep Celery for heavier analysis. Redis client 6.4.0 is MIT per PyPI package metadata. Retain notices. The prior redis-py 5.3.1 failed the installed Kombu transport requirement. Keep the server image and client license reviews separate.
- Connector passwords use Fernet, endpoints come from an operator registry, and production source TLS verifies host and CA. Customer SQL is never accepted. Use an in-network worker and API where private endpoints are required. No relay agent ships.
- Choose effect sizes with sample bounds instead of significance claims. Persist counts, schema, keyed categories and numerical summaries. User-entered rule values can still be sensitive. Keep storage private.
- SMTP uses Python's standard library over implicit TLS. Disabled when unconfigured. The app records deletion intent separately from data deletion to protect shared organization resources.
- Commercial access starts with manual renewable terms. A trial is limited to the first 14 days, extra organizations inherit the original trial window. Storage metering currently covers original files only. Preserve existing records after cancellation.
- Keep Pandas for current file limits. The benchmark does not justify adding Polars or DuckDB yet. Revisit out-of-core profiling before increasing upload limits.

- The comparison page, exported comparison and assistant now use the same evidence query. Select a matching baseline for the most recent candidate's target, task, primary metric, seed, holdout fractions, folds and group or time key. Refuse a delta between incompatible settings. Matching settings alone do not imply the same rows. Fairness deltas require the same group column, target, positive class and evaluation model across two distinct versions.
