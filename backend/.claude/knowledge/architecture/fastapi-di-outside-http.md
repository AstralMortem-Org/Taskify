---
name: fastapi-di-outside-http
type: architecture
status: current
description: Reuse FastAPI's Annotated[..., Depends(...)] provider graph in Celery tasks/scripts by converting it to fast_depends at decoration time and restoring the original annotations; providers read a process-wide container (not Request) so the same graph resolves in web and worker processes.
related: ["architecture/di-composition-root", "architecture/unit-of-work-transactions"]
---

# Reusing the FastAPI Dependency Graph Outside HTTP

## What it is
Handlers are wired once as FastAPI providers (`Annotated[Handler, Depends(factory)]`). Background tasks need the same handlers, but there is no request to drive FastAPI's solver. A decorator walks the target function's dependency tree, rewrites every `fastapi.params.Depends` into a `fast_depends.Depends`, lets `fast_depends.inject` capture the tree, then **restores the original annotations** on every shared provider so FastAPI still sees its own markers. Each call resolves a fresh request-scoped graph (fresh UoW, fresh handler) and runs generator teardown at the end. The trade-off: a small piece of annotation-rewriting machinery for exactly one wiring definition across every delivery mechanism.

## When to use
- FastAPI handlers assembled via `Depends` factories, plus a non-HTTP runner (Celery, CLI, cron) calling the same handlers.
- You want per-run fresh dependencies (DB session) in a worker without hand-building them.

## When NOT to use
- Providers depend on `Request`, headers or security schemes — unresolvable without a request.
- A real DI container already owns both sides.

## Structure
```python
def inject_fastapi(func):
    originals = {}
    _convert_dependency_tree(func, originals)     # recursive: fastapi Depends -> fast_depends Depends
    try:
        return fast_depends.inject(func, cast=False, cast_result=False)   # don't pydantic-validate Protocols
    finally:
        for f, ann in originals.values():         # FastAPI must still see its own markers
            f.__annotations__ = ann

# task module
@inject_fastapi
async def _run(entity_id: EntityID, handler: DoThingHandlerDep):     # same alias the endpoint uses
    await handler.handle(DoThing(entity_id=entity_id))

@worker.task(name="things.do")
def do(entity_id: str) -> None:
    get_runtime().run(_run(EntityID(entity_id)))  # one event loop per worker process
```
The container is a module-global, not a `ContextVar`: the ASGI server runs the lifespan in a separate task whose context-locals request tasks would not see, and it is process-wide anyway. In a prefork worker, each child builds its own event loop and container on `worker_process_init` and tears them down on `worker_process_shutdown`.

## Trade-offs
- **Pro:** One wiring definition for HTTP and workers; tasks stay thin and typed.
- **Pro:** Fresh request-scoped deps per run with proper teardown.
- **Con:** Mutates and restores `__annotations__` on shared functions at import time — must stay synchronous and finish before FastAPI analyses routes.
- **Con:** Extra dependency (`fast_depends`); Protocol-typed params need `cast=False`.
- **Con:** The process-global container must be set/reset explicitly in tests.

## Where this lives in the project
- Bridge: `src/shared/infrastructure/celery/di.py` (`inject_fastapi`, `_convert_dependency_tree`).
- Worker runtime: `src/shared/infrastructure/celery/runtime.py` (`CeleryRuntime`, `create_runtime`/`get_runtime`), started/stopped from `src/worker.py` signals.
- Container: `src/shared/infrastructure/container.py`.
- **No task modules yet** (`include=[]` in `src/worker.py`), so the bridge has no caller; the first task should follow the sketch above, reusing aliases from `<module>/presentation/providers.py`.

## Cross-references
- [[architecture/di-composition-root]] — the provider graph being reused.
- [[architecture/unit-of-work-transactions]] — the fresh UoW each run gets.

## History
- 2026-12-21: Ported from a sibling project's knowledge base; rewritten against this template's code.
