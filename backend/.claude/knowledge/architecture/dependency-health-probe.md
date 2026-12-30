---
name: dependency-health-probe
type: architecture
status: current
description: Treat external dependencies as fallible — a readiness probe that reports per-dependency up/down (never raises, 503 when any is down), bounded waits everywhere (pool acquire, connect, per-call timeouts), one classifier that turns driver errors into a typed retryable "unavailable" (503) vs a real fault, and for a blocking driver a background probe publishing up/latency/pool gauges with releases on a dedicated executor.
related: ["architecture/exception-http-mapping", "architecture/structlog-observability", "architecture/connection-pool-budget"]
---

# Dependency Readiness Probe + Outage Classification

## What it is
A dependency that is down should produce a fast, honest answer — not hung requests or misleading 500s. Three layers:
1. **Readiness probe.** A query handler asks a probe port about each dependency; the probe returns a bool per dependency and **never raises** ("unreachable" is the answer, not an error). The endpoint returns 503 when any is down; liveness is a separate endpoint with no dependency checks.
2. **Bounded waits.** Pool acquire timeout, TCP connect timeout, per-statement/command timeout — every wait has an upper bound.
3. **Outage classification.** One function decides whether a driver error is a transient outage (interface/operational errors, connection closed, pool exhausted, call timeout, network codes) or a deterministic fault. Outages are re-raised as one typed application exception mapped to 503 — the retry signal for workers; everything else stays a 500. It runs at the adapter boundary (base repository hook, connection/UoW `__aexit__`) so untranslated errors escaping a repository are still classified.

For a **blocking** driver bridged with `to_thread`, add a background probe that pings through the pool on an interval and publishes up/latency/pool-opened/pool-busy gauges, and run pool releases on a small dedicated executor so they never queue behind acquires that saturated the default executor (a permanent pool deadlock).

## When to use
- Orchestrators/load balancers need a readiness signal; callers need "try later" vs "broken".
- You want alerting on the dependency itself, not only on request error rates.

## When NOT to use
- Liveness checks: never include dependencies there, or a DB blip restarts every pod.
- A native async client with typed errors and built-in timeouts — the classifier collapses to a thin mapping.

## Structure
```python
class IHealthProbe(Protocol):
    async def check_database(self) -> bool: ...
    async def check_cache(self) -> bool: ...

class HealthProbe:
    async def check_database(self) -> bool:
        try:
            async with self._engine.connect() as c: await c.execute(text("SELECT 1"))
            return True
        except SQLAlchemyError:
            return False                          # down is an answer, not an exception

@router.get("/ready")
async def ready(response: Response, handler: ReadinessHandlerDep):
    result = await handler.handle(CheckReadiness())
    if not result.ready: response.status_code = 503
    return ReadinessResponse.from_dto(result)

def is_unavailable(exc: DriverError) -> bool:     # one classifier, used at every boundary
    return isinstance(exc, (InterfaceError, OperationalError)) or code(exc) in UNAVAILABLE_CODES
```
Two timeout tiers help with a slow dependency: a short default for reads, a longer one swapped in (and restored in `finally`) only for an allowlist of known-slow writes. Surface only the first line of a driver message, and only in logs and 4xx bodies.

## Trade-offs
- **Pro:** Fast 503s instead of hung requests; one exception for workers to retry on; dependency health visible without traffic.
- **Con:** Driver-code lists need upkeep; aggressive timeouts can turn slow-but-working into 503s — tune per environment.

## Where this lives in the project
- Readiness module: `src/health/` — port `application/ports.py` (`IHealthProbe`), handler `application/handlers.py`, probe `infrastructure/probe.py` (Postgres `SELECT 1`, Redis `PING`), endpoints `presentation/endpoints.py` (`/health` liveness, `/ready` 503 on any down).
- Bounded waits: `src/shared/infrastructure/db/conn.py` (`pool_timeout`, connect `timeout`, `command_timeout`), Redis `BlockingConnectionPool` timeouts in `src/shared/infrastructure/container.py`.
- Pool gauges (sampled, not probed): `src/shared/infrastructure/observability/pools.py`.
- **Not yet implemented here:** an outage classifier / `ServiceUnavailable` (503) exception, and a background dependency probe — both clients are async, so readiness + timeouts cover the template today.

## Cross-references
- [[architecture/exception-http-mapping]] — where an outage exception would become 503.
- [[architecture/structlog-observability]] — logs and metrics around the probe.
- [[architecture/connection-pool-budget]] — the pools and gauges being watched.

## History
- 2026-12-21: Ported from a sibling project's knowledge base; rewritten against this template's code.
