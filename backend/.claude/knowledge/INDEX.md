# Knowledge Index

This index is the entry point for the `recall` skill. Every business and architecture entry under `.claude/knowledge/` must have a one-line pointer here.

- Keep this index under ~200 lines. Beyond that, lines get truncated when the file is loaded into context.
- One line per entry: `- [Title](path) — one-line hook`.
- Sort pointers within each section by topic, not by date added.
- The `learn` skill adds a line here whenever it captures a new entry; `recall` scores off these hooks.
- Architecture entries with `status: draft` describe a portable pattern this template does **not** implement yet; their "Where this lives" section says what exists and what is missing.

## Business

<!-- format: - [Title](business/<slug>.md) — one-line hook describing the domain rule -->
_No business entries yet — the first `learn` run on a real feature adds one._

## Architecture

<!-- format: - [Pattern name](architecture/<slug>.md) — what it provides; when used -->

### Structure & wiring
- [Domain-First Modules over a Shared Kernel](architecture/domain-first-modules.md) — module-then-layer layout, per-module UoW ports and error maps, one composition root, import-linter contracts.
- [Typed-Alias Composition Root + Per-Module Provider Factories](architecture/di-composition-root.md) — process-wide client container, `Annotated[Port, Depends]` aliases, handlers assembled per module.
- [Reusing the FastAPI Dependency Graph Outside HTTP](architecture/fastapi-di-outside-http.md) — `inject_fastapi` converts Depends to fast_depends so Celery tasks reuse endpoint wiring.

### Persistence & transactions
- [Unit of Work Owns the Session; the Handler Owns the Commit](architecture/unit-of-work-transactions.md) — one commit per write use case, rollback on error, read-only never commits; per-external-call exception.
- [Split-Transaction Long-Running Job](architecture/split-transaction-long-job.md) — claim/work/persist with no transaction across slow external calls; redelivery + stale sweeper (draft).

### Errors & resilience
- [Central Error-Code → HTTP Status Map with a Boot Guard](architecture/exception-http-mapping.md) — two exception roots, per-module code maps, app refuses to boot on an unmapped code; outages as 503.
- [Dependency Readiness Probe + Outage Classification](architecture/dependency-health-probe.md) — `/ready` per-dependency bools (never raises), bounded waits, driver-error classifier for retryable 503s.

### Runtime, pools & observability
- [Per-Process Connection Pools on a Global Budget](architecture/connection-pool-budget.md) — workers*(pool+overflow)+celery*worker_pool+headroom < max_connections; one client of each kind per process; bounded executor.
- [Multi-Process Prometheus Metrics](architecture/gunicorn-multiworker-metrics.md) — gunicorn/Celery prefork with PROMETHEUS_MULTIPROC_DIR on tmpfs, mark_process_dead, gauge multiprocess_mode, weak=False receivers.
- [Single-Chain structlog to stdout + Request-ID Correlation](architecture/structlog-observability.md) — JSON lines with OTel ids, request id across middleware/contextvars/Celery, central redaction, Sentry breadcrumbs only.

### Auth & abuse controls
- [Token Revocation by Per-User Cutoff](architecture/token-revocation-cutoff.md) — "log out everywhere" via an iat cutoff + hashed refresh denylist in Redis, checked per request.
- [Fixed-Window Rate Limit for Credential Endpoints](architecture/fixed-window-rate-limit.md) — per-IP + per-identity Redis counters before any lookup, hashed keys, 429 (draft).

### Background work & storage
- [Redis SET-NX Once-Guard with Compensation](architecture/redis-setnx-once-guard.md) — once-per-(actor, period) scheduled actions, release on failure; mutex, compare-and-set, capped counters (draft).
- [Presigned Upload with Server Confirmation](architecture/presigned-upload-confirm.md) — pending record + presigned POST, client uploads to the bucket, HEAD confirm, sweep of expired pending (draft).
