# Using DataDoctor AI

See the [first-session checklist](ONBOARDING_GUIDE.md) and [synthetic demonstration](PRIVATE_BETA_DEMO_SCRIPT.md). After recovery download the order investigation as a PDF. Dashboard shows the latest failed scans separately from monitors awaiting a first scan. Use the history and subscription links to investigate. Owners and administrators can cancel unfinished analysis from Dashboard. This suppresses publication of unfinished results. A computation may take time to stop.

## Explore without customer data

Open /demo to investigate missing customer IDs and duplicate orders. Follow the [onboarding guide](CUSTOMER_ONBOARDING.md) through detection, investigation and recovery. Select the delivery scenario for a generated baseline, a faulty delivery import and its corrected version. Compare missing distances, validation failures, scan quality and five-fold Ridge error. These calculations use synthetic records in memory. The corrected import is a separate generated example.

## Analyze a dataset

1. Register, select the workspace and upload CSV, first-sheet XLSX or flat JSON. Check the target and sensitive fields before training. Use Explorer to confirm row counts, parsing and the active version.
2. Open Health Report. Review missingness, consistency, duplicates, outliers and the weighted score. Choose a readiness purpose. Select the target for supervised work and a timestamp for forecasting. Warnings identify review points. A passing check cannot prove future model performance.
3. Use Class Imbalance, Fairness & Bias and ML Diagnostics as appropriate. Choose a chronological or group split when independent random rows are not a reasonable assumption. Check held-out metrics against training and validation. Prediction history appears under a selected experiment after an authorized engineer submits numeric batches.
4. In Optimization Studio choose Load Recommended. Expand Smart Prescriptions for evidence, record counts, alternatives and side effects. Remove inappropriate steps. Preview Impact recomputes results. Apply Optimization & Save Version is a separate confirmation and creates another dataset version. Rollback changes the active version without removing the others. Learn preprocessing inside training folds for an independent evaluation.
5. Generate and download the required report. The assistant uses recorded analysis. Verify any hypothesis against the actual source.

## Monitor operations

Ask an operator to approve an endpoint, then connect in Monitoring & incidents. An owner, administrator or data engineer can discover available tables. File drops use the approved server file. Choose the sample cap, baseline, schedule and change threshold. Start with manual runs. For SQL changes use a separate upstream change process. DataDoctor does not write to the source.

Add a key template or individual checks. Test rules before publishing a new revision. JSON import uses the same constrained rule fields as the server. A concurrent edit requires a refresh. Review missing, invalid or out-of-sample inputs before acting on a failure. Use Data Autopsy to compare observed changes and the last clean scan. Acknowledgment records review. A subsequent clean scan closes the incident.

In Data Time Machine filter by UTC date and choose two successful snapshots in chronological order. Compare quality, row counts, observed duplicates, validation failures, schema, missing fractions and quartiles. Export the comparison as JSON. Monitoring snapshots contain aggregate metadata. They cannot restore the source table. The next-scan outlook requires comparable regular observations and shows holdout error and a historical uncertainty range.

In Notifications choose a minimum severity, channels and optional quiet hours. Email requires a verified account and configured SMTP. Owner-enabled webhooks require prior operator configuration. The history includes external delivery status and retries.

Organization owners can open Executive report on eligible plans, choose a reporting period, define a numeric threshold for a selected field and export the measured result. Source coverage counts connected sources with enabled recurring schedules. Profiles and scan quality have different formulas. Unavailable values appear as dashes.

Usage & subscription shows term access and capacity. An owner can request a change or withdraw it before approval. No payment is collected. Switch the workspace theme in the header. Use the menu on small screens and Escape to close it.
