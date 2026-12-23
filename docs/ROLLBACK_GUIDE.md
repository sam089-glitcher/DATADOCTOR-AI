# Rollback procedure

Record the previous working image digests and frontend build origins, secret versions and Alembic head before rollout. Block new requests. Drain or quarantine jobs and suspend monitor and notification consumers. Retain the failed release logs without payloads.

For schema-compatible rollback only, assemble an ignored .env.rollback.local from the exact staging configuration and the two approved previous RELEASE image references. Verify host, project, bucket and volume identity. Do not change database or connector credentials. Tag and retain previous images before rebuilding mutable local tags.

```powershell
$stack = @('compose','-p','dd-stage','--env-file','.env.staging','-f','docker-compose.yml','-f','compose.seaweed.yml','-f','docker-compose.staging.yml')
docker @stack stop web api worker monitor notifications
./scripts/release.ps1 -Action Rollback -PreviousEnvFile .env.rollback.local
./scripts/release.ps1 -Action Status
```

The rollback action runs the previous API's schema check before starting. An incompatible migration, including a pre-0011 release with no knowledge of pending removals, requires an independently verified restoration or a forward fix. Never run destructive downgrade scripts. Reconcile deletions since the backup and block access to resurrected data before a cutover. Verify TLS, login, access isolation, old downloads, scheduled scans and job delivery. Keep the source offline until approved. The rollback command was prepared, with no hosted rollback performed.
