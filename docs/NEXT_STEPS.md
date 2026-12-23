# Next release gates

Continue with [the current handoff](NEXT_SESSION.md). The historical independent audit and instructions below predate the latest container recovery and maintenance controls.

Follow the [independent audit](INDEPENDENT_PRODUCT_AUDIT.md) and [release gates by severity](COMMERCIAL_LAUNCH_BLOCKERS.md). Next, rehearse a synthetic two-tenant restore and incident delivery on [isolated staging](STAGING_DEPLOYMENT.md). Keep external customer records and live billing disabled.

The earlier tasks below are historical. Use [the release checklist](PRODUCTION_CHECKLIST.md) and [current limitations](KNOWN_LIMITATIONS.md) to plan new work. Do not re-run initial migrations or replace existing object roots.

1. Stage the tested image pair on an approved isolated system with TLS, least-privilege service accounts, protected secrets and alerting. Rehearse rollback and encrypted restore.
2. Test real workload shapes, sustained parallel users, resource saturation, hard worker loss and queue failures. Review the full permission matrix and complete keyboard and assistive technology coverage.
3. Confirm physical retention and deletion rules and authorization for any external notification trial. Keep SQL Server unavailable until a supported disposable server, reader and driver can be tested.
4. Keep payment processing inactive. Require a separate authorized project for provider verification and commercial operations.

## Prior checklist

# Resume checklist

Inspect git status and current evidence. Reproduce the smoke suite against isolated local services, compare actual Alembic head and ORM, and take the next open gate in IMPLEMENTATION_ROADMAP.md. Preserve migration source data and original files. Do not publish or operate on customer infrastructure.

## Next work in order

1. With sufficient space on the Docker data drive, build all services in a new isolated project. Verify MinIO access, migrations, Celery and monitor restart, frontend/API network policy and private object backup and restore. Keep live services unchanged.
2. Test SMTP verification and password recovery with an authorized staging mailbox. Add durable delivery, verified invitation policy, approved deletion review tooling and reconciliation for orphaned files. Tighten role-specific UI and quota accounting for derived versions.
3. Test lease expiration and competing workers under PostgreSQL load. Add stable sampling, freshness checks, incremental scans, rule revision history, richer constraints and privacy-aware retention. Extend incident delivery with preferences and failure handling.
4. Address lint warnings, framework updates, accessibility and responsive checks across every analytics view. Add project-level navigation, search and saved views only with functioning persistence.
5. Add source adapters in order starting with MySQL, then recurring files and other engines. Continue with dataset readiness, prediction telemetry with labels, forecasts with backtesting and business summaries. No feature should appear publicly before its tests and end-to-end checks are recorded.
