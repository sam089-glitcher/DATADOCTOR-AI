# First session

Start with [the guided onboarding steps](CUSTOMER_ONBOARDING.md). Decide what the data will be used for before choosing a readiness check. The setup checklist can be skipped and reopened. Review acknowledgment is local to this browser, user, workspace and dataset version.

1. Register a synthetic account. Choose a separate organization for the pilot and confirm its name before uploading.
2. Download [changed orders](audit-data/orders-changed.csv) from this checkout. Keep the clean file as your reference. Use Upload and open the health report.
3. Check blanks and duplicates before the overall score. Read the evidence and limitations. Preview changes and save only a new version. Never invent missing customer identifiers.
4. In Monitoring, choose an approved endpoint. If it is missing, ask the operator to approve the read-only fixture for this workspace. Run a first scan, add explicit validation rules and verify the schedule and UTC alert preferences.
5. Investigate a finding with Data Autopsy, compare snapshots in Time Machine and rescan after correction. Acknowledgment alone does not prove a fix.
6. Create and download a report. Review Usage and subscription. A plan request is manual and does not transfer money.

Use [troubleshooting](TROUBLESHOOTING.md) or the [demonstration script](PRIVATE_BETA_DEMO_SCRIPT.md) for a guided session.
