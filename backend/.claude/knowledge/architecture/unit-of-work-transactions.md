---
name: unit-of-work-transactions
type: architecture
status: current
description: Unit of Work owns the DB session and exposes repositories; DI builds one per request; the handler enters the context and issues exactly one commit (read-only handlers never commit; documented exception — commit around each irreversible external call); rollback on exception, never auto-commit; expire_on_commit=False keeps entities readable after commit.
related: ["architecture/di-composition-root", "architecture/domain-first-modules", "architecture/split-transaction-long-job"]
---

# Unit of Work Owns the Session; the Handler Owns the Commit

## What it is
Persistence sits behind an `IUnitOfWork` Protocol: an async context manager with `commit`/`rollback`/`flush`, extended per module with repository properties. DI builds a fresh UoW per request around a process-singleton session maker. The **handler** — not the provider, not a middleware — enters `async with self._uow:` and calls `commit()` exactly once on success. `__aexit__` rolls back on exception and always closes; it never auto-commits. The trade-off: the transaction boundary lives in use-case code (explicit, orderable against side effects) instead of being implied by request scope.

## When to use
- CQRS / clean architecture where the application layer must control the transaction boundary and order side effects relative to the commit.
- Several repositories must share one session per unit of work.

## When NOT to use
- Simple CRUD where "commit on 2xx, rollback on error" middleware is enough.
- You need nested/savepoint transactions with independent lifetimes — this assumes one flat boundary per handler.

## Structure
```python
class IUnitOfWork(Protocol):                     # kernel port, no ORM types
    async def __aenter__(self) -> Self: ...
    async def __aexit__(self, *exc) -> None: ...
    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
    async def flush(self) -> None: ...

class SAUnitOfWork:
    def __init__(self, factory, ext_session=None): ...   # ext_session: let a test/task supply a session
    async def __aenter__(self):
        self._session = self._ext_session or self._factory(); return self
    async def __aexit__(self, exc_type, *_):
        try:
            if exc_type: await self._session.rollback()     # never auto-commit
        finally:
            await self._session.close()

async_sessionmaker(engine, autoflush=False, expire_on_commit=False)   # entities usable after commit

async def handle(self, cmd):
    async with self._uow:
        entity = await self._uow.things.get(cmd.id)
        entity.do_domain_thing()
        await self._uow.things.update(entity)
        await self._uow.commit()                 # exactly one, last on success
    await self._side_effect(entity)              # AFTER durable state exists
```
**Documented exception — irreversible external calls.** If a handler loops over calls to an external system that commits each call on its own and cannot be undone, one commit at the end loses the local record of what already happened on a crash. Instead: commit an attempt record (all items PENDING) before the first call, commit after each call, leave items PENDING when the outcome is unknown (outage) so a reconciler can resolve them, and pair it with a per-actor mutex. Mark the exception with a comment at the commit site.

Rules: read/verify-only handlers open the context but never commit (tests assert `commits == 0`); private helpers use `self._uow.<repo>` but never open the context or commit; use `flush()` mid-handler when a DB-generated value is needed before later inserts. An optional hardening is to re-raise connection-class driver errors from `__aexit__` as a typed "service unavailable" (503) — see [[architecture/exception-http-mapping]].

## Trade-offs
- **Pro:** Boundary is explicit and local; side effects are ordered against the commit; rollback is guaranteed.
- **Con:** A forgotten `commit()` silently persists nothing — tests must assert the commit count.
- **Con:** One flat transaction per handler; the per-call exception leaves partial committed state that must be modelled and reconciled.

## Where this lives in the project
- Port: `src/shared/application/ports/uow.py` (`IUnitOfWork`); module port `src/users/application/ports/uow.py` (`IUserUnitOfWork`).
- Impl: `src/shared/infrastructure/db/uow.py` (`SAUnitOfWork`); `src/users/infrastructure/uow.py` (`SAUserUnitOfWork`, lazy repo per UoW).
- Session maker / engine: `src/shared/infrastructure/db/conn.py` (`autoflush=False`, `expire_on_commit=False`, asyncpg `command_timeout`).
- Per-request provider: `get_uow` in `src/users/presentation/providers.py`.
- Single-commit example: `src/users/application/handlers/register.py`; fake asserting commits: `tests/fakes/uow.py`.
- `SAUnitOfWork.commit()`/`flush()` turn an `IntegrityError` into rollback + `Conflict` (409), so a constraint violation (e.g. a race on a unique key) can't masquerade as success (`tests/shared/infrastructure/test_uow.py`). No outage→503 mapping in `__aexit__` yet.

## Cross-references
- [[architecture/di-composition-root]] — where the per-request UoW is provided.
- [[architecture/domain-first-modules]] — per-module UoW ports.
- [[architecture/split-transaction-long-job]] — the multi-commit variant for long jobs.

## History
- 2026-12-21: Ported from a sibling project's knowledge base; rewritten against this template's code.
