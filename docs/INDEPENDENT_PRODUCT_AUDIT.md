# DataDoctor AI independent product audit

**Decision — proceed with a supervised local pilot using synthetic data.** Hold external hosting, customer records and paid launch until the applicable [release gates](COMMERCIAL_LAUNCH_BLOCKERS.md) have evidence. No deployment, external notification or real payment was performed.

## What the evidence supports

1. **Can a non-technical customer use it?** The new trial path leads from a blank workspace to a file, diagnosis, review, monitoring and export. The order demo shows a complete incident. Chromium can finish these paths. Independent human success, time to first value and confidence interpreting the score remain unmeasured.
2. **Is there recurring value?** Yes for a recurring feed with a known owner and explicit rules. A scheduled check can show changes, record incidents, support investigation and confirm a later recovery. The pilot must establish whether people return, act and save time.
3. **Are results independently verified?** Selected calculations and nine controlled clean/changed pairs passed independent reference checks. This establishes the tested examples only. It cannot validate every model, business definition or unfamiliar distribution.
4. **What blocks a private beta?** For external participants, approve access and data handling, verify a separate staging environment and restore, and prove notification delivery. Keep the first sessions local, synthetic and supervised.
5. **What blocks commercial launch?** Real billing and reconciliation, retention and erasure, stronger operator controls, dependable external delivery, observability, sustained capacity and host recovery still need work.
6. **What infrastructure is required?** The local audit ran a Next.js production build, FastAPI, isolated SQLite, private files and a monitor process. For a persistent multi-user service use HTTPS, web and API processes, PostgreSQL, private object storage, Redis, background workers, scheduler, notification dispatcher, telemetry and independent backups. Email requires a relay. No paid AI service is required.
7. **What is incomplete?** See the [prioritized register](COMMERCIAL_LAUNCH_BLOCKERS.md). In addition to launch gates, coverage is limited for connector types, incremental reads, cross-table constraints, assistive technologies and real-world forecast validation.
8. **What should happen next?** Rehearse an isolated staging cycle with synthetic tenants. Restore into a clean destination, verify role isolation, inject a source fault, trace one authorized notification and confirm that a rescan resolves the incident. Then observe first-time users without coaching.

## Verification matrix

The matrix distinguishes browser interaction, inspected views and automated checks. [Earlier implementation evidence](FEATURE_MATRIX.md) includes separate container and recovery drills. Those drills were not repeated in this audit.

| Persona | Feature | Evidence and boundary |
|---|---|---|
| Trial customer | Register, login, switch organization and return | Chromium journey passed with synthetic accounts and an empty workspace |
| Trial customer | Optional setup | Skip and reopen exercised. Workspace milestones use actual data. Explicit recommendation review is stored locally per user, scope and version |
| Business owner | Order monitoring demo | Healthy 240 orders, then 248 rows including eight replays and 48 blank customer IDs. Computed incident, historical comparison, prescriptions, restored IDs and recovery. Reset uses only demo data |
| Business owner | Dashboard and executive view | Inspected empty, populated and dark views. Mean health label corrected. Executive JSON download received |
| Data analyst | Upload, version selection, preview, search, filters | Browser workflow and ingestion cases passed. Removed redundant initial reads and separated row filtering from profile loading |
| Data analyst | Missing values, duplicates, outliers, score, correlation | Reference and controlled fixture checks passed. Constant correlation now appears unavailable. Binary flags are excluded from clipping advice |
| Data analyst | Transform, compare and preserve versions | Regression coverage for previews, versions and comparisons. Changes must be reviewed before use |
| Data analyst | Assistant and reports | Local assistant view and tests. Four report downloads, CSV and XLSX explorer exports passed. Fixed stale report selection. External narration untested |
| ML engineer | Imbalance, fairness and diagnostics | Class support, observed group rates, evaluation references and chronological split checks passed. Group gaps alone cannot explain causes |
| ML engineer | Forecasting and readiness | Tested a linear next point, unsuitable history and selected readiness conditions. No representative forecast calibration |
| Data engineer | Read-only source and usage limit | Chromium connected a controlled file source, measured the table and exercised the limit. No live enterprise source was accessed |
| Data engineer | Rules, drift and incident investigation | Tests checked threshold equality, history and comparable rule failures. Monitoring and Time Machine JSON downloads received. Domain constraints require configuration |
| Data engineer | Notification center | Inspected inbox and tested local workflows. External receiver and live mail delivery remain open |
| Organization administrator | Membership and operator boundaries | Owner invited a viewer in a separate browser context. Ordinary user denial and verified test operator access were observed |
| Organization administrator | Subscription and usage | Trial start, active and expired trials, monthly and annual states, grace, cancellation, expiry, plan changes, quotas and prior data access covered through local logic tests. Annual request withdrawn in Chromium. No payment settlement |
| Organization administrator | Account management | Settings, reversible deletion request and withdrawal exercised. Final erasure across backups remains a release gate |

## Reproducible results

- **48 backend tests**, **9 frontend tests**, **6 Chromium journeys**, zero lint warnings, TypeScript passed and 30 production pages generated. See [test results](TEST_RESULTS.md).
- **30 visual states × 7 viewports** with zero detected document overflows. Desktop axe reported zero selected-rule violations in the final 30 states. Nine downloads had the expected extensions and nonzero bytes. This does not prove the contents of every export or full accessibility.
- **9 changed and 9 clean scenarios** passed the designated checks. [Calculation notes](ANALYTICAL_ACCURACY.md) and [fixture manifest](audit-data/MANIFEST.md) define the denominators and required domain rules.
- **Five local benchmark shapes** from 1,000 to 1,000,000 rows. The largest was two numeric columns. See [measurements](PERFORMANCE_BENCHMARKS.md) and [raw results](audit-data/benchmarks.json).

## Evidence and operating guides

Use the [screenshot index](audit-screenshots/README.md) on GitHub or open the [offline viewer](audit-screenshots/index.html) locally. See [customer experience](UX_AUDIT.md), [accessibility](ACCESSIBILITY_REPORT.md), [customer onboarding](CUSTOMER_ONBOARDING.md), [pilot guide](PRIVATE_BETA_GUIDE.md) and [two staging architectures](STAGING_DEPLOYMENT.md).

This audit covered selected complete journeys and visible controls. It did not exercise every dropdown choice, dialog, chart interaction, failure state or permission combination. No human usability study, physical mobile device review, independent security assessment, sustained load test or live delivery trial was performed. Docker Desktop was unavailable during the final local run. The previous eight-service and recovery evidence is historical.
