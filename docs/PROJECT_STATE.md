# Current private beta state

The latest freeze supersedes earlier numbers below. Start with [the release candidate](RELEASE_CANDIDATE.md) and [current test evidence](RELEASE_TEST_EVIDENCE.md). Alembic head 0011_lifecycle. Eight healthy isolated containers and successful restore were rechecked. No external customer data, public deployment or payments.

This section supersedes the earlier state below. Start with the [independent audit](INDEPENDENT_PRODUCT_AUDIT.md). Preserve migrations, brand assets, uploads and local environment files. The application remains Next.js plus FastAPI, with PostgreSQL, Redis, S3-compatible storage, Celery, a monitor scheduler and a separate notification dispatcher in the local Compose profile. The Alembic head is 0010_operations. The browser build generates 30 pages.

The latest native run passed 48 backend tests, 9 frontend tests and 6 Chromium journeys. Type checking and lint passed. Docker Desktop was unavailable for this recheck. In the earlier Compose drill all eight services reached healthy in the isolated project, two queued profiles and a due scan completed after consumer restart, and the separate backup and restore drill recovered a transformed version and a PDF.

Start with [commercial readiness](COMMERCIAL_READINESS.md) and [test results](TEST_RESULTS.md). Also see the [feature matrix](FEATURE_MATRIX.md), [limitations](KNOWN_LIMITATIONS.md), [deployment steps](DEPLOYMENT_GUIDE.md), [connector guide](CONNECTOR_GUIDE.md), [operator guide](ADMIN_GUIDE.md), [user guide](USER_GUIDE.md), [cost model](INFRASTRUCTURE_COST_MODEL.md) and [production checklist](PRODUCTION_CHECKLIST.md). Use the development profile only on loopback with synthetic data. No production change, external message or real payment has been made.

## Earlier implementation notes

# DataDoctor AI working state

Base revision 27120c3. Local work only. Read PROJECT_AUDIT, TEST_RESULTS, KNOWN_ISSUES and NEXT_STEPS alongside the source. Existing Next and FastAPI applications remain the product. Never point synthetic workflows at the public site or an existing customer database.

P0 changes cover version resolution, upload validation, score evidence, export literals, preview confirmation, job claim and error handling. Validation is recorded separately. No production upgrade authorized.

Current additive migrations end at 0005_account_controls. P1–P9 have local implementations covering organization membership, migration, a read-only PostgreSQL connector, persistent schedules, drift, constrained rules, incidents and manual subscription terms. P10 and P11 have local UI and deployment changes. Production readiness remains open. Read the execution evidence and limitations before making any availability claim.

The final backend regression passed 29 tests and the frontend unit suite passed 9 tests. Four Chromium journeys passed against PostgreSQL. Three were rerun successfully against the final local build after the comparison change. A dedicated PostgreSQL scenario and Celery over Dockerized Redis also passed. Local QA processes, test project and temporary databases were retired. Docker Desktop was started to test cached infrastructure containers. A full Docker build remains blocked on C drive capacity. No public site was updated.

Recovery and verification are gated on an operator SMTP configuration. Local tests capture mail in memory. Account deletion is a review request. See API_DOCUMENTATION.md and DEPLOYMENT.md for migration, limits, configuration and recovery.
