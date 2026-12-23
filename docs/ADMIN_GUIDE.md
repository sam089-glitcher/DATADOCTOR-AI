# Operating DataDoctor AI

## Lifecycle controls

Owners change or revoke roles in Team. Demotion clears invitations issued by that member. A non-personal organization owner may request or withdraw a closure review. Verified platform operators see the request and pending cleanup counts. Requests do not erase data. Record and verify owner approval separately.

Only owners and administrators delete datasets, with confirmation in Settings. Resolve pending jobs first. This removes related versions and reports from active storage. Failed file cleanup is retried by the notification dispatcher. REPORT_RETENTION_DAYS defaults to zero. Enabling it hides and schedules deletion of older reports across the deployment. Review existing data and backups before changing it.

For authorized offline maintenance use a trusted backend checkout at the same revision, dedicated settings and a quiesced copy. From backend, run `python retention_review.py --workspace WORKSPACE_UUID --owner OWNER_UUID --days 180`. Review counts and evidence, check holds and obtain owner authorization. The identifier alone cannot prove consent. To apply that exact batch add `--confirm RECEIPT`. The tool limits each batch to 100 per category. It covers old failed/cancelled jobs, old unreferenced snapshots on paused incident-free monitors and unlinked report or version objects for known datasets. Protects baseline and latest snapshots. It queues object removal for the dispatcher. Unclassified orphans, active histories, original uploads, independent linked versions and backup copies require separate policy. Run the preview again after each batch. Never automate physical deletion on subscription expiry.

## Access and configuration

Sign up using a dedicated personal identity. Verify its address through a configured test or approved production mailbox. Set PLATFORM_OPERATORS to a JSON array of immutable user IDs in trusted server settings. Restart the API. Sign in to the personal workspace and open Platform administration. Organization ownership by itself does not grant operator privileges. A verified account, operator allowlist entry and the personal workspace are all required. Keep the list empty outside controlled tests until operators are approved.

The dashboard displays paginated organization usage, terms, connector counts, job counts, recent failed job identifiers, current-process HTTP 5xx counts, outstanding deletion requests and pending plan changes. It displays no file contents, predictions, passwords or revenue. The operator_events table records access attempts and grant decisions. Restrict database access separately. There is no MFA or immutable external audit sink.

## Subscription operations

Owners request a plan and monthly or annual term on Usage & subscription. An operator verifies the request independently, reauthenticates and grants or declines. A grant begins a new term immediately and resets the period training meter. Review the timing before approval. A downgrade can pause monitors and restrict team access. Existing data remains stored. Cancellation takes effect at the term boundary, or immediately when in grace.

Use `python -m app.billing_admin ORGANIZATION_ID professional monthly --event-key APPROVED_REQUEST_ID` from the backend in a controlled operator session. Reuse the same event key only for the same change. Without a key each CLI invocation is a new grant. The --simulate flag is limited to development. This is administrative access management. No card or bank transaction occurs. Never infer collections from grant records.

PLAN_OVERRIDES is a server-side JSON map. For example `{"trial":{"storage_mb":75,"training_jobs":10,"monitors":1,"rules":true,"teams":true}}`. Values apply across the organization. Use positive integer capacities, zero to disable a quota, booleans for rules and teams, and review the effective catalog after restarting API, worker, scheduler and notification services together. Original files, reports and newly generated versions including sidecars contribute to the storage meter. Older versions without measurements are flagged. Reconcile them before relying on enforcement. No automatic deletion occurs on expiry. Review pending deletion requests manually with the account owner.

## Delivery

Configure SMTP_HOST, SMTP_PORT, SMTP_SENDER and optional SMTP_USER and SMTP_PASSWORD for implicit TLS. Only the isolated test environment can use the plain loopback mailbox. Email alert recipients must verify their account. Notification webhooks are HTTPS endpoints mapped by workspace UUID in NOTIFICATION_HOOKS. Do not use user-controllable hostnames. Enforce network egress restrictions and keep webhook URL secrets out of version control. Only owners can opt in. No channel needs paid infrastructure.

Run one notification dispatcher with `python -m app.notification_worker`. It checks the daily schedule every 15 minutes, starting at 08:00 UTC, with weekly reports on Monday for the prior seven completed UTC days. Trial and paid-term reminders use 7, 3, 1 and 0 UTC days before expiry. Quiet hours defer email and webhooks. Equal hours disable quiet time. The inbox remains immediate. Info-level events include recoveries and summaries. A higher threshold filters those events too.

Delivery rows are unique by recipient, workspace, channel and event. The worker retries at 2, 4, 8 and 16 minutes before final failure. Inspect the type and HTTP status in Notifications. Access and preferences are checked again before sending. Webhook receivers must deduplicate Idempotency-Key. An external acceptance followed by a process crash can still duplicate a delivery. Failed or missed digest days are not backfilled automatically.

## Recovery

Use DEPLOYMENT_GUIDE.md for backups. Monitor leases expire after three minutes. The scheduler also checks interrupted Celery jobs every minute when enabled. Running jobs beyond the processing limit plus 120 seconds and old pending jobs without a task identifier can be requeued twice. A stale worker cannot commit results for a superseded attempt. Investigate broker loss, pending jobs with an assigned task ID, exhausted retries, peak memory and scheduler heartbeats. Never start a recovered dispatcher against a production mailbox until its outbox has been reviewed.
