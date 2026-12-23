# Supervised private pilot

Start with the [12-minute demo and feedback prompts](PRIVATE_BETA_DEMO_SCRIPT.md), [onboarding guide](ONBOARDING_GUIDE.md) and [troubleshooting](TROUBLESHOOTING.md). Run the preflight on a new synthetic workspace with a separate owner and viewer.

Use fictional inputs from [the manifest](audit-data/MANIFEST.md) until data handling and incident procedures are approved. The first session can run entirely on one machine. No paid AI account or payment credentials are required.

## Operator preparation

- Use a dedicated local environment. Follow [the Windows guide](DEPLOYMENT_GUIDE.md) and validate the Compose configuration with scripts/start-beta.ps1 -ValidateOnly. Do not overwrite an existing environment or switch a populated object root.
- Confirm migrations, readiness, CPU, storage and all eight service checks. Keep public access disabled. Test a local recovery copy before accepting uploads.
- Use separate owner and viewer accounts. Keep the platform operator allowlist empty unless a designated verified operator needs access. Use the local mailbox and fixture webhooks. Do not send real notifications without permission.
- For a recurring scenario mount a dedicated read-only directory and approve its alias only for the intended workspace. Start with a clean file, publish an atomic replacement and compare the next scan. No direct customer source changes.

## Pilot acceptance

| Participant | Task | Evidence to record |
|---|---|---|
| Business owner | Explain a score and investigate the order demo | What failed, what the score omits, who corrects the mapping |
| Trial customer | Revisit the checklist, upload, generate a report | First successful diagnosis, abandonment or unclear terms |
| Analyst | Find missing IDs, compare versions and export | File type, version, independent counts |
| ML engineer | Inspect imbalance, evaluate a split, review fairness limitations | Selected target, split, class support and measured validation errors |
| Data engineer | Create a rule, acknowledge an alert and verify recovery | Reference scan, failed check, incident history and next scan |
| Administrator | Invite a viewer, verify restrictions and withdraw a plan change | Role boundaries, approval state and audit entry |

Collect observations with consent. Avoid customer records in feedback. Stop the pilot if access crosses a workspace, recovery fails, results refer to the wrong version, the worker queue stalls or the host repeatedly runs out of memory. Preserve evidence and use [the rollback procedure](STAGING_DEPLOYMENT.md). Human usability studies and production traffic tests remain outstanding.
