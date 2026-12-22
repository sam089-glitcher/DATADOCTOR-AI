# Local performance measurements

Run `python -m tests.product_benchmark` in backend. Each row uses a fresh Python process, an isolated SQLite database, local private files, a FastAPI test client and background thread processing. Timings include a single observed request after imports. Upload includes parsing, initial profiling and persistence. The standalone parse and profile timings are separate runs and should not be added to upload. The job column includes submission, processing and polling every 250 ms.

| Shape | CSV bytes | Parse s | Profile s | Upload s | Job s | PDF s | Three dashboard reads ms | Private bytes | Peak MiB | Sampled CPU cores |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 × 100 numeric | 385605 | .027 | .337 | .442 | .560 | .481 | 42.59 | 391201 | 232.8 | 1.04 |
| 10,000 × 4 repeated text | 2376012 | .079 | .146 | .337 | .288 | .280 | 28.85 | 2381907 | 262.8 | 1.04 |
| 100,000 × 5 mixed with unique SKU | 3354040 | .185 | .824 | 1.530 | 1.268 | 1.134 | 27.85 | 3359937 | 285.0 | 1.09 |
| 500,000 × 3 with 625,000 nulls | 5298141 | .426 | .531 | 1.106 | 1.170 | 1.039 | 33.85 | 5304232 | 332.9 | 1.04 |
| 1,000,000 × 2 numeric | 10571886 | .778 | 1.026 | 2.051 | 2.087 | 1.801 | 34.31 | 10577781 | 412.5 | 1.05 |

The three reads cover dataset list, jobs and monitoring summary. Concurrent reads by two synthetic users on the wide case took 57.10 ms and 52.64 ms. One workspace had a dataset, one was empty. This measures handler latency, excluding browser rendering and a network round trip. No sustained throughput or p95 claim follows.

Private bytes include files and report, excluding SQL, backups and build caches. Memory is process peak working set including generation and imports. CPU is peak process CPU time divided by elapsed time over roughly 250 ms intervals, in logical cores. Short spikes can be missed. The profiler now reuses its missingness mask. Dataset Explorer now fetches a profile by version, with debounced filtering. No controlled speedup estimate is claimed.

A 1 GiB API limit leaves some headroom over the measured narrow test, but cannot certify parallel uploads. Size workers separately for training. The 25 MiB upload and five million cell defaults remain guardrails. Start with the [staging plan](STAGING_DEPLOYMENT.md) and measure saturation with representative workload mixes before expanding access.
