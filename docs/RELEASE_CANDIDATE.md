# DataDoctor AI freeze candidate

Branch codex/private-beta-audit, base c2bca86, application revision 6d0d50e. Documentation and viewport captures are separate commits. This is a review branch with a manual verification workflow and no automated deployment.

## Review packet

- [Verdicts and exact commands](FINAL_RELEASE_REPORT.md), [evidence](RELEASE_TEST_EVIDENCE.md), [feature matrix](FEATURE_MATRIX.md), [remaining gates](RELEASE_BLOCKERS.md)
- [Before and earlier after](audit-screenshots/README.md), [release captures](audit-screenshots/release/README.md), [calculation references](ANALYTICAL_ACCURACY.md), [resource measurements](PERFORMANCE_BENCHMARKS.md)
- [Engineering decisions](RELEASE_DECISIONS.md), [migration notes](DATABASE_SCHEMA.md), [candidate changes](RELEASE_CHANGELOG.md), [dependency inventory](DEPENDENCY_LICENSES.md)
- [Pricing hypotheses](PRICING_AND_ENTITLEMENTS.md), [demo](PRIVATE_BETA_DEMO_SCRIPT.md), [onboarding](ONBOARDING_GUIDE.md), [staging](STAGING_SETUP.md), [recovery](BACKUP_AND_RESTORE.md)

Review locally with git diff --stat c2bca86..HEAD and git diff --check c2bca86..HEAD. The manual workflow .github/workflows/candidate.yml contains no deployment job. It runs installation, test, lint, type checking and web build. The optional containers input adds fresh migration verification, service builds and Chromium. No hosted job was dispatched.

## Drafts awaiting professional review

These files are for review and are not published policies. [Privacy](drafts/privacy.md), [terms](drafts/terms.md), [retention](drafts/retention.md), [cancellation](drafts/cancellation.md), [refunds](drafts/refunds.md), [support](drafts/support.md).
