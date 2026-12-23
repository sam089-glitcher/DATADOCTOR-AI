# DataDoctor AI final release assessment

## 1. Executive summary

Release the candidate for supervised synthetic evaluation only. The local container stack, data workflows, monitoring recovery, connector fixtures and copy restore were exercised. Customer hosting and charging need additional approvals and operational evidence.

## 2. Current release status

| Target | Verdict | Evidence and limits |
|---|---|---|
| Local demonstration | READY | Synthetic demo, corrected scan and downloadable PDF exercised in the compiled web app |
| Supervised synthetic-data beta | READY | Separate eight-service project, six Chromium workflows, role change, usage restrictions, recovery and supervised script |
| Hosted private beta | CONDITIONALLY READY | Candidate configuration rendered locally. Gate access on TLS, operator controls, host capacity, two-tenant staging drill and recovery. Hosted behavior is unverified |
| Real customer data processing | NOT READY | Approved deletion, retention, backup and isolation controls remain open |
| Paid commercial release | NOT READY | No real checkout, settlement or operational billing review |
| Enterprise deployment | NOT READY | No independent assurance, enterprise identity sign-off, host failover or service objectives |

## 3. Implemented improvements

See [the release changelog](RELEASE_CHANGELOG.md). The existing Next.js and FastAPI design is preserved. New controls include workspace role changes, cancellation, cleanup retry, opt-in report expiry, offline retention review and configurable usage limits. The order demonstration produces an investigation PDF from actual computed scans.

## 4. Bugs discovered and fixed

SQL failure could strand a dataset without files. Cleanup now follows a successful metadata commit. Separate tests exercise failed SQL, interrupted storage and later retry. The original configuration allowed hosted startup without required service credentials. Plan limits lacked seat, workspace and dataset checks. The first storage restart also exposed premature API startup. The new probe waits for the protected object gateway. See [reproduction and acceptance](RELEASE_BLOCKERS.md).

## 5. Actual test results

56 backend, 10 frontend and six Chromium tests passed. TypeScript and lint passed. The production build generated 30 pages. The release walkthrough recorded ten nonempty downloads, zero recorded browser errors, 30 states at seven viewport sizes and zero selected desktop axe violations. [Evidence includes earlier failures and coverage limits](RELEASE_TEST_EVIDENCE.md).

## 6. Analytical correctness

Nine changed and nine clean fixtures passed the specified scenario checks, with no false alarms or misses on those targets. Reference checks covered score deductions, missing and duplicate counts, inverse and undefined correlations, IQR, mean, median, sample deviation, MAD, skewness, excess kurtosis, distribution change, rule thresholds, group rates, held-out metrics and a linear forecast. Monitoring quality uses filled-cell and nonduplicate fractions. Upload health uses a separate normalized weighted rubric. Neither score proves business validity. [Reference scope](ANALYTICAL_ACCURACY.md).

## 7. Performance

[Five input shapes](PERFORMANCE_BENCHMARKS.md) ranged from 1,000 × 100 to 1,000,000 × 2. The largest row count took 1.896 s to upload, 1.081 s to profile separately, 0.0355 s to start the worker and 1.4583 s for analysis. Peak process memory was 412.1 MiB. Four concurrent synthetic users completed three local handler calls each in 54–67 ms. There is no sustained service capacity claim.

## 8. Docker and infrastructure

The separate Compose project used fresh volumes and cached build layers. PostgreSQL reached 0011_lifecycle from 0010_operations with no pending schema changes. All eight services became healthy. Two stopped-consumer jobs and one scheduled scan completed on restart. A copy restore took 16.42 s and verified 13 objects. A damaged archive was rejected. Recreated containers verified the objects again with no API restart. Test services were stopped afterward.

## 9. Customer data protection

Synthetic workspaces only. Tests cover multiple roles, revoked access, HTTP-only sessions, CSRF protections, scoped files, reports, controlled object cleanup and selected cross-tenant boundaries. Operators see operational metadata. Organization and account closure requests remain review workflows. Maintenance requires authorized review. Off-host encrypted recovery and full lifecycle sign-off remain required.

## 10. Subscription and billing

[Term and usage details](PRICING_AND_ENTITLEMENTS.md). Fourteen days is configurable. Annual INR hypotheses are 9,990, 29,990 and 79,990. Enterprise is custom recurring. Manual plan administration and simulation remain separate from verified revenue. New capacity defaults are pilot assumptions. No live transactions occurred.

## 11. UX and accessibility

[Release captures](audit-screenshots/release/README.md) cover desktop, tablet and phone. The dashboard distinguishes pending, failed and open-incident states. Role changes, pending cleanup and usage are visible. The automated desktop rules, keyboard and width tests do not establish conformance. Physical devices, screen readers and unassisted human sessions remain necessary.

## 12–14. Deployment, credentials and resources

Use [environment variables](ENVIRONMENT_VARIABLES.md) and [three sizing options](INFRASTRUCTURE_REQUIREMENTS.md). A persistent deployment needs HTTPS termination, web, API, PostgreSQL, private objects, Redis, worker, monitor, dispatcher, monitoring and independent backups. Generate distinct signing, encryption, database and storage credentials. Supply real TLS/DNS, approved readers and mail or webhook credentials only where authorized. No paid inference account or GPU is required. The estimated 5–10 organization pilot starts at 4 vCPU, 8–16 GiB RAM, 80 GB encrypted disk plus backups and one concurrent worker. Validate before onboarding.

## 15. Remaining priorities

P0 for external use covers tenant perimeter and approved data lifecycle. P1 covers disaster recovery, hosted operations, live delivery, billing and cold release verification. P2 covers accessibility, connector-specific limitations, delayed cancellation and selective cleanup. P3 covers optional navigation and deferred integrations. [Complete issue register](RELEASE_BLOCKERS.md).

## 16. Files and documentation

[Release packet](RELEASE_CANDIDATE.md) lists the technical guides, customer drafts, demonstration and test artifacts. The migration is additive. Historical migration files, uploads and branding were preserved.

## 17. Local startup

For a fresh isolated demonstration on Windows with Docker Desktop, Python and free ports 13274 and 8001, run from the repository root. Choose a new fixture name if pilotcheck exists.

```powershell
python scripts/prepare-test.py pilotcheck
$dir = 'backend/.pytest_cache/pilotcheck'
$rc = @('compose','-p','ddpilotcheck','--env-file',"$dir/test.env",'-f','docker-compose.yml','-f','compose.seaweed.yml','-f',"$dir/compose.yml")
docker @rc build api web
docker @rc up -d --no-build --wait --wait-timeout 240
Invoke-RestMethod http://localhost:8001/api/v1/ready
```

Open http://localhost:13274/demo. Stop with docker @rc stop. The standard local launcher ./scripts/start-beta.ps1 uses port 3000 and the existing beta project. Verify that environment and its backups before upgrading an existing installation.

## 18. Staging commands

Only after configuring a separate host, environment file, restricted gateway and approved secrets as described in [staging setup](STAGING_SETUP.md), run the following in PowerShell.

```powershell
./scripts/release.ps1 -Action Validate
./scripts/release.ps1 -Action Build
./scripts/release.ps1 -Action Migrate
./scripts/release.ps1 -Action Start
./scripts/release.ps1 -Action Status
Invoke-RestMethod http://127.0.0.1:18000/api/v1/ready
```

## 19. Private beta readiness

READY for supervised synthetic use. Follow the [12-minute script](PRIVATE_BETA_DEMO_SCRIPT.md). Use the hosted gate above before inviting external participants.

## 20. Commercial launch readiness

NOT READY. Do not collect payments or accept real customer uploads. Prioritize isolated staging recovery, identity and data lifecycle controls before broader release. Public production and main were untouched.
