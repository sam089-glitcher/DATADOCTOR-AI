# Private beta infrastructure and cost model

The application needs no paid inference API. These are capacity inputs and formulas. No hosting offer, live price, payment volume or revenue is assumed.

| Cost | How to estimate it |
|---|---|
| Software | Record deployment, database, cache, mail relay, backup and support license costs separately. Count a license as zero only when the chosen version and intended use permit that. |
| Compute | Monthly instance price × instance count, plus on-demand worker hours × hourly price. Measure p95 queue wait and resident memory under representative training and upload concurrency. |
| Primary storage | Average GB-month across SQL, WAL, Redis persistence, uploaded files, derived versions, reports and sidecars × the selected rates. Include replication and filesystem overhead once. |
| Backup storage | Retained full archives plus incremental bytes and restore-test copies, charged by GB-month. Add restore operations, snapshot and transfer fees. |
| Network and delivery | Outbound GB, object requests, DNS, TLS management, SMTP messages, log ingestion and retention at the operator's rates. |
| Payment processing | Zero transactions in this build. For an eventual provider use settled volume × contract rate plus settled count × fixed fee, refunds, chargebacks and taxes as applicable. Keep this separate from list prices. |
| Operations | Add operator time, patching, incident response, legal review, monitoring and off-site recovery exercises. |

Monthly total equals the sum of the applicable rows. Divide by measured active organizations only if that count is nonzero. Price plans using observed usage cohorts instead of assuming every tenant reaches every limit.

## Capacity assumptions

Compose service memory caps total 4,416 MiB across SQL (384), Redis (192), S3 (384), API (1,024), worker (1,280), monitor (512), dispatcher (256) and web (384). They are limits, not reservations or measured peaks. The local Docker engine reported roughly 3.68 GiB, below the sum. One Celery process runs training. Keep at least one service replica per required role. Test a larger host before accepting traffic. A starting staging allocation of 4 vCPUs, 8 GiB RAM and 30 GiB of free SSD space before tenant data is an engineering estimate to validate.

Estimate planned scans per day by summing 1,440 / interval_minutes across enabled schedules, excluding manual monitors. Multiply by the observed average serialized scan size and stored days for history capacity. A UI history cutoff does not reclaim physical storage. Budget for longer retention unless verified archival and removal are in place. Numeric quantiles, wide schema snapshots, rules and frequent scans can dominate SQL growth. The local SeaweedFS configuration has 32 volume slots with a nominal master volume size of 256 MB each. It is a single-node test setup. Do not equate its usable capacity with total subscribed quotas.

## Dependency notes

The MySQL client PyMySQL uses MIT licensing. PyMongo and the CPU build of XGBoost use Apache 2.0. The tested SeaweedFS source release carries Apache 2.0. MongoDB Community for the disposable test uses SSPL and is not redistributed with the app. Review the exact Redis, MinIO, Docker Desktop, third-party server and transitive package terms for the deployment and support model before launch. No license certification is asserted.

## Local resource measurements

Docker reported 1.12 GB for the shared API and worker image and 243 MB for the web image. Shared layers and volumes make per-container multiplication inaccurate. Docker system usage across all projects during the test was 3.144 GB of images, 4.174 GB of build cache and 99.26 MB of named volumes. The host started this round with roughly 3.9 GB free on the system drive, later had more than 12 GB free and had about 8.4 GB left around image export. Nothing was pruned. Budget separate storage for scratch space, dependency caches and backups.

One early idle snapshot of the isolated stack showed approximately 324 MiB for the API, 104 MiB for Celery, 136 MiB for the scheduler, 63 MiB for notifications, 18 MiB for Next, 50 MiB for PostgreSQL, 5 MiB for Redis and 30 MiB for SeaweedFS. Training imports, request concurrency, caches and shared pages change these numbers. The 8 GB Windows machine experienced memory pressure during builds. Use sequential builds and measure the intended deployment separately.

The packaged Plus Jakarta Sans and Space Grotesk variable fonts are from Fontsource 5.3.1. Their SIL Open Font License notices are distributed under frontend/public/licenses.
