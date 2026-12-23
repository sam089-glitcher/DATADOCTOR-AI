# Release checklist

The [current evidence](RELEASE_TEST_EVIDENCE.md) and [remaining gates](RELEASE_BLOCKERS.md) supersede older drill results. Repeat all checks on the intended target, including end-to-end TLS and authorization, release image rollback, off-host recovery, human accessibility and retention approvals. No live payment or production deployment was tested.

The evidence log is [TEST_RESULTS.md](TEST_RESULTS.md). Checkboxes describe achieved gates on this machine. Repeat checks in each intended environment. No customer deployment has been authorized.

## Reproducible development checks

- [x] Run backend and frontend suites, type checking, lint and a production web build.
- [x] Verify isolated workspace access, quota enforcement, account request withdrawal, administrative authorization and manual subscription changes.
- [x] Check a PostgreSQL monitor, drift, failure, recovery, alerting, historical comparison and investigation download.
- [x] Exercise real loopback test services for SMTP, webhook retry, PostgreSQL, MySQL, MongoDB, Redis and private S3 storage.
- [x] Restore SQL and object backups to independent destinations and retrieve transformed data and a report.
- [x] Measure wide, text-heavy and mixed uploads and verify dimensions and missingness.
- [x] Complete full container startup and consumer restart test.

## Required before inviting customers

- [ ] Provision an isolated staging host, explicit origins and DNS, TLS certificates, secure proxy, input and request limits and restricted egress. Keep private services off public interfaces. Set production mode and check readiness against the intended migration head.
- [ ] Pin and review dependencies and images. Record package provenance and license obligations. Resolve unsupported packages. Run CI from an empty build cache and stage an upgrade and rollback on a copy.
- [ ] Use separate service identities, private buckets, managed secrets and key rotation. Remove shared demo aliases. Verify customer-specific read-only roles, certificate trust, field exclusions, sample bounds and endpoint ownership.
- [ ] Approve and configure actual sender and webhook identities. Obtain authorization before external testing. Validate bounce handling, secret redaction, preferences, retries and idempotency at receivers.
- [ ] Rehearse restore from encrypted off-host backups with keys recovered separately. Record time, recovery point, data reconciliation, failover procedure, owner and escalation contacts.
- [ ] Approve retention, archive, export and erasure policies. Check all storage layers and old versions. Define a manual request owner and audit process.
- [ ] Review operator authentication and authorization by role, workspace and API. Add centralized error tracking, immutable audit retention, queue age, stale leases, capacity and health alerts. Exercise incident response.
- [ ] Replay representative workloads with parallel users. Measure p95 duration, peak resources, storage growth, queue delay, retry and crash behavior under saturation. Set plan limits using measured capacity.
- [ ] Complete keyboard, assistive technology, contrast, mobile and non-Chromium testing. Confirm customer onboarding, support instructions and escalation path.

## Required before paid launch

- [ ] Obtain explicit public deployment and transaction authorization. Define cancellation, refund, invoice, tax and support policies. Select a provider, reconcile idempotent events and verify refunds in its authorized sandbox before enabling payments.
- [ ] Verify plan enforcement, downgrade timing, grace, billing statements and actual provider records end to end. Display only documented revenue.
- [ ] Approve operating budget using measured compute, storage, bandwidth, support and processing fees. Establish availability and recovery objectives, escalation coverage and a rollback decision owner.
