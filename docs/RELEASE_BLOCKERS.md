# Release findings and gates

## Corrected in the candidate

| Priority | Impact and reproduction on c2bca86 | Component and acceptance |
|---|---|---|
| P0 | A failed database commit after dataset deletion could leave a visible dataset with missing files. Simulate commit failure after issuing DELETE on a fixture. | api/datasets.py. Commit cleanup intent with metadata removal. Check rollback and retry. |
| P1 | Upload or accept members in parallel with one slot remaining. Only byte and select feature quotas existed. | services/plans.py and api/workspaces.py. Serialize organization accounting and check capacity again at acceptance. |
| P1 | Trial advertised and issued as 14 days regardless of configuration. Annual prices absent. | api/workspaces.py and PlanList.tsx. Verify API, trial term and rendered terms. |
| P1 | Set production with a development storage backend or missing connector secret. Boot could proceed. | core/config.py. Reject incomplete production configuration and verify isolated migration. |
| P1 | Backup guide required manual SQL and file pairing. | scripts and app/object_archive.py. Reject incomplete pairs, restore only to isolated empty destinations and compare bytes. |
| P1 | Restart the object service and boot API immediately. One failed boot before S3 accepted requests. | compose.seaweed.yml. Wait for authenticated gateway response. Full repeat showed no API restart. |
| P2 | Run the notification regression with the local HTTP receiver under load. One retry diagnostic missed the 503. | tests/test_notifications.py. Consume and compare request bodies. Full suite passed after correction. |

## Remaining scope

Severity applies to the audience shown. There is no known unresolved P0 in the tested local synthetic paths. These release restrictions remain in force.

| Priority | Component, reproduction and customer impact | Resolution and verification |
|---|---|---|
| P0 external tenancy | core/config.py, core/security.py, scripts/edge.nginx.conf. Render the hosted profile. It has no customer DNS, certificate, private ingress, MFA or independent isolation review. Exposing the development profile would risk unauthorized access. | Provision approved TLS and operator identity, private network and vault. Verify sign-in, revoke access, inspect logs, retry cross-workspace checks and validate per-client limits on staging. |
| P0 real records | api/accounts.py, api/workspaces.py and retention_review.py. Request closure. Files, evidence and backups remain pending review. Linked versions cannot be separately erased. | Approve legal holds, retention, individual exports, secure erasure and backup handling. Demonstrate removal and recovery on a protected copy. |
| P1 continuity | scripts/snapshot.py and release.ps1. A same-host restore succeeds but does not survive host loss. A previous image cannot automatically consume an incompatible schema. | Exercise encrypted off-host restoration, migration rollback, runtime secrets recovery and pending-event reconciliation on a second host. |
| P1 reliability | services/notifications.py and core/tasks.py. Local receiver and restart drills leave live delivery, abrupt VM loss, fleet metrics and saturation untested. | Approve test recipients, instrument queue age, process health, API percentiles and disk usage. Run sustained load and abrupt-loss rehearsals. |
| P1 paid service | billing_admin.py and api/billing.py. Approve a term. No provider charge or reconciliation occurs. | Separate authorization, provider verification and billing operations before charging. Keep simulation isolated. |
| P1 hosted release | .github/workflows/candidate.yml and Dockerfiles. Builds used cached dependency layers. Hosted execution, clean cold installation, exact image/license review and marketplace support are unverified. | Run the manual workflow in an approved context, inventory transitive artifacts, review and pin approved builds. |
| P2 UX | frontend/src/app. Selected Chrome paths pass. No unassisted sessions, physical mobile checks, full screen-reader review, theme matrix or cross-browser acceptance. | Follow supervised script, measure completion, verify focus and equivalent chart information manually. |
| P2 controls | api/monitoring.py and services/*_source.py. Incremental reads vary by connector. Sampling can omit rare findings. No universal integrity engine or full lifecycle check for every external database. | Rehearse connector-specific schedules and documented domain constraints with representative synthetic feeds. |
| P2 operations | services/lifecycle.py, retention_review.py and api/jobs.py. Cancellation fences results, not instantaneous CPU use. Unclassified storage keys and linked versions require review. API pagination is selective. | Measure cancellation delay, reconcile all storage classes, test high-cardinality lists and add bounded browsing where needed. |
| P3 deferred | UI and integration scope. No command palette, SQL Server reader or independent project hierarchy. | Validate demand before expanding scope. Keep unavailable options out of product claims. |
