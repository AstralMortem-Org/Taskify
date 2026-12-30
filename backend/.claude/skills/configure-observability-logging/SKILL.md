---
name: configure-observability-logging
description: >-
  Wire a Python backend into the shared Grafana/Alloy observability stack:
  structured JSON logging via structlog (with OpenTelemetry trace correlation),
  Prometheus metrics scraped from a /metrics endpoint, OTLP traces to Tempo,
  plus optional error tracking (GlitchTip via sentry-sdk) and continuous
  profiling (Pyroscope). Use when setting up or fixing
  logging/metrics/tracing/errors/profiling in a FastAPI, Django,
  Flask, or plain-Python service that ships to this stack. Triggers: "configure
  logging", "set up structlog", "add prometheus metrics", "connect app to
  observability / Grafana / Alloy", "JSON logs with trace ids", "add sentry /
  glitchtip", "add pyroscope / profiling". In THIS repo the stack is already
  wired (src/shared/infrastructure/observability/) — read "This repo" first.
---

# Configure observability logging for a Python backend

This skill makes any Python service emit signals the shared stack understands:

- **Logs** — structlog renders one JSON object per line to **stdout**; Alloy's
  Docker log source collects them. Each line carries the active `trace_id` /
  `span_id` so Grafana pivots log → trace.
- **Metrics** — a Prometheus `/metrics` endpoint (pull model). Alloy scrapes it
  because the container declares `observability.metrics.port`.
- **Traces** — `opentelemetry-instrument` auto-instruments the framework and
  exports spans over OTLP to Alloy → Tempo.
- **Errors** (optional) — `sentry-sdk` sends exceptions to GlitchTip
  (Sentry-compatible), which also relays them to the Telegram alert bot.
- **Profiles** (optional) — `pyroscope-io` pushes CPU profiles to Alloy
  (`:4040`) → Pyroscope.

Grafana alert rules (5xx rate, p95 latency, error-log spike, target down,
container memory) apply to every wired service automatically and notify
Telegram — no per-app alert config needed, as long as the names below hold.

The reference implementation is `observability/examples/fastapi-demo/`. This
skill folder is **self-contained and portable** — copy it into any other repo's
`.claude/skills/` and it works there too.

## The invariant that ties it together

The JSON log keys **must** stay `timestamp`, `level`, `logger`, `message`,
`trace_id`, `span_id` — that is exactly what Alloy's `stage.json` extracts
(`level` → indexed label; `trace_id`/`span_id` → structured metadata for the
trace link). `templates/logging_config.py` already produces these. Don't rename
them. Log errors at `error`/`critical` — the "Error log spike" alert matches
`level=~"error|critical|fatal"`.

The HTTP alerts read `http_server_request_duration_seconds_*` (OTel semconv)
or `http_request_duration_highr_seconds_*` (prometheus-fastapi-instrumentator's
default). Keep one of them; don't rename metrics or turn off the default
histogram.

## Steps

1. **Add dependencies** (see `templates/requirements-snippet.txt`):
   `structlog`, `prometheus-fastapi-instrumentator` (FastAPI) or
   `prometheus-client` (other frameworks), plus the OpenTelemetry distro +
   framework instrumentation for traces.

2. **Copy `templates/logging_config.py`** into the app package. It configures
   structlog + routes stdlib logging (uvicorn/gunicorn/library logs) through the
   same JSON renderer. It is framework-agnostic.

3. **Call `configure_logging()` first thing at startup**, before any logger or
   the app object is created:
   ```python
   from app.logging_config import configure_logging
   configure_logging()               # or configure_logging("DEBUG")
   import structlog
   log = structlog.get_logger("my-service")
   ```
   Log with event + key/values: `log.info("user created", user_id=uid)`.

4. **Expose metrics.**
   - FastAPI:
     ```python
     from prometheus_fastapi_instrumentator import Instrumentator
     Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)
     ```
   - Django: add `django-prometheus` (middleware + `/metrics` urlconf).
   - Flask / plain WSGI: `prometheus_client.make_wsgi_app()` mounted at `/metrics`.

5. **Launch under `opentelemetry-instrument`** for traces (Dockerfile CMD):
   ```dockerfile
   CMD ["opentelemetry-instrument", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
   ```

6. **Wire docker-compose** to the stack (see `templates/compose-snippet.yml`):
   join the external `observability` network, set the `observability.*` labels
   including `observability.metrics.port`, and set the `OTEL_*` env:
   `OTEL_TRACES_EXPORTER=otlp`, `OTEL_METRICS_EXPORTER=none`,
   `OTEL_LOGS_EXPORTER=none` (metrics are scraped, logs go to stdout).

7. **Errors → GlitchTip (optional).** Copy `templates/monitoring.py` and call
   `configure_sentry()` right after `configure_logging()`. Create a project in
   GlitchTip (`https://monitoring.qubiko.pl/glitchtip`), copy its DSN into
   `SENTRY_DSN`. Unset DSN = disabled. Drop expected 4xx / validation errors in
   a `before_send` hook if they get noisy.

8. **Profiles → Pyroscope (optional).** Set
   `PYROSCOPE_SERVER_ADDRESS=http://alloy:4040` and call
   `configure_profiling("<service>")` **in each worker after fork** (gunicorn
   `post_fork`, Celery `worker_process_init`) — the sampler thread isn't
   inherited. Use the same name as `observability.service`.

### App on another host (no stack there)

Wire the app exactly as above, then add an Alloy **agent** service to the
app's compose (reference: `five_element/backend/.build/docker-compose.prod.yml`):
a copy of `observability/alloy/config.alloy` with `ALLOY_HOST=<host name>` and
`LOKI_PUSH_URL`, `PROMETHEUS_WRITE_URL`, `TEMPO_OTLP_ENDPOINT`, `LOKI_OTLP_URL`,
`PYROSCOPE_WRITE_URL` pointing at the central host's private IP. Name the
compose network `observability` so `alloy:4317` / `alloy:4040` still resolve.
Set `observability.env` and `deployment.environment` to the real env
(e.g. `prod`). See the repo README, "Apps on another host".

## Verify

Run the service, hit an endpoint, and confirm all three:

```bash
curl -s localhost:8000/ >/dev/null
docker logs <container> | tail -1        # one JSON line with non-empty trace_id/span_id
curl -s localhost:8000/metrics | head    # Prometheus exposition text
```

Then in Grafana: `{service="<name>"}` in Loki, `up{service="<name>"}` in
Prometheus, and click a log's `trace_id` to jump
to the trace in Tempo. If enabled: raise a test exception and check it lands
in GlitchTip; profiles show under the service name in the Pyroscope datasource.

## Notes / pitfalls

- Metrics are **pulled**, not pushed — if `/metrics` returns data but nothing
  shows in Prometheus, the `observability.metrics.port` label is missing or the
  container isn't on the `observability` network.
- Empty `trace_id`/`span_id` on a line just means there was no active span
  (e.g. startup logs) — expected, the JSON shape stays stable.
- Alloy scrapes only over the `observability` network, so the container must
  be attached to it (multi-network containers are fine).
- Don't put secrets in log fields or Sentry frame locals —
  `include_local_variables=False` is set for that reason.
- Keep `configure_logging()` the first call at import time; configuring after a
  library grabs a logger leaves that logger on the default handler.

## This repo

Everything above is **already implemented** here; the `templates/` are for
porting the stack to another service. Read the live modules before changing
them — the code wins over this doc. Two deliberate deviations from the generic
recipe:

1. **Traces are instrumented in code, not with `opentelemetry-instrument`.**
   `tracing.py` builds the `TracerProvider` (parent-based ratio sampler, OTLP
   gRPC) and instruments FastAPI (`/health`, `/ready`, `/metrics` excluded),
   SQLAlchemy, Redis, HTTPX and Celery. So: no `OTEL_*` env, no CLI wrapper.
2. **Settings are typed**, `OBSERVABILITY__*` in `shared.infrastructure.config`
   (`ObservabilityConfig`) instead of bare env vars; environment comes from `ENV`.

| Generic env | This repo |
|---|---|
| `OTEL_SERVICE_NAME` | `OBSERVABILITY__SERVICE_NAME` (compose sets it per container = `observability.service` label) |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `OBSERVABILITY__OTLP_ENDPOINT` (empty = no export) |
| sampler | `OBSERVABILITY__TRACE_SAMPLE_RATIO` (1.0 dev, ~0.1 prod) |
| `SENTRY_DSN` / `SENTRY_RELEASE` | `OBSERVABILITY__SENTRY_DSN` / `OBSERVABILITY__SENTRY_RELEASE` (deploy sets the git sha) |
| `PYROSCOPE_SERVER_ADDRESS` | `OBSERVABILITY__PYROSCOPE_SERVER_ADDRESS` |
| `ENVIRONMENT` | `ENV` |

**Where things live** (`src/shared/infrastructure/observability/`):

- `logging.py` — the key contract above (`message`, `logger`, always-present
  `trace_id`/`span_id`), `format_exc_info`, secret-key masking, orjson
  rendering; `OBSERVABILITY__LOG_CONSOLE=true` = console renderer for local
  runs. The uvicorn access log is off: `RequestIDMiddleware`
  (`shared/presentation/http/middleware.py`) writes one `http.access` line per
  request (skips `/health`, `/ready`, `/metrics`) and binds `request_id`.
  `register_celery_request_context()` carries `request_id` into task logs.
- `sentry.py` — `include_local_variables=False`, `LoggingIntegration(event_level=None)`,
  `auto_enabling_integrations=False` + explicit FastAPI/Starlette/Celery/SQLAlchemy/Redis.
  4xx `HTTPException`s are not reported by default.
- `metrics.py` — instrumentator on the API; Celery task counter/histogram via
  signals (receivers connected with `weak=False` — nested functions are
  garbage-collected otherwise) on a standalone server at `OBSERVABILITY__METRICS_PORT`.
- `pools.py` — `pool_connections{pool,state}` (feeds the stack's
  `pool-exhausted` alert) and `event_loop_lag_seconds`, sampled every 1 s by a
  lifespan task.
- `profiling.py` — Pyroscope; `tracing.py` — see above.

**Entrypoints:** `setup_api_observability` (called in `create_app()`),
`instrument_runtime`/`instrument_sqlalchemy` (in `create_container()`),
`setup_worker_observability` + per-child `setup_/teardown_worker_process_observability`
(`src/worker.py`).

**Multiple workers.** Prod runs gunicorn with uvicorn workers (`gunicorn.conf.py`,
`WEB_CONCURRENCY`) **without preload**, so each worker imports the app after
fork and initialises Sentry, Pyroscope and OTel itself — no `post_fork` hook
needed. Prometheus runs in multiprocess mode: compose mounts
`PROMETHEUS_MULTIPROC_DIR` on a tmpfs; gunicorn `on_starting` wipes it and
`child_exit` calls `mark_process_dead`; the instrumentator aggregates
automatically. Celery does the same (parent serves the aggregate, children
`mark_process_dead` on shutdown). Every new `Gauge` needs a
`multiprocess_mode` (`livesum`/`livemax`/...).

**Extending:**

- Log: `structlog.get_logger("my.module").info("user registered", user_id=str(uid))`
  — event text first, values as keys, never f-strings.
- Metric: module-level `Counter`/`Histogram`/`Gauge` next to the existing ones;
  request metrics already exist, add only domain ones.
- New client: add the `opentelemetry-instrumentation-*` dep and instrument it in
  `tracing.py` behind `if _provider() is None: return`.
- Host without the central stack: `CENTRAL_HOST=<ip> docker compose --profile agent up -d`
  (`alloy` service in `.build/docker-compose.prod.yml`, config `.build/alloy/config.alloy`).

