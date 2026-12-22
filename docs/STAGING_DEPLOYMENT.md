# Staging architectures and rollout

Planning only. Public deployment and real outbound channels require separate approval. Start with a new environment and synthetic tenants. Do not reuse a production database, bucket, identity or connector key.

| Component | A · Lowest infrastructure overhead for a supervised pilot | B · Scalable production target |
|---|---|---|
| Edge and web | One TLS reverse proxy and one Next standalone container | Load-balanced HTTPS ingress with replicated web processes and static asset caching |
| Backend | One FastAPI process behind the proxy | Replicated stateless API with coordinated rate limits, pool sizing and timeouts |
| Background work | One Celery process with concurrency one | Dedicated queues and worker pools, quotas, age-based scaling and memory alerts |
| Scheduler and delivery | One durable monitor scheduler and one notification dispatcher | Single elected scheduler and guarded dispatcher, standby with lease and duplicate-delivery tests |
| SQL | PostgreSQL on a dedicated persistent volume | Separate PostgreSQL service with replicas, point-in-time recovery and failover drills |
| Broker | Private Redis with append-only persistence | Isolated persistent broker with monitored failover and a tested lost-message recovery procedure |
| Files | Private single-node SeaweedFS, separate credentials and encrypted backup | Replicated private S3-compatible service with lifecycle policies and inventory reconciliation |
| SMTP and hooks | Local test mailbox, loopback test receiver only | Approved TLS mail relay and allowlisted HTTPS destinations with delivery monitoring |
| Operations | Host telemetry, protected logs and encrypted copies on another host | Central logs, metrics, alert routing, disaster recovery site and timed restore drills |

All application processes, the proxy, SQL, broker, object service, mailbox, backup tooling and observability can be self-hosted. Scaling, distributed throttling, failover and replica management in B are design work. No vendor price or free allowance is assumed. Use [the cost model](INFRASTRUCTURE_COST_MODEL.md) and [benchmarks](PERFORMANCE_BENCHMARKS.md). Test 4 vCPUs, 8 GiB and at least 30 GiB free before tenant files for A as a sizing hypothesis. Separate the worker if peak memory or queue delay exceeds the agreed budget. A single host remains a shared failure domain.

## Release sequence

1. Build reviewed images from the candidate commit. Pin the operating images, review licensing and dependency support, and rehearse upgrades in a clone. Preserve the previous image digests and config. Set NEXT_PUBLIC_SITE_URL and NEXT_PUBLIC_API_URL at web build time. Never expose credentials through public variables.
2. Provision approved HTTPS origins, certificate renewal, request-size limits, throttling, explicit CORS_ORIGINS and secure session handling. Use ENVIRONMENT=production, SECRET_KEY, CONNECTOR_KEY, DATABASE_URL, STORAGE_BACKEND=s3, S3_ENDPOINT_URL, S3_BUCKET_NAME, S3_ACCESS_KEY, S3_SECRET_KEY, USE_CELERY and both CELERY URLs in protected settings. The local launcher uses development defaults. Translate Compose environment mappings for other platforms.
3. Restrict database, object store and broker access to the service network. Disable local-demo, set approved per-workspace source registries, PLATFORM_OPERATORS, SNAPSHOT_HISTORY_DAYS and plan limits. Set SMTP_HOST, SMTP_PORT, SMTP_SENDER, SMTP_USER, SMTP_PASSWORD and NOTIFICATION_HOOKS only after delivery authorization. Validate TLS and egress controls.
4. Quiesce writers. Capture paired PostgreSQL and private-object backups, timestamp, application digest and migration revision. Keep encryption and signing keys separate. Restore and check a separate destination before upgrading. Use one migration process, then check the schema and readiness.
5. Start API and web, worker, scheduler and dispatcher. Check health, private download isolation, idempotent processing and a synthetic alert and recovery. Monitor request duration, error rate, stale leases, queue age, oldest unsent notice, CPU, memory, storage, backup age and restore verification. Set thresholds from pilot measurements.

## Rollback

On authorization leakage, schema incompatibility, broken uploads, rising queue age or loss of durable events, block new writes and stop consumers. Preserve current data and evidence. Roll back to the previous image only if it supports the current schema. Otherwise restore the paired backup into a new database and empty bucket, verify the object manifest and reconcile subsequent accepted writes. Switch internal configuration after review. Restart one scheduler and review pending notifications before dispatch. Require sign-in, tenant and download checks before reopening. Avoid destructive downgrade scripts.
