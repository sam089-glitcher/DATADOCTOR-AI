# Commercial feature freeze

Baseline c2bca86, codex/private-beta-audit. No public deployment, live delivery, live payments or main changes. Keep prior audit, migrations, databases and volumes intact.

| Stage | Acceptance |
|---|---|
| P0 | Compare routes, migrations, tests, environment and rendered evidence against release claims. Record reproducible gaps. |
| P1–3 | Verify isolated roles, analytical references and revocation. Preserve files on failed deletion. Make cleanup retryable, terms configurable and quota checks transactional. |
| P4–6 | Cold start a separate Compose project. Check migration, persistence, delivery, worker and scheduler restarts, paired recovery and capacity. |
| P7–8 | Exercise customer and operator workflows, keyboard paths, responsive captures and automated accessibility checks. |
| P9–10 | Validate deployment templates, manual CI, complete regression and production build. |
| P11–12 | Record boundaries, customer script and separate release verdicts. |

Read [progress](RELEASE_PROGRESS.md), [evidence](RELEASE_TEST_EVIDENCE.md), [issues](RELEASE_BLOCKERS.md) and [handoff](NEXT_SESSION.md) together.
