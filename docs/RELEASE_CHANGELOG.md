# Release candidate changes

See [freeze log](RELEASE_PROGRESS.md) for chronology and [test evidence](RELEASE_TEST_EVIDENCE.md) for constraints.

- Additive migration 0011_lifecycle adds pending removals and organization closure requests.
- Changed dataset deletion to administrator or owner only. Active jobs block removal. Added durable retry and optional report expiry.
- Centralized trial duration, annual prices, plan quotas, scan intervals and history windows. Added role change and cancellation.
- Added dashboard scan status, synthetic PDF, operator cleanup counts, manual CI, hosted configuration and backup tools. No paid API or new dependency.

- Wait for private gateway readiness after service restart. Add an owner-approved offline maintenance preview for stale jobs, eligible historical metadata and unreferenced derived objects.
- Add local connector, notification, report, usage and recovery evidence. Document hosted controls as unverified until explicitly authorized.
