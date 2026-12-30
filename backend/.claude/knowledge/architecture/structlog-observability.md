---
name: structlog-observability
type: architecture
status: current
description: One structlog processor chain rendering stdlib and structlog records to a single stdout sink (JSON lines with OpenTelemetry trace/span ids, or a console renderer for local runs), a request id correlated across a pure-ASGI middleware, contextvars, response header and Celery task headers, central key-based redaction, and Sentry with breadcrumb-only logging and no frame locals.
related: ["architecture/exception-http-mapping", "architecture/gunicorn-multiworker-metrics", "architecture/dependency-health-probe"]
---

# Single-Chain structlog to stdout + Request-ID Correlation

## What it is
Logging is configured once: a shared processor chain (contextvars, logger name, level, OTel `trace_id`/`span_id`, ISO-UTC timestamp, redaction) feeds one `ProcessorFormatter` on one stdout handler, and third-party stdlib loggers (uvicorn, gunicorn, sqlalchemy, celery) are re-pointed at the root so every line has the same shape. JSON lines go to a log shipper; a console renderer is a config switch for local runs. The app writes no log files. A pure-ASGI middleware honours or mints a request id, binds it into contextvars, echoes it on the response and writes one access line per request; Celery signals carry it into task headers and re-bind it in the worker. The trade-off: upfront plumbing, in exchange for structured, correlated, redacted logs from every process.

## When to use
- Async services needing correlation across middleware, handlers and workers.
- Logs ship to an aggregator (Loki/ELK) and must be machine-parseable, with readable output in dev from the same config.

## When NOT to use
- A small tool where stdlib `logging` with a formatter suffices.
- No cross-process work and no correlation need.

## Structure
```python
shared = [merge_contextvars, add_logger_name, add_log_level, StackInfoRenderer(),
          add_otel_trace_ids,          # always present (empty outside a span): stable JSON shape
          TimeStamper(fmt="iso", utc=True), redact_sensitive_keys]
structlog.configure(processors=[*shared, ProcessorFormatter.wrap_for_formatter], ...)
renderer = ConsoleRenderer() if cfg.log_console else [format_exc_info, EventRenamer("message"), JSONRenderer()]
root.handlers = [StreamHandler(sys.stdout, formatter=ProcessorFormatter(renderer, foreign_pre_chain=shared))]
for name in MANAGED_LOGGERS: logging.getLogger(name).handlers = []; ...propagate = True

class RequestIDMiddleware:                         # pure ASGI: no BaseHTTPMiddleware overhead
    async def __call__(self, scope, receive, send):
        rid = header("x-request-id") or uuid4().hex
        bind_contextvars(request_id=rid)
        try: await self.app(scope, receive, send_with_header(rid))
        finally:
            if path not in QUIET_PATHS: access_log.info("request", method=..., status=..., duration_ms=...)
            clear_contextvars()                    # always: contextvars leak between requests otherwise

# Celery: before_task_publish copies request_id into headers; task_prerun re-binds it; task_postrun clears

sentry_sdk.init(include_local_variables=False,     # frame locals hold secrets
                auto_enabling_integrations=False,  # explicit list; auto-probing costs CPU
                integrations=[..., LoggingIntegration(event_level=None)])   # logs = breadcrumbs only
```
Rules:
- **The middleware is outermost** (added last) so CORS and the exception handlers also log with `request_id` bound.
- **Quiet paths** (`/health`, `/ready`, `/metrics`) are excluded from the access log; the server's own access log is turned off so each request logs once.
- **Error capture is owned by the framework integrations / exception handlers, not by log calls** — otherwise every `logger.error` duplicates an event.
- **Redaction is central**, keyed on substrings (`password`, `token`, `secret`, `authorization`, …). A key-based processor only sees top-level keys; nested dicts and query strings need a recursive variant.
- **Sentry in workers too**, initialised the same way.
- Hardening worth adding: cap an inbound request id's length before binding/echoing it; bind it to the Sentry scope; tune histogram buckets to your latency SLOs (defaults make p95/p99 coarse).

## Trade-offs
- **Pro:** Every line is structured, correlated (request id for humans, trace id for Tempo) and redacted.
- **Con:** Non-trivial setup (chain, renderer switch, middleware, signals) to get right once.
- **Con:** Contextvar correlation needs disciplined bind/clear.

## Where this lives in the project
- Logging: `src/shared/infrastructure/observability/logging.py` (`configure_logging`, `_add_open_telemetry_context`, `_redact_sensitive`, `register_celery_request_context`).
- Middleware: `src/shared/presentation/http/middleware.py` (`RequestIDMiddleware`); registered last in `src/shared/presentation/http/app.py`.
- Sentry: `src/shared/infrastructure/observability/sentry.py`; tracing `tracing.py`, profiling `profiling.py`, metrics `metrics.py` in the same package; entrypoints in its `__init__.py` (`setup_api_observability`, `setup_worker_observability`).
- Config: `ObservabilityConfig` in `src/shared/infrastructure/config.py` (`LOG_CONSOLE`, `OTLP_ENDPOINT`, `TRACE_SAMPLE_RATIO`, `SENTRY_DSN`, …). Deeper how-to: the `configure-observability-logging` skill.
- **Not yet here:** request-id length cap, request id on the Sentry scope, recursive redaction, tuned latency buckets.

## Cross-references
- [[architecture/exception-http-mapping]] — which errors count as faults.
- [[architecture/gunicorn-multiworker-metrics]] — the metrics side across processes.
- [[architecture/dependency-health-probe]] — readiness and dependency gauges.

## History
- 2026-12-21: Ported from a sibling project's knowledge base; rewritten against this template's code.
