# Commercial release gates

Current severity and verification scope are maintained in [release blockers](RELEASE_BLOCKERS.md). The local pilot recheck added a second backup verification and controlled report cleanup. It did not close the external gates below.

Severity applies to the affected release. P0 prevents safe operation for that audience, P1 blocks a major capability, P2 materially improves the pilot and P3 is optional. A synthetic local exercise and a hosted service have different exposure.

| Severity | Remaining issue | Exit evidence |
|---|---|---|
| P0 · real records | No approved data retention, erasure and recovery policy. The history cutoff does not physically delete all evidence, backups or old versions. | Named owner, approved schedule, verified export and deletion drills on copies, encrypted off-host restore |
| P0 · external hosting | Local development origins, no verified production perimeter or controlled production secrets | Staging TLS, private network, hardened operator authentication, reviewed dependencies, role matrix, independent isolation and rollback checks |
| P1 · recurring service | Delivery through a real mail relay and external receiver remains untested. Operators must provision connectors. | Authorized test recipients, verified retry behavior and repeatable reader setup |
| P1 · scale | Single-host dependencies, finite process memory, bounded retry handling and incomplete observability | Sustained representative load, queue recovery, saturation alarms and independent backup host |
| P1 · paid launch | Plan approval and simulated events do not collect or reconcile money. Invoice model is dormant. | Separate payment authorization, provider integration, reconciliation, refund handling and operational review |
| P2 | No SQL Server reader, universal incremental mode or cross-table integrity engine. Sampling can miss rare events. | Support matrix, source-specific tests and clear limits before promising those use cases |
| P2 | Date, category and business meanings require domain rules. No proof of forecast calibration or causal business impact. | Customer-agreed rules, representative ground truth and holdout monitoring |
| P2 | Assistive technology, browser-engine coverage, zoom, long translated content, failure-state controls and dark themes need further evaluation. | Guided sessions, keyboard and screen reader sign-off, expanded browser matrix |
| P2 | No human usability cohort, sustained concurrency test or production capacity baseline | Timed supervised pilot and measured service objectives |
| P3 | More industry-specific walkthroughs, detailed onboarding analytics and workspace-level tour preferences | Validate demand with pilot feedback |

No known unresolved P0 or P1 from the tested synthetic flows is being waived for customer use. Hold customer data and paid launch until the applicable release gates are met. No public environment was changed.
