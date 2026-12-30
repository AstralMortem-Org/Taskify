---
name: gunicorn-multiworker-metrics
type: architecture
status: current
description: Correct Prometheus metrics from a multi-process Python service — gunicorn+uvicorn workers without preload, PROMETHEUS_MULTIPROC_DIR on tmpfs wiped at start, dead pids marked on exit, MultiProcessCollector on the scrape path for both web workers and prefork Celery children, gauges with an explicit multiprocess_mode, and Celery signal receivers connected with weak=False.
related: ["architecture/structlog-observability", "architecture/connection-pool-budget"]
---

# Multi-Process Prometheus Metrics (gunicorn workers + Celery prefork)

## What it is
`prometheus_client` keeps metrics in process memory, so behind gunicorn (N workers) or Celery prefork (N children) each scrape hits one random process and reports a fraction of reality. Multiprocess mode fixes it: every process writes its samples to mmap files in a shared directory (`PROMETHEUS_MULTIPROC_DIR`), and whichever process serves the scrape aggregates all files with a `MultiProcessCollector`. Around that sit four lifecycle rules: wipe the dir when the master starts, mark a pid dead when its process exits, give every gauge an aggregation mode, and create per-process resources after fork. The trade-off: a tmpfs dir and lifecycle hooks in exchange for numbers that describe the whole service.

## When to use
- More than one Python process serves the same metrics endpoint: gunicorn/uvicorn workers, Celery prefork, any forked pool.

## When NOT to use
- A single process (local `uvicorn --reload`, one worker) — leave `PROMETHEUS_MULTIPROC_DIR` unset; plain in-memory metrics are correct and cheaper.
- You scrape each process on its own port and aggregate in PromQL — then no shared dir is needed.

## Structure
```python
# gunicorn.conf.py
worker_class = "uvicorn_worker.UvicornWorker"
# no preload_app: each worker imports the app AFTER fork, so DB/Redis pools,
# OTel exporter threads, Sentry and profilers are created per worker
_dir = os.getenv("PROMETHEUS_MULTIPROC_DIR")
def on_starting(server):                       # master, once: stale pid files skew counters
    if _dir: shutil.rmtree(_dir, ignore_errors=True); Path(_dir).mkdir(parents=True)
def child_exit(server, worker):                # drop the dead worker's live gauges
    if _dir: multiprocess.mark_process_dead(worker.pid)
```
```python
# web: prometheus_fastapi_instrumentator switches to a MultiProcessCollector on
# /metrics automatically when PROMETHEUS_MULTIPROC_DIR is set — nothing to add.

# Celery: the parent has no tasks; it serves the children's aggregate
def start_metrics_server(port):                # called once in the parent
    registry = REGISTRY
    if d := os.getenv("PROMETHEUS_MULTIPROC_DIR"):
        shutil.rmtree(d, ignore_errors=True); Path(d).mkdir(parents=True)
        registry = CollectorRegistry(); multiprocess.MultiProcessCollector(registry)
    start_http_server(port, registry=registry)

@worker_process_shutdown.connect
def _on_child_exit(**_): multiprocess.mark_process_dead(os.getpid())

# gauges: say how to combine per-process values
POOL = Gauge("pool_connections", "...", ["pool", "state"], multiprocess_mode="livesum")
LAG  = Gauge("event_loop_lag_seconds", "...", multiprocess_mode="livemax")

# signal receivers defined inside a function
def register():
    @task_postrun.connect(weak=False)          # default weak=True: the nested function
    def _on_postrun(**kw): ...                 # is garbage-collected when register() returns
```
Rules:
- **tmpfs for the dir** (`tmpfs: /tmp/prometheus:mode=01777` in compose): mmap writes on every metric update must not touch the overlay filesystem, and a container restart must start empty.
- **Gauge modes:** the default `all` emits one series per pid. Pick `livesum` for "service total" (connections in use), `livemax`/`livemin` for worst case (loop lag), `live*` so dead pids drop out. Counters and histograms aggregate by summing with no extra setting.
- **Worker recycling** (`max_requests`) leaves a dead worker's counter files until the next start — counters stay correct (they are cumulative), but the dir grows; keep recycling off unless a leak needs it.
- **`weak=False` on nested receivers.** Celery (like Django) signals hold weak references by default; a receiver defined inside a setup function has no other reference and silently stops firing after the next GC. Module-level receivers are safe.

## Trade-offs
- **Pro:** One scrape target per container reports the whole service; no PromQL `sum by (instance)` gymnastics.
- **Con:** Lifecycle hooks are easy to miss — forgetting `mark_process_dead` leaves phantom gauges; forgetting the wipe double-counts after a restart.
- **Con:** Custom collectors (callback-based gauges) don't work in multiprocess mode; sample into normal gauges from a background task instead.

## Where this lives in the project
- `gunicorn.conf.py` (uvicorn workers, no preload, `on_starting` wipe, `child_exit` → `mark_process_dead`, `worker_tmp_dir=/dev/shm`).
- `src/shared/infrastructure/observability/metrics.py` (`instrument_fastapi`, `start_metrics_server` with `MultiProcessCollector`, `mark_process_dead`, `register_celery_metrics` with `connect(weak=False)`).
- `src/shared/infrastructure/observability/pools.py` (`pool_connections` `livesum`, `event_loop_lag_seconds` `livemax`).
- `src/worker.py` (`worker_process_shutdown` → `teardown_worker_process_observability` → `mark_process_dead`); `src/shared/infrastructure/observability/__init__.py` wires both sides.
- `PROMETHEUS_MULTIPROC_DIR` + tmpfs: `.build/docker-compose.prod.yml` and `.build/docker-compose.dev.yml` (api and celery services); documented in `env.example`.

## Cross-references
- [[architecture/structlog-observability]] — the rest of the observability stack.
- [[architecture/connection-pool-budget]] — the pool gauges aggregated here.

## History
- 2026-12-21: Captured from the template's code.
