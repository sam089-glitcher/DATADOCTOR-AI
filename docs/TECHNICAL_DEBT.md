# Technical debt register

- High priority. Separate fitted export versions from independent ML evaluation. Test partition boundaries, CV tuning and minimum class sizes. Remove synthetic fallback metrics.
- High priority. Bind historical outputs to their versions, guard object writes and orphan cleanup, restrict origins, hide secrets and enforce preview receipts.
- High priority. Replace user-only lookup paths, including jobs, reports, callbacks and file access. Prove isolation on PostgreSQL.
- Cost. Profile and preview load full frames. Limit wide one-hot matrices, reduce list payloads and N+1 reads. Benchmark before choosing DuckDB or Polars. Avoid synchronous CPU work on the event loop.
- Operations. Handle stale jobs, expired objects, session cleanup, storage reconciliation, distributed limits and restore rehearsal. Docker and production network tests are separate gates.
- UI. Broad any types, repeated fetch effects, lost error states, nested interactive links, tiny type, dates and selection state need contract and accessibility coverage. No dependency removed on guesswork.

## Follow-up after implementation

Signed previews, version-scoped lookups, workspace membership, split-aware fitting, scan leases, trial limits and PostgreSQL restore rehearsal now have coverage. Highest remaining risks are cross-store deletion consistency, CPU and memory pressure on concurrent uploads, over-broad member access to sensitive values, legacy derived-data leakage, long-lived worker resilience, hosted session compatibility, container build verification and framework maintenance. See KNOWN_ISSUES.md.
