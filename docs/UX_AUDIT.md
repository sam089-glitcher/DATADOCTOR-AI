# Customer experience audit

The [screenshot gallery](audit-screenshots/index.html) groups views by viewport and state. Open the file locally. The [baseline inventory](audit-screenshots/before/observations.json) and [recheck](audit-screenshots/after/observations.json) record visible controls, response counts, download sizes, document widths and axe findings. Test data, identities, member names and organizations are synthetic.

## Findings and disposition

| Severity | Customer experience | Change and check |
|---|---|---|
| P1 | Rapid consecutive report generation could leave the previous download at the top. In the first run the sequence PDF, XLSX, CSV, JSON produced PDF, PDF, XLSX, JSON. | Insert the exact returned report immediately, guard stale dataset responses, indicate loading and distinguish history failure from an empty list. Checked requested extensions and nonempty downloads. |
| P1 | Missing correlation values looked like measured zero correlation. An incident could show zero previous failures with no comparable baseline. | Show N/A and an explicit unavailable comparison. Verify known inverse series and new, repeated and revised rules. |
| P1 | The 360px layouts for settings, optimization and imbalance measured 399, 396 and 403 pixels respectively. Dark navigation had poor contrast. | Wrap field groups and labels, allow columns to shrink and correct light and dark contrast. Resize tests subsequently exposed chart and tooltip overflow. Disabled unnecessary chart tweening and bounded chart content. |
| P2 | Customers saw a chart of zeros and a connection prompt before learning how to start. | Optional setup card, plain-language first task, workspace evidence, version-specific review acknowledgment and a persistent skip/reopen control. |
| P2 | The dashboard average was described using a weighted formula. | Identify it as the arithmetic mean of scored datasets. Individual scores still use configured weights. |
| P2 | Dataset Explorer sent duplicate preview and profile reads at initial selection and fetched a profile again while filtering. | Wait for a valid version, fetch its profile separately, debounce row filtering and reject stale responses. |
| P2 | Unnamed dropdowns, low contrast badges and nested interactive controls made keyboard and assistive navigation uncertain. | Name the version and transformation controls, separate video selection from navigation, make links single interactive targets and announce report failures and success. |
| P2 | The delivery demo required technical knowledge and opened during the fault. | Start with a healthy order import, show the upstream fault, investigate it, recover trusted IDs and verify the result. Keep delivery model evaluation available. |

## Scope and evidence

The browser runner captured the visible viewport at 1920×1080, 1440×900, 1366×768, 1024×768, 768×1024, 390×844 and 360×800. Baseline captures cover 26 states at 1440×900 and 360×800. The revised walkthrough covers 30 states, including signed-out registration, blank and populated dashboards, authorization denial, operator access, recommendations, recovery and a dark dashboard. Rendered image contact sheets were inspected across all seven sizes. This is viewport evidence. Lower-page states and every possible control combination are not exhaustively covered.

- [Trial before](audit-screenshots/before/360x800/trial.jpg) and [trial after](audit-screenshots/after/360x800/trial.jpg)
- [Navigation before](audit-screenshots/before/1440x900/dark.jpg) and [navigation after](audit-screenshots/after/1440x900/dark.jpg)
- [Initial demo](audit-screenshots/before/1440x900/demo.jpg), [incident](audit-screenshots/after/1440x900/incident.jpg) and [recovery](audit-screenshots/after/1440x900/recovery.jpg)
- [Operator view](audit-screenshots/after/1440x900/operator.jpg) and [ordinary user denial](audit-screenshots/after/1440x900/platform.jpg)

The customer runner is frontend/audit/customer.cjs. Use the isolated loopback app at localhost port 13274, API port 8001 and the approved synthetic orders-demo CSV described in [the deployment guide](DEPLOYMENT_GUIDE.md). It requires DD_DISPOSABLE_AUDIT=1. Set DD_AUDIT_OPERATOR_PASSWORD only for a pre-provisioned, verified disposable operator-audit@example.com to include the privileged view. Run `node audit/customer.cjs after` in frontend. Do not record real workspaces.

See [accessibility findings](ACCESSIBILITY_REPORT.md) for human checks and [release gates](COMMERCIAL_LAUNCH_BLOCKERS.md) for unresolved issues.
