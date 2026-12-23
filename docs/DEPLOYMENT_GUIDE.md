# Private beta deployment

For staging use the [isolated procedure](STAGING_SETUP.md), [configuration reference](ENVIRONMENT_VARIABLES.md), [recovery tool](BACKUP_AND_RESTORE.md) and [rollback guide](ROLLBACK_GUIDE.md). Current migration head is 0011_lifecycle. SeaweedFS now waits for both cluster readiness and rejection of an anonymous S3 request. If upgrading an existing instance, take a verified backup before migration.

### Disposable regression project

Use an unused alphanumeric fixture name and free ports. These commands prepare local development settings and a synthetic file. The generated env file stays under the ignored backend pytest cache. Keep it private. Reuse the same settings only for the corresponding test volumes.

```powershell
python scripts/prepare-test.py pilotcheck
$dir = 'backend/.pytest_cache/pilotcheck'
$rc = @('compose','-p','ddpilotcheck','--env-file',"$dir/test.env",'-f','docker-compose.yml','-f','compose.seaweed.yml','-f',"$dir/compose.yml")
docker @rc build api web
docker @rc up -d --no-build --wait --wait-timeout 240
docker @rc exec -T api alembic check
Invoke-RestMethod http://localhost:8001/api/v1/ready
```

Use http://localhost:13274/demo. Stop the test project with `docker @rc stop`. Do not reuse its database, bucket, host ports or fixture settings in a hosted environment.

Use a separate local Docker project. Do not point the new S3 implementation at an existing MinIO directory. This guide assumes Windows PowerShell, Docker Desktop with Linux containers, Compose with !override and !reset support, ports 3000 and 8000 free, and an operator-owned machine. Keep it bound to loopback.

## First start

From the repository root run `powershell -ExecutionPolicy RemoteSigned -File .\scripts\start-beta.ps1` or run the script from an existing PowerShell session. The script generates a root .env.local only when absent. If that file already exists, check it is dedicated to this instance first. Preserve the file, protect its ACL and never commit or publish it. The frontend's own .env.local is separate. Use -ValidateOnly to generate missing settings and check Compose without starting services. The first build needs access to base images and package registries. Both brand fonts are bundled with OFL licenses. Use -NoBuild to reuse built images.

The script selects the SeaweedFS override. Its private gateway uses port 9000 only inside the Compose network. It stores data in weeddata and accepts URL-safe credentials with a password length of at least 24. The base stack without the override targets MinIO and has a different volume. Do not switch providers on a populated instance without copying and checking objects. Use separate, least-privilege bucket credentials and a protected internal network for staging. The single-node local stack has no replica or automatic failover.

```powershell
$stack = @('compose','-p','dd-private-beta','--env-file','.env.local','-f','docker-compose.yml','-f','compose.seaweed.yml')
docker @stack ps
Invoke-RestMethod http://localhost:8000/api/v1/ready
docker @stack exec -T api alembic current
docker @stack exec -T api alembic check
docker @stack logs --tail 40 monitor notifications
```

Open http://localhost:3000/demo and then register a synthetic user. Test upload, report download, background training and a monitor. Run `docker @stack stop` to pause the services. Restart with the same project and environment. Do not remove volumes. The API runs Alembic before startup. Use a single migrator and quiesce other services during upgrades. The worker, monitor and notification processes share its image. The readiness route checks SQL, object storage, Redis when enabled, and the migration revision in production. A restart policy restarts exited containers, not a live unhealthy process. Alert on failed health checks.

## Native development

From backend install the existing requirements into a private Python 3.11 virtual environment. Configure an isolated DATABASE_URL and secret, run `python -m alembic upgrade head`, then `python -m uvicorn app.main:app --no-access-log --port 8000`. In separate terminals with the same environment run `python -m app.monitor_worker` and `python -m app.notification_worker`. For Redis-backed jobs set USE_CELERY=true and use `python -m celery -A app.core.tasks.celery_app worker -P solo` on Windows. In frontend run `npm.cmd ci`, set NEXT_PUBLIC_API_URL to match the API and run `npm.cmd run dev`. Development defaults to local private files and the process thread pool. Use a fresh database for tests.

## Backup and recovery

Stop application writers including the scheduler and dispatchers while keeping SQL and storage running. Record the migration head, UTC cutoff, application revision and configuration references. From a trusted backend environment use the existing scripts/backup-postgres.ps1 with PG connection variables and an existing protected directory. Run `python -m app.object_archive backup D:\Backups\private-001.zip` against that same quiescent instance. The archive contains plaintext private data and a SHA-256 manifest. Use encrypted restricted storage, keep the manifest and SQL dump together, and protect keys separately. Only DB-referenced original, derived, sidecar and report objects are included.

Restore the SQL dump with `pg_restore --exit-on-error --no-owner --dbname=NEW_EMPTY_DATABASE FILE.dump` to a newly provisioned database. Point DATABASE_URL at that database and configure an empty private bucket or local root. Run `python -m app.object_archive restore D:\Backups\private-001.zip` then repeat with verify. A conflicting object or unmatched SQL key list aborts. Keep writers stopped throughout. Check row counts, original and transformed downloads, report signatures, access isolation, queue state and connector key access before directing traffic to a restored instance. Invalidate restored sessions and review pending deliveries before resuming dispatch. Never test restoration over the source.

## Before external access

Use separate HTTPS origins, strict CORS, TLS termination, request body limits and rate limiting at the proxy. Set ENVIRONMENT=production and explicit PostgreSQL, private storage, broker and per-workspace connector settings. Rebuild web when changing NEXT_PUBLIC_API_URL or NEXT_PUBLIC_SITE_URL. Do not use local-demo endpoints, client-visible secrets or simulated grants. Review ADMIN_GUIDE.md and PRODUCTION_CHECKLIST.md before inviting customers. Public deployment requires separate approval.

## Restricted network builds

The API Dockerfile accepts an optional BuildKit context named wheelhouse. With no wheels it resolves requirements from the package index and caches downloads. With wheels present it switches pip to local-only installation. Supply a complete audited set for the container platform, Python 3.11, compatible pip and all runtime dependencies. For Compose provide an extra local override with services.api.build.additional_contexts.wheelhouse pointing to the absolute directory. Do not include private settings in that directory. The image still needs cached base layers and OS package access. The web image caches npm downloads. For a restricted builder, pre-warm the cache with the same lockfile and architecture. Do not copy API keys or registry credentials into images.

## Restart exercise in a dedicated development project

Use only synthetic data. In API and monitor, mount a read-only CSV folder and configure the development-only orders-demo alias as in CONNECTOR_GUIDE.md, with local-demo scope. Use 100 rows with order_id values 1 through 100 and amount values between 10 and 14. Use DD_FILE_DEMO=1 and the loopback PLAYWRIGHT_BASE_URL to exercise the browser workflow. The separate PostgreSQL variant uses DD_DEMO_PASSWORD and an approved orders table.

With the rest of the dedicated stack healthy, stop only its worker and monitor services. From backend run `python -m tests.restart_scenario --disposable-loopback-port 8000` or substitute the isolated API port. After it reports pending work, start those two services in the same project from another shell. It checks two completed profiles and one scheduled scan and pauses its test schedule. Never run against a customer instance.
