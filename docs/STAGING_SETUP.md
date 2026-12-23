# Isolated staging procedure

Use an empty staging host, its own encrypted disk, an approved private DNS name, a dedicated Docker project, protected secrets and no external delivery. The gateway is separate from the eight services. Install the location snippet [edge.nginx.conf](../scripts/edge.nginx.conf) into the operator-managed TLS virtual host. Configure certificate, restricted access, log redaction, per-client rate limits and upstream limits at that edge. The API has proxy headers disabled in this overlay. Requests can share a process rate bucket, so measure the aggregate before opening access. Use secure origins for both site and API. Frontend credentials are never build inputs.

From repository root in PowerShell, copy the template once on a fresh host and populate it through the approved secret store. Do not use example domains. The release script assumes this approved staging target only.

```powershell
if (!(Test-Path .env.staging)) { Copy-Item .env.staging.example .env.staging }
# Populate settings privately before continuing.
./scripts/release.ps1 -Action Validate
./scripts/release.ps1 -Action Build
./scripts/release.ps1 -Action Migrate
./scripts/release.ps1 -Action Start
./scripts/release.ps1 -Action Status
Invoke-RestMethod http://127.0.0.1:18000/api/v1/ready
```

For upgrades drain requests and jobs, stop existing writers, make a [paired backup](BACKUP_AND_RESTORE.md), save the previous image IDs, and run the migration once. Keep the gateway closed until registration, session handling, workspace separation, storage, monitoring, notifications and restore are verified on this host. Validate the TLS route as well as loopback. Use [rollback](ROLLBACK_GUIDE.md) on failure.

For a production candidate, render only the prebuilt-image profile with its own file and project. It inherits the hardened staging overlay. No automatic deploy runs.

```powershell
docker compose -p dd-production --env-file .env.production -f docker-compose.yml -f compose.seaweed.yml -f docker-compose.staging.yml -f docker-compose.production.yml config -q
```

For a separately hosted Vercel UI configure the matching API and site URL at build time, authorize only that UI origin and verify cross-site cookie behavior. Hosting the UI does not provision the API, storage or persistent consumers. The existing public deployment was untouched.
