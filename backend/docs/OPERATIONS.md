# Operations

How the backend is built, deployed, scaled and observed. For the code
structure see [ARCHITECTURE.md](../ARCHITECTURE.md); for local setup see the
[README](../README.md).

## 1. Images

One Dockerfile, `.build/Dockerfile`, build context `backend/`:

| Target | Used by | Contents |
|---|---|---|
| `dev` | dev compose, CI | venv with dev deps, `uv`, sources **and tests** |
| `prod` | production compose | venv (no dev deps), `src/`, `alembic.ini`, `gunicorn.conf.py`; **no uv, no tests**; precompiled bytecode; runs as uid `10001`; `CMD ["gunicorn"]` |

Dependencies install from `uv.lock` with `uv sync --locked` in a cached layer
that only rebuilds when the lockfile changes, so a stale lock fails the build.
The Python version comes from `.python-version` (keep the `PYTHON_VERSION` build
arg in step).

## 2. Environments and compose

| File | Services | Notes |
|---|---|---|
| `.build/docker-compose.dev.yml` | postgres, redis, api (`uvicorn --reload`, `src/` bind-mounted), celery | env from `backend/.env` |
| `../.build/docker-compose.yml` (repo root) | api, worker, web on the shared server | env from `/envs/<app>.env` on the host |
| `.build/docker-compose.test.yml` | postgres (tmpfs), test | CI |

Production specifics:

- The API publishes `127.0.0.1:8000` only — Docker bypasses ufw, so put a
  reverse proxy (nginx/Caddy) in front and set `FORWARDED_ALLOW_IPS` to its address.
- `api` has a healthcheck on `/health`; deploys use `up --wait`, so a container
  that never gets healthy fails the deploy.
- `stop_grace_period`: 35 s for the API (above gunicorn's `graceful_timeout` of
  30 s), 15 min for Celery so running tasks finish.
- `PROMETHEUS_MULTIPROC_DIR=/tmp/prometheus` on a **tmpfs** for both api and
  celery, so stale metric files never survive a restart.
- `ENV=prod` hides `/docs` and `/openapi.json` and refuses to start with a
  `JWT__SECRET_KEY` shorter than 32 bytes.

## 3. GitHub workflows (repo root `.github/workflows/`)

| Workflow | Trigger | Does |
|---|---|---|
| `backend_ci.yml` | PR to `master`, `dev` touching `backend/**` | 4 parallel jobs on the `dev` image (GitHub layer cache): **lint** (ruff, format, mypy, import-linter, env.example check) · **migrations** (upgrade → `alembic check` → downgrade base → upgrade) · **test** (pytest + coverage summary) · **image** (prod target builds, app imports as non-root) |
| `deploy.yml` | manual (`all` / `backend` / `frontend`) | On the self-hosted runner: builds the images, `alembic upgrade head`, `up -d --wait` |
| `migrate.yml` | manual (`upgrade`/`downgrade`, revision) | Validates the revision input, then `alembic <direction> <revision>` in a one-off api container. Shares the `prod-stack` concurrency group with deploy, so they never overlap |

**Release order:** run *DB migrate → upgrade head* before *Deploy prod* when the
new code needs the new schema; write migrations that the previous release can
still run against (add columns nullable, backfill, then tighten).

## 4. Sizing workers and pools

Every API worker and every Celery child holds its **own** pools.

```
Postgres connections ≈ WEB_CONCURRENCY × (DATABASE__POOL_SIZE + DATABASE__MAX_OVERFLOW)
                     + celery concurrency × DATABASE__WORKER_POOL_SIZE
                     + ~10 headroom (migrations, psql, monitoring)
                     must stay < max_connections   (Postgres default: 100)
```

Example: 4 workers × (5 + 5) + 4 children × 2 + 10 = **58**.

| Knob | Default | Guidance |
|---|---|---|
| `WEB_CONCURRENCY` | CPU count | Async workers: ~1 per core. More only if `event_loop_lag_seconds` is low but CPU is idle |
| `DATABASE__POOL_SIZE` / `MAX_OVERFLOW` | 5 / 5 | Raise when `pool_connections{pool="postgres",state="in_use"}` sits near `max` |
| `DATABASE__POOL_TIMEOUT` | 10 s | Fail fast instead of queueing forever when the pool is exhausted |
| `DATABASE__POOL_RECYCLE` | 1800 s | Below any proxy/firewall idle timeout |
| `CACHE__MAX_CONNECTIONS` | 50 | Per process; callers wait up to `SOCKET_TIMEOUT` for a free one |
| `APP__THREADPOOL_SIZE` | 8 | Bounds concurrent password hashes per worker |
| `AUTH__BCRYPT_ROUNDS` | 12 | ~250 ms CPU per login; each +1 doubles it |
| `OBSERVABILITY__TRACE_SAMPLE_RATIO` | 1.0 | Use ~0.1 in prod; full sampling costs ~8 % CPU under load |
| `GUNICORN_MAX_REQUESTS` | 0 | Only to contain a memory leak |

## 5. Observability

The service plugs into the shared Grafana stack (Loki, Prometheus, Tempo,
Pyroscope, GlitchTip). The api and celery containers:

- join the external Docker network **`observability`**;
- carry labels `observability.enable`, `.service` (`backend-api` / `backend-celery`),
  `.env`, `.metrics.port` (8000 / 9100), `.metrics.path`;
- set `OBSERVABILITY__SERVICE_NAME` to the same value as `observability.service`.

| Setting | Turn on by |
|---|---|
| Traces | `OBSERVABILITY__OTLP_ENDPOINT=http://alloy:4317` |
| Errors | `OBSERVABILITY__SENTRY_DSN=<project DSN from GlitchTip>` |
| Profiles | `OBSERVABILITY__PYROSCOPE_SERVER_ADDRESS=http://alloy:4040` |
| Metrics | on by default (`OBSERVABILITY__METRICS_ENABLED`) |

**Host without the central stack:** create the network once
(`docker network create observability`) and run a Grafana Alloy container on it with
the bundled `.build/alloy/config.alloy` and `CENTRAL_HOST=<stack private IP>`.
It ships this host's logs, metrics, traces and profiles to the central stack.

Signals worth watching (all exposed already; the shared stack alerts on the
first four):

| Signal | Meaning |
|---|---|
| `http_requests_total{status="5xx"}` | server errors |
| `http_request_duration_highr_seconds` | latency |
| `pool_connections{state="in_use"}` / `{state="max"}` | pool pressure (`pool-exhausted` alert) |
| `celery_task_total{state="FAILURE"}` | failing tasks |
| `event_loop_lag_seconds` | CPU-bound work blocking a worker's loop |
| Loki `{service="backend-api"} \| level="error"` | error logs; click `trace_id` to open the trace |

## 6. Runbook

| Symptom | Check |
|---|---|
| Deploy fails at `--wait` | `docker compose logs api` — usually config validation (missing/weak env) or DB unreachable |
| `/ready` returns 503 | the body says which of `database` / `cache` is down |
| Requests time out under load, `pool_connections` in_use = max | raise pool size within the budget, or find slow queries (traces in Tempo) |
| High `event_loop_lag_seconds` | something CPU-bound runs on the loop — profile in Pyroscope, move it to `asyncio.to_thread` |
| `/metrics` counts jump or look stale | the multiprocess dir must be a tmpfs, emptied on start |
| Logs not in Loki / no metrics | container not on the `observability` network, or labels missing |
| 409 `conflict` on writes | a database constraint fired on commit (e.g. a unique key race) |
| Users logged out unexpectedly | `POST /auth/logout` revokes **all** of that user's tokens issued before it |
