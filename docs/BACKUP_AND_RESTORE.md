# Paired backups and recovery

Use a trusted operator session with Python 3.11, Docker Compose and protected encrypted storage outside Git. Preserve the release image references, database revision, configuration vault version and connector key separately. The archive contains sensitive plaintext. SHA-256 detects byte changes only. Protect the manifest independently and never restore an untrusted SQL dump.

1. Put staging in maintenance mode. Drain requests and jobs. Stop writers in the explicit project. Leave private storage and PostgreSQL running. Ensure no external process can write.
2. Create a new backup directory every time. The command refuses to reuse the output location. A pair is complete only with the final manifest.
3. Verify the files and restore to a new copy. The script creates a distinct random database and private bucket in the selected stack. The application is never pointed at them automatically.

```powershell
$stack = @('compose','-p','dd-stage','--env-file','.env.staging','-f','docker-compose.yml','-f','compose.seaweed.yml','-f','docker-compose.staging.yml')
docker @stack stop web api worker monitor notifications
$options = @('--project','dd-stage','--env-file','.env.staging','-f','docker-compose.yml','-f','compose.seaweed.yml','-f','docker-compose.staging.yml')
$copy = Join-Path D:\ProtectedBackups (Get-Date -Format yyyyMMdd-HHmmss)
python scripts/snapshot.py backup $copy @options
python scripts/snapshot.py check $copy
python scripts/snapshot.py restore-copy $copy @options
```

After each step confirm exit code zero before proceeding. Compare row counts and revision, recover a transformed version and a report, test two tenants and inspect pending cleanup, deliveries, session revocation and reader credentials before resuming. Keep restored consumers disabled. A failed restore may leave a partial isolated destination. Quarantine it and use a new name. Never retry over the source. This procedure omits Redis state. Reconcile recoverable jobs against SQL, suppress duplicate deliveries and test connector credentials before failover.

Pilot operating assumptions for approval are nightly encrypted copies, seven daily and four weekly, off-host replication, monitored task exit and a monthly restore rehearsal. Use a dedicated scheduled task and maintenance window after operator approval. No schedule was activated. Proposed RPO 24 hours, RTO four hours, contingent on a functioning replacement host. The isolated copy took 16.42 seconds for a small SQL dump and 13 objects on one host. This excludes failure detection, infrastructure and traffic restoration. No off-host recovery guarantee.
