# Observability and performance

## Metrics

`GET /metrics` exposes Prometheus text format (disable with
`ODF_METRICS_ENABLED=false`):

- `odf_requests_total{method,path,status}` — path is the route template, not
  the raw URL, so IDs do not explode cardinality.
- `odf_request_duration_seconds` histogram with standard buckets.
- `odf_queue_depth{status}` — durable job states.
- `odf_webhook_pending`, `odf_alerts_open`.
- `odf_db_pool_size`, `odf_db_pool_checked_out`, `odf_db_pool_overflow`.
- `odf_uptime_seconds`, `odf_build_info`, `odf_otel_enabled`.
- `odf_query_cache_hits{kind}`, `odf_query_cache_misses{kind}`.
- Existing domain counters (`odf_api_calls_total`, `jobs_total`,
  `webhook_deliveries_total`).

`/livez` is a process check; `/readyz` checks PostgreSQL and returns 503 on
failure. Do not scrape `/metrics` through an untrusted edge without network
restrictions.

## Tracing

Set:

```bash
ODF_OTEL_ENABLED=true
ODF_OTEL_ENDPOINT=http://otel-collector:4317
ODF_OTEL_SERVICE_NAME=odf
ODF_OTEL_SAMPLE_RATIO=0.1
```

Install `pip install -e ".[otel]"`. FastAPI, SQLAlchemy and outbound httpx
calls are instrumented. If tracing is enabled without the extra installed, the
API fails fast at startup instead of silently dropping traces.

## Connection pool

The default pool is `20 + 40` connections (`ODF_DB_POOL_SIZE` +
`ODF_DB_MAX_OVERFLOW`). A 30-connection pool (the previous `10 + 20`
default) collapses at 30 concurrent requests: requests queue for the full
`ODF_DB_POOL_TIMEOUT` (30 s) and measured throughput drops from ~200 RPS to
~2.5 RPS. Keep the total pool at least twice the target concurrency, and use
PgBouncer before running many API replicas against one PostgreSQL instance.

A 100-VU run against 30GB of data reproduced the same cliff at the default
`20 + 40` pool: 12,125 requests produced 11,999 30-second timeouts. Raising
the bench pool to `60 + 80` (140 connections) and repeating the 100-VU run
gave 156,394 requests, 0 errors, p95 434 ms and p99 475 ms. Production
PostgreSQL currently allows 100 connections, so reach 100 VUs with
PgBouncer, more API replicas or a lower per-process pool; do not copy the
bench's 140-connection setting blindly.

## Real-data check

On a 48-core PostgreSQL test host, the MIT-licensed `chinese-poetry` corpus was
loaded as 78,657 rows (57,607 Tang poems, 21,050 Song ci; 20.3 MB CSV,
5.85 million Chinese characters). A published pipeline reading PostgreSQL,
filtering `dynasty = '唐'`, and upserting into a second table moved 57,607
rows in 20.1 s (about 2,865 rows/s). A grouped metric over the full corpus
returned the correct two dynasty counts in 35 ms.

## Load test

A dependency-free async load tester is included:

```bash
python scripts/loadtest.py --base http://127.0.0.1:18080 \
  --username admin --password '...' --project 1 \
  --path /api/v1/health/snapshot --requests 1000 --concurrency 50
```

It reports status counts, RPS, p50/p95/p99 and max latency. Run it against a
staging copy, not production, and capture `/metrics` and PostgreSQL
`pg_stat_statements` during the run.

Suggested gates before a release:

| Scenario | Target |
| --- | --- |
| `GET /livez` / `/readyz` | p99 < 20 ms |
| Authenticated catalog/health reads | p99 < 300 ms at 50 concurrency |
| API gateway query with 100 rows | p99 < 1 s |
| Worker backlog | drains within one scheduling interval |

## HA topology

- N API replicas behind a load balancer using `/readyz`.
- Exactly one scheduler leader; PostgreSQL advisory lock `999999` enforces it.
- N workers; `job` claims use `FOR UPDATE SKIP LOCKED`, so replicas do not
  double-run a job.
- Shared `ODF_FILE_DIR` (NFS) or the S3 backend for multiple API replicas.
- PostgreSQL is the only required shared dependency.

`tests/integration` includes a live advisory-lock check; run it against the
integration PostgreSQL before changing scheduler code.

## Hot indexes

The queue and delivery paths use composite indexes:

- `ix_job_status_run_at (status, run_at)`
- `ix_webhook_delivery_status_next (status, next_attempt_at)`

Add indexes through Alembic only, and validate with `EXPLAIN (ANALYZE,
BUFFERS)` on production-sized data.

## Metric cache

`ODF_METRIC_CACHE_TTL_S` (default `0`, disabled) and
`ODF_METRIC_CACHE_SIZE` (default `256`) add an in-process TTL cache for
metric queries. The key includes the metric asset/version, compiled SQL,
bound parameters, role and row limit, so role-scoped masking and different
parameters do not share entries. It is process-local: API replicas do not
share a cache.

On the 30GB benchmark, enabling a 60-second cache changed a 50-VU real-query
run from "aborted at load 53 with 24 errors / p95 3.8s" to 100,788 requests,
0 errors, p95 945ms and p99 1,083ms, with host load around 12-15. Dataset
preview (955ms) and dashboard data (1,035ms, p99 2.85s) remain above the
500ms target. Keep the cache disabled until the business accepts the chosen
freshness window; 15-30 seconds is a reasonable starting point for dashboards.

### Full query cache result

Adding preview and dashboard caches on top of the metric cache changed the
same 50-VU, 30GB real-query run from 100,788 requests / p95 945 ms to
191,678 requests / 0 errors / p95 474 ms / p99 561 ms. By endpoint in the
mixed phase: dataset preview 494 ms, metric 516 ms, dashboard 459 ms,
catalog 397 ms, list 396 ms. Host load stayed around 12-15. All caches are
off by default and process-local; use a deliberate TTL (15-30 seconds is a
reasonable starting point) and do not assume they are shared across API
replicas.

## Lakehouse benchmark

`scripts/bench_lakehouse.py` drives the GB-scale run through the platform API,
not through the engines directly:

1. submit a Spark job that writes `BENCH_ROWS` synthetic events into an Iceberg
   table partitioned by day;
2. wait for the engine job to reach a terminal state;
3. time three Trino queries through `POST /workbench/query`: a count, a group-by
   over a low-cardinality column, and a daily window aggregation.

```bash
ODF_API=http://<control-plane> ODF_USER=admin ODF_PASSWORD=... \
LAKE_DSN='trino://odf@<node>:8080/iceberg/demo' \
SPARK_ARTIFACT=s3a://warehouse/artifacts/ingest.py \
BENCH_ROWS=20000000 python scripts/bench_lakehouse.py
```

Each row carries 120 bytes of payload, so 20 million rows is roughly 2.4 GB
before compression. The script prints ingest throughput and per-query latency;
record the numbers from the run alongside the environment description, because
they depend on the node's disk and network.

Engine job counters feed the existing metrics endpoint as
`engine_jobs_total{status}`, so queue depth and failure rate are visible next to
the rest of the platform metrics.

### Lakehouse benchmark result

Environment: one KVM guest, 16 vCPU, 31 GB RAM, k3s single node, local-path
storage. SeaweedFS 4.48 (1 GiB volumes, 100 per node), Nessie 0.109 in-memory
version store, Trino 484 with a 3 GB heap, Spark 3.5.1 (driver 2 GB, 3 executors
x 3 GB x 2 cores). Table `iceberg.odf_bench.events`, partitioned by day, 7
columns including two 64-character hash columns so the files do not compress
away.

Ingest was submitted through `POST /api/v1/engine/jobs`; queries ran through
`POST /api/v1/workbench/query` against the Trino datasource.

| Measurement | Result |
| --- | --- |
| Rows | 60,000,000 |
| Table size | 5.10 GB across 62 Parquet files (about 84 MB each) |
| Ingest, empty table | 30M rows in 135.2 s, 221,835 rows/s |
| Ingest, append | 30M rows in 180.2 s, 166,512 rows/s |
| `count(*)` | 136 ms |
| Group by city with `avg`/`sum` | 1.42 s |
| `count(distinct user_id)` over 1M users | 2.31 s |
| Top 20 users by event count | 4.33 s |

Reading these numbers:

- Throughput is bounded by the single object store on one disk. A real
  deployment spreads volumes over several nodes.
- Nessie runs with an in-memory version store, so catalog state does not survive
  a restart. Point it at a database before treating the stack as durable.
- Parquet file sizes sit in the 64-256 MB range that Trino reads well, so no
  compaction was needed for this dataset.
- Query times are warm-cache. A cold run adds object-store round trips.

### 30 GB run (2026-11-18)

Same guest (16 vCPU, 31 GB RAM, single-node k3s, SeaweedFS local-path
volumes) but with the durable Nessie on PostgreSQL. The ingest job was
submitted through `POST /api/v1/engine/jobs` exactly as an operator would;
queries ran with the same Spark-free Trino path used by the console.

| Measurement | 100M rows | 350M rows (30 GB target) |
| --- | --- | --- |
| Table size | 8.50 GB across 65 files | 29.76 GB across 181 files |
| Ingest | 810.9 s, 123,318 rows/s | 2,626.1 s, 133,276 rows/s |
| `count(*)` | 0.14 s | 0.63 s |
| Group by city | 1.70 s | 14.04 s |
| Group by day | 2.49 s | 10.77 s |
| Top 20 users | 7.12 s | 22.45 s |

Notes:

- Files are 140-190 MB each, still in the range Trino reads well; no
  compaction was needed.
- The SeaweedFS volume held 43 GB after the run (the target table plus the
  previous, dropped table's files) against a 50 GiB PVC, so the 30 GB target
  is the practical ceiling of the current single-node storage; a larger volume
  server is required to go further.
- Throughput is bounded by the single object store and three executors; it
  rose only 8% from 100M to 350M rows because per-executor work dominates.
  Aggregations scale close to linearly with scanned rows.

## Query cache and dashboard concurrency

Dashboard data, dataset previews and metric queries share a small cache layer.
The default backend is a process-local LRU cache; set `ODF_REDIS_URL` to use a
shared Redis instance so all API replicas see the same entries. The cache is
optional and disabled while every TTL setting is `0`.

| Setting | Default | Purpose |
| --- | --- | --- |
| `ODF_REDIS_URL` | empty | Shared cache backend; empty keeps the process LRU |
| `ODF_DASHBOARD_CACHE_TTL_S` | `0` | Dashboard data cache TTL |
| `ODF_DASHBOARD_CACHE_SIZE` | `256` | LRU entries per process |
| `ODF_DASHBOARD_PARALLEL_WORKERS` | `4` | Concurrent widget queries per dashboard request |

Dashboard widgets execute concurrently with a bounded thread pool, each on its
own database session. Set the worker count to `1` to force sequential
execution; SQLite in-memory databases also fall back to sequential mode because
separate connections do not share state.

Dashboard responses include `generated_at`, `cached` and `cache_ttl_s`, which
the console uses to show a data-freshness badge.

### Measuring a dashboard

```bash
ODF_BASE_URL=http://127.0.0.1:18080 ODF_TOKEN=<token> \
  python scripts/benchmark_dashboard.py --dashboard 1 --runs 20
```

The script reports p50/p95/min/max latency and how many responses were served
from the cache. Run it once with `ODF_DASHBOARD_CACHE_TTL_S=0` and again with a
TTL to compare cold and warm behaviour.

## 2x acceptance (2026-12-03)

An isolated acceptance run loaded 30M orders, 100M order items, 30M payments
and 60M events (about 226M rows) and exercised 8-widget dashboards through the
console. Production services were untouched.

Warm, single-user results:

| Scenario | Cold | Warm |
| --- | ---: | ---: |
| Dataset preview, 20 rows | 110 ms | 50 ms |
| Metric sum over 30M rows | 1.31 s | 50 ms |
| 8-widget dashboard | 3.01 s | 60 ms |
| `count(*)` over 30M rows | 1.9 s | 1.9 s |
| 100M-row left join preview, 10k rows | 37.6 s | 0.23-0.37 s |
| 100M-row join sum | 31.8 s | 3.0 s |

Mixed real-query ladder, five minutes per level:

| Users | Overall p95 | Dashboard p95 | Workbench p95 | Errors | Host load |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 6.33 s | 6.04 s | 16.8 s | 0 | 12.8 |
| 10 | 8.58 s | 772 ms | 24.5 s | 0 | 16.6 |
| 20 | 30.0 s | 14.1 s | 30.0 s | 135 | 29.9 |
| 30 | 30.0 s | 30.0 s | 30.0 s | 169 | 38.3 |

A 50-user capacity run reached host load 46.5 and was stopped by the guard at
the baseline phase, with p95 at 30 s. The first bottleneck is the workbench
full-table aggregate: a single `count(*)` over 30M rows takes about 1.9 s, so
even five concurrent workbench queries dominate the mix. Cached dashboards and
metrics are fast, but their TTL expiry can produce a burst of recomputation.

For 50 users or more, add a read replica or more API replicas, pre-aggregate
metrics and widgets, and add single-flight refreshing to the query caches. On
one host of this size, 10-20 concurrent mixed real queries is the practical
range once data reaches this volume. The summary above is the public
reference.
