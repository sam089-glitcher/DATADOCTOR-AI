# Pilot subscriptions

These are configurable hypotheses for a subscription-only service. No payment details are collected. The API catalog is GET /api/v1/plans. Prices are INR list amounts. A verified operator can review requests. Approval starts a new term immediately. Revenue, collection, invoicing, tax, refunds and reconciliation are unavailable.

| Plan | Monthly | Annual | MiB | Datasets | Sources / monitors | Training requests per term | Workspaces / distinct people |
|---|---:|---:|---:|---:|---:|---:|---:|
| Trial | 14 days | — | 75 | 20 | 1 / 1 | 10 | 3 / 5 |
| Starter | 999 | 9,990 | 250 | 50 | 0 / 0 | 0 | 1 / 1 |
| Professional | 2,999 | 29,990 | 1,024 | 200 | 5 / 5 | 75 | 1 / 1 |
| Business | 7,999 | 79,990 | 4,096 | 1,000 | 20 / 20 | 250 | 20 / 50 |
| Enterprise | Custom | Custom | 10,240 | 5,000 | 50 / 50 | 500 | 100 / 500 |

Trial, Business and Enterprise include shared workspaces and rules. Starter excludes advanced reports. Settings apply per organization. Members count once across workspaces. Raw, measured derived and report bytes count toward storage. SQL, backup overhead and unmeasured older versions need independent capacity monitoring. Usage warnings begin at 80 percent. Deleting datasets does not reimburse training requests. Existing over-limit data stays stored. Downgrades can stop scans and block new writes.

TRIAL_DAYS defaults to 14. An additional organization uses the original account creation date for its trial clock. Changing deployment settings affects new provisions. GRACE_DAYS defaults to three for eligible paid terms. Expired owners can still access existing downloads. Cancellation stops renewal at term end, and during grace ends access immediately. No expiry deletes an upload.

Example PLAN_OVERRIDES value for an isolated test is {"trial":{"datasets":2,"history_days":30,"min_interval":60}}. Other fields are price, annual_price, members, workspaces, storage_mb, sources, monitors, training_jobs, advanced_reports, teams and rules. Annual list amount defaults to ten monthly payments. min_interval is minutes, at least 15 for scheduled scans. history_days cannot exceed SNAPSHOT_HISTORY_DAYS. Validate changes and restart every backend consumer with the same configuration.
