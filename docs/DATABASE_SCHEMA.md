# Persistent model

Current head **0011_lifecycle** adds pending_removals with indexed due time and batch, distinct object keys and retry counts, plus organization_closures with one reversible request per organization. No original or migration was replaced. The dispatcher requires the new tables. Run migrations before starting consumers. Preserve this queue and connector keys during recovery.

Revision 0001_initial_schema defines users → datasets → dataset_versions, analysis_jobs, analysis_results, fairness_results, optimization_runs → transformation_records, model_experiments → model_metrics and reports. Version references point to stored immutable objects and JSON summaries. Dataset.active_version_id selects the working version. Back up both private storage and SQL metadata together. See backend/app/models/entities.py for fields.

0002_workspaces adds organizations, workspaces, memberships, dataset_scopes, login_sessions, invitations and workspace_events. Each legacy user gets a personal organization and workspace with the same identifier. Scope controls access to child resources. Actor IDs remain provenance. Sessions are excluded from cross-engine copies.

0003_monitoring adds sources with encrypted secrets, monitors with lease and due indexes, scans indexed by monitor and creation time, and incidents with latest evidence. Pausing invalidates the current claim. Explicit monitor removal cascades to snapshots and incidents. Source removal requires removing its monitors first.

0004_subscriptions maps one subscription per organization and indexes billing_events by organization. Event actions separate trial, operator grants, simulation, cancellation and training usage. Training metering survives deletion of a dataset. This is an access ledger and contains no payment details.

All new revisions are additive. Downgrade is intentionally blocked to avoid dropping records. Keep the model definitions referenced by these migrations stable or freeze them in historical migrations before altering those tables.

0005_account_controls adds account_controls for verification and pending deletion review, plus email_codes with per-user and purpose uniqueness, stored digest and expiry. Copies exclude codes and active sessions. The current production readiness check requires 0005_account_controls.
