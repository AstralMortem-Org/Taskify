---
name: exception-http-mapping
type: architecture
status: current
description: Two exception roots (DomainError, ApplicationError) each carrying a stable StrEnum code; one code→HTTP status map merged from per-module maps, with an import-time completeness guard that refuses to boot on an unmapped code; only the two roots are registered as handlers; outages become 503 at the adapter boundary; 5xx bodies carry no driver text.
related: ["architecture/domain-first-modules", "architecture/structlog-observability", "architecture/dependency-health-probe"]
---

# Central Error-Code → HTTP Status Map with a Boot Guard

## What it is
Every expected error is a subclass of one of two roots — `DomainError` or `ApplicationError` — and carries a stable `code` (a `StrEnum` member) plus an `extra` dict. Translation to HTTP happens in one place: a `dict[StrEnum, int]` from code to status, assembled from a shared map plus one map per module. Only the two roots are registered as framework exception handlers; the body is `{"error": {"code", "extra"}}`. At startup, a guard walks every imported subclass of both roots, collects their code enums, and **raises if any member is unmapped** — so a new error can't ship as an accidental 500. The trade-off: one indirection when asking "what status does X return?", in exchange for zero per-endpoint try/except and a status contract clients can rely on.

## When to use
- An exception hierarchy with a couple of clear roots and codes that clients parse.
- You want status assignment declarative and checked, not scattered across endpoints.

## When NOT to use
- Each error needs a bespoke response shape — a flat status map won't carry it.
- Errors don't form clean families (then a per-class or MRO-walking map is the alternative: walk `type(exc).mro()` and take the first mapped ancestor, defaulting family roots to 500 so 4xx is explicit opt-in).

## Structure
```python
class ModuleErrorCode(StrEnum):
    THING_NOT_FOUND = auto()
class ThingNotFound(ApplicationError):
    code = ModuleErrorCode.THING_NOT_FOUND

MODULE_ERROR_STATUS = {ModuleErrorCode.THING_NOT_FOUND: 404}   # <module>/presentation/errors.py

def register_exception_handlers(app, *module_maps):
    statuses = {**SHARED_STATUS, **merge(module_maps)}
    enums = {type(c.code) for c in all_subclasses(ApplicationError) | all_subclasses(DomainError)}
    if unmapped := {m for e in enums for m in e if m not in statuses}:
        raise RuntimeError(f"Unmapped error codes: {unmapped}")      # app refuses to boot
    app.add_exception_handler(ApplicationError, lambda r, e: json(statuses[e.code], e))
    app.add_exception_handler(DomainError,      lambda r, e: json(statuses[e.code], e))
```
Rules:
- **Adding an error** = one class under the right root + one row in its module's map. **Why:** the guard turns a forgotten row into a boot failure, which CI catches. Codes render by value, so keep them unique across modules.
- **401s carry `WWW-Authenticate: Bearer`.**
- **Outages are 503, decided once, where the foreign error is caught** (cache facade, UoW exit, external adapter): translate "unreachable / timed out" into one `ServiceUnavailable` with `extra.service`, so no caller misreports an outage as 404/500.
- **Error tracking sees only faults.** Handled 4xx never reach the tracker; unhandled exceptions and ≥500 do.
- **Bodies:** 5xx bodies drop driver text (hosts, stacks) — logs only. Request-validation 422 keeps the framework's shape but should strip each error's `input`, which may be a secret.

## Trade-offs
- **Pro:** No per-endpoint error handling; adding an error is one class + one row; unmapped codes fail at boot, not in production.
- **Con:** The status isn't visible where the error is raised; you consult the map.
- **Con:** The guard only sees **imported** classes — an error module nobody imports escapes it.

## Where this lives in the project
- Roots: `src/shared/domain/exceptions.py` (`DomainError`, `DomainErrorCode`), `src/shared/application/exceptions.py` (`ApplicationError`, `ApplicationErrorCode`).
- Shared map, handlers and guard: `src/shared/presentation/http/exceptions.py` (`ERROR_STATUS`, `_check_complete`, `register_exception_handlers`), called from `create_app` in `src/shared/presentation/http/app.py`.
- Module map: `src/users/presentation/errors.py`, passed in via `error_statuses=` in `src/main.py`.
- Tests: `tests/shared/presentation/test_exceptions.py`.
- **Not yet implemented here:** a `ServiceUnavailable` (503) code with adapter-boundary outage translation, and `input` stripping on 422 validation errors.

## Cross-references
- [[architecture/domain-first-modules]] — per-module maps merged at the composition root.
- [[architecture/structlog-observability]] — error tracking that only sees faults.
- [[architecture/dependency-health-probe]] — where outage classification happens.

## History
- 2026-12-21: Ported from a sibling project's knowledge base; rewritten for this template's code-keyed map and boot guard.
