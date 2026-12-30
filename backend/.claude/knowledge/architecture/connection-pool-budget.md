---
name: connection-pool-budget
type: architecture
status: current
description: Size every connection pool per process and budget the total against the server's limit — workers*(pool+overflow) + celery_children*worker_pool + headroom < max_connections; tiny DB pool for one-task-at-a-time workers, blocking Redis pool with a timeout, one long-lived HTTP client with Limits and one long-lived S3 client per process, a bounded default executor for to_thread, and gauges that show pool use.
related: ["architecture/gunicorn-multiworker-metrics", "architecture/di-composition-root"]
---

# Per-Process Connection Pools on a Global Budget

## What it is
Every pool (Postgres, Redis, HTTP, object storage, the thread pool behind `to_thread`) is **per process**, but the limit it runs into (`max_connections`, a provider's connection cap) is **global**. So pools are sized from one budget, not tuned one at a time:

```
web_workers * (pool_size + max_overflow)
  + celery_children * worker_pool_size
  + headroom (migrations, psql, cron)          <  postgres max_connections
```

All long-lived clients are created once per process (after fork) in one container and reused for every request/task; nothing builds a client per call. Waits for a free connection are bounded so saturation fails fast instead of hanging. The trade-off: explicit sizing knobs and arithmetic in exchange for predictable behaviour under load and no "too many connections" at scale-out.

## When to use
- Any multi-process deployment (gunicorn workers, Celery prefork, replicas) sharing one database or cache.

## When NOT to use
- Serverless / one-shot processes — a pool per invocation is waste; use a server-side pooler (PgBouncer, RDS Proxy) and `NullPool`.
- Behind a transaction-mode pooler the budget moves to the pooler; app pools can be generous but must not use session state.

## Structure
```python
# one engine per process; Celery children get a tiny pool (one task at a time)
engine = create_async_engine(url,
    pool_size=cfg.worker_pool_size if for_worker else cfg.pool_size,
    max_overflow=0 if for_worker else cfg.max_overflow,
    pool_timeout=10, pool_recycle=1800, pool_pre_ping=True,
    connect_args={"timeout": 5, "command_timeout": 30,
                  "server_settings": {"application_name": svc, "jit": "off"}})

# Redis: BLOCKING pool — callers wait (bounded) for a free connection instead of erroring
pool = BlockingConnectionPool.from_url(url, max_connections=50, timeout=5,
                                       socket_timeout=5, socket_connect_timeout=5)

# HTTP: one client per process, explicit limits
httpx.AsyncClient(timeout=10, limits=httpx.Limits(max_connections=100, max_keepalive_connections=20))

# S3: one long-lived client per process (its connection pool is reused)
s3 = await stack.enter_async_context(session.client("s3", config=AioConfig(max_pool_connections=20)))

# CPU-bound / blocking calls: a bounded default executor, then plain to_thread
loop.set_default_executor(ThreadPoolExecutor(max_workers=8))
await asyncio.to_thread(bcrypt_verify, plain, hashed)   # never on the event loop

# observability: sample pools once a second into gauges (scrapes stay free)
POOL.labels("postgres", "in_use").set(pool.checkedout()); POOL.labels("postgres", "max").set(size + overflow)
LAG.set(loop.time() - started - interval)               # sustained lag = CPU work on the loop
```
Rules:
- **Budget, then size.** Raising `WEB_CONCURRENCY` or Celery concurrency without re-doing the sum is how you hit `max_connections`. **How to apply:** any change to worker counts, replica counts or pool knobs re-runs the formula.
- **Celery children need ~2 connections**, not the web pool: one task runs at a time, and a large worker pool × N children silently eats the budget.
- **Executor sizing:** every `to_thread` call holds a thread; an unbounded or default-sized executor lets a burst of CPU work (bcrypt at ~250 ms per call) starve everything else. Size it per process and watch event-loop lag.
- **Alert on `in_use / max`**, not on errors — exhaustion shows as latency long before it shows as failures.

## Trade-offs
- **Pro:** Predictable connection count at any scale; saturation is visible (gauges) and bounded (timeouts).
- **Con:** Several knobs that must move together; the formula lives in comments/docs, not enforced in code.
- **Con:** A blocking Redis pool turns exhaustion into latency (up to the timeout) rather than an immediate error.

## Where this lives in the project
- Engine: `src/shared/infrastructure/db/conn.py` (`new_engine`, `new_session_maker`).
- Container (one of each client per process, executor): `src/shared/infrastructure/container.py` (`create_container(for_worker=...)`, `create_redis`, `create_httpx_client`, `create_s3_client`); Celery children enter it via `src/shared/infrastructure/celery/runtime.py` with `for_worker=True`.
- Knobs: `src/shared/infrastructure/config.py` — `AppConfig.threadpool_size`, `DBConfig` (`pool_size`, `max_overflow`, `pool_timeout`, `worker_pool_size`, …), `CacheConfig`, `HTTPClientConfig`, `StorageConfig.max_pool_connections`; the budget formula is spelled out in `env.example` and `gunicorn.conf.py`.
- bcrypt off the loop: `src/users/infrastructure/hasher.py`.
- Gauges + sampler: `src/shared/infrastructure/observability/pools.py` (`pool_connections`, `event_loop_lag_seconds`), started in `src/shared/presentation/http/lifespan.py`.

## Cross-references
- [[architecture/gunicorn-multiworker-metrics]] — how the per-process gauges are aggregated.
- [[architecture/di-composition-root]] — the container these clients live in.

## History
- 2026-12-21: Captured from the template's code.
