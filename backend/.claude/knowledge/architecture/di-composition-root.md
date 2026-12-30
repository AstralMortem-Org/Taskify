---
name: di-composition-root
type: architecture
status: current
description: FastAPI DI as a composition root — a process-wide client container built once per process, shared providers exported as typed Annotated[Port, Depends(provider)] aliases, per-module providers.py that assemble handlers from those aliases; request-scoped objects (UoW, handlers) built fresh, caching only for expensive singletons.
related: ["architecture/unit-of-work-transactions", "architecture/fastapi-di-outside-http", "architecture/domain-first-modules", "architecture/connection-pool-budget"]
---

# Typed-Alias Composition Root + Per-Module Provider Factories

## What it is
Long-lived clients (DB engine + session maker, Redis, HTTP, object storage, executor) live in one **container** dataclass that an async context manager builds once per process — the web lifespan and each worker process enter it. Providers read the container and return **ports**, exported as `Annotated[IPort, Depends(provider)]` type aliases. Each module has a `providers.py` that turns those aliases into fully wired handlers, exported as `Annotated[Handler, Depends(factory)]` for its endpoints. Endpoints never see a concrete class. The trade-off: every dependency is declared twice (provider + alias), which is verbose, but typing is complete and there is exactly one swap point per dependency.

## When to use
- FastAPI (function-based `Depends`) with handlers built from Protocol-typed collaborators.
- You want one greppable place where each external client is constructed, and an easy real-vs-fake switch.
- Handlers are cheap and per-request; only genuinely expensive resources are process singletons.

## When NOT to use
- A DI container already autowires by type — hand-written factories on top duplicate it.
- So few dependencies that inline construction in the endpoint is clearer.

## Structure
```python
# shared wiring — container + shared ports
ContainerDep = Annotated[Container, Depends(get_container)]   # module-global, set by lifespan / worker
async def get_cache(container: ContainerDep): return RedisCache(container.redis_client)
CacheDep = Annotated[ICacheClient, Depends(get_cache)]

# <module>/presentation/providers.py — adapters, then handlers
async def get_uow(container: ContainerDep): return SAModuleUnitOfWork(container.session_maker)
UOWDep = Annotated[IModuleUnitOfWork, Depends(get_uow)]

@cache                                              # expensive + stateless: build once per process
def _hasher(rounds: int) -> Hasher: return Hasher(rounds)

async def do_thing_handler(uow: UOWDep, cache: CacheDep): return DoThingHandler(uow, cache)
DoThingHandlerDep = Annotated[DoThingHandler, Depends(do_thing_handler)]

# endpoint
async def endpoint(body: Schema, handler: DoThingHandlerDep): return await handler.handle(body.to_command())
```
Rules: cache only singletons (config via `@lru_cache`, a costly stateless adapter via `@cache`); UoW and handlers are built per request. Providers depend on the container, never on `Request`/`app.state`, so the same graph resolves outside HTTP ([[architecture/fastapi-di-outside-http]]). `get_container()` raises if the lifespan did not run — fail fast instead of `None` errors deep in a handler. Real/fake swaps by environment belong in the provider (e.g. a console email sender in dev).

## Trade-offs
- **Pro:** One swap point per dependency; fully typed; handlers take Protocols, so tests build them with fakes and no framework.
- **Con:** Provider + alias boilerplate for every dependency.
- **Con:** Wiring depends on the lifespan / worker bootstrap having populated the container (mitigated by fail-fast).

## Where this lives in the project
- Container: `src/shared/infrastructure/container.py` (`Container`, `create_container`, `get_container`/`set_container`/`reset_container`).
- Entered by: `src/shared/presentation/http/lifespan.py` (web) and `src/shared/infrastructure/celery/runtime.py` (`CeleryRuntime`, per Celery child).
- Shared aliases: `src/shared/presentation/http/wiring.py` (`ContainerDep`, `ConfigDep`, `CacheDep`, `EmailSenderDep`).
- Module factories: `src/users/presentation/providers.py` (`UOWDep`, `TokensDep`, `HasherDep` via `@cache`, one `*HandlerDep` per use case); `src/health/presentation/providers.py`.
- Config singleton: `get_config` (`@lru_cache`) in `src/shared/infrastructure/config.py`.

## Cross-references
- [[architecture/unit-of-work-transactions]] — the per-request UoW provided here.
- [[architecture/fastapi-di-outside-http]] — reusing this graph from Celery tasks.
- [[architecture/domain-first-modules]] — why factories live per module.
- [[architecture/connection-pool-budget]] — sizing the clients in the container.

## History
- 2026-12-21: Ported from a sibling project's knowledge base; rewritten against this template's code.
