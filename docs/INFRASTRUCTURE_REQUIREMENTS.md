# Capacity planning

These are conservative starting estimates for validation. They are not measured service limits or quotes. One narrow million-row input reached 412.1 MiB in the native process. The Docker VM exposed about 3.68 GiB and the laptop had 8 GiB physical RAM. Simultaneous browser and container work left little memory and limited free system disk. Reserve build space separately.

| Configuration | CPU, RAM, disk estimate | Workers and services | Recovery and operations |
|---|---|---|---|
| A local synthetic demo | 2–4 cores, 8 GB host minimum for small data, prefer 16 GB with Docker. 20 GB free build space | One API, Next, SQLite/local files and thread pool for native demos. Compose for service testing | Disposable fixtures. Check readiness, CPU, free disk. Low maintenance |
| B supervised private beta for 5–10 organizations | 4 vCPU, 8–16 GiB RAM, start at 80 GB encrypted SSD plus independent backups | Single host, private PostgreSQL, Redis, S3-compatible store, one worker at concurrency 1, one scheduler and dispatcher, TLS edge | Nightly off-host copies and monthly restore. Watch latency, memory, queue age, failed scans, delivery and disk. Single failure domain. Moderate maintenance |
| C commercial starting topology | Budget 2 × 2 vCPU and 4 GiB for app replicas, separate 4 vCPU / 8–16 GiB worker pool and 2–4 vCPU / 8 GiB SQL, provision storage by usage | Separate SQL, private objects, persistent broker, job queues, one active scheduler. Increase concurrency only after measuring simultaneous ML memory | Point-in-time recovery, replicas, versioned private storage, alerting, recovery exercises and on-call coverage. Higher maintenance |

Compute physical storage from measured raw files, versions, sidecars, reports, SQL growth, replicas and backup retention. The pilot object gateway's configured 32 × 256 MiB volume settings are a sizing warning. Do not sell aggregate allowances against this local setup. Hosting, software terms, backup storage, egress, mail and eventual payment fees are separate decisions. No mandatory paid inference or GPU.
