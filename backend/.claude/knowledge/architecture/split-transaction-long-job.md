---
name: split-transaction-long-job
type: architecture
status: draft
description: Background job calling slow external services with no DB transaction open — claim under a row lock and commit, do the work, re-lock and persist only if still running — plus redelivery detection, a time budget below the worker limit, and a stale-job sweeper with separate queued/running cutoffs.
related: ["architecture/unit-of-work-transactions", "architecture/fastapi-di-outside-http", "architecture/redis-setnx-once-guard"]
---

# Split-Transaction Long-Running Job

## What it is
A worker handler for a seconds-to-minutes job against external services uses three short transactions instead of one long one:
1. **Claim:** `SELECT … FOR UPDATE` the job. Finished → return. Already `running` → this is a redelivered message after a crash: fail it. Otherwise mark `running` and commit.
2. **Work:** load context in a read-only UoW, then call the external services with **no transaction open**.
3. **Persist:** re-lock the job. If it is no longer `running` (cancelled or timed out meanwhile), discard the results. Otherwise write results, mark succeeded, commit. Any error is recorded as a failure in its own commit.

A scheduled sweeper fails jobs stuck past a timeout, with two cutoffs: `running` past the run timeout, and `queued` past a much longer queued timeout (a backlog is not a hang; it must exceed the broker's visibility timeout). This is the deliberate exception to "one commit per use case". The trade-off: more states to reason about, in exchange for never holding locks or connections across slow network calls.

## When to use
- The job calls LLMs, OCR, parsers or third-party APIs that take seconds to minutes.
- The job can be cancelled or superseded while it runs.
- The broker acks late (redelivery after a worker crash is possible).

## When NOT to use
- The work is fast and purely in the DB — use a normal single-commit handler.
- You need exactly-once external side effects — add idempotency keys or an outbox; this protects only the DB side.
- Request-path code — dispatch to a worker after the commit instead.

## Structure
```python
async def handle(self, cmd):
    async with self._uow:                                    # 1. claim
        job = await self._uow.jobs.get_for_update(cmd.job_id)
        if job.is_finished: return result(job)
        if job.is_running: return await self._fail(job, "worker_interrupted")
        job.start(); await self._uow.jobs.update(job); await self._uow.commit()
    try:
        async with self._uow: ctx = await self._load_context(job)   # read only, no commit
        async with asyncio.timeout(self._budget):            # below the worker's time limit
            outcome = await self._process(ctx)               # 2. external calls, no tx
        return await self._persist(job.id, outcome)          # 3. re-lock, still running?, write, commit
    except TimeoutError:
        return await self._record_failure(job.id, "timed_out")
    except (ApplicationError, DomainError) as exc:
        return await self._record_failure(job.id, describe(exc))
    except Exception:
        await self._record_failure(job.id, "internal_error"); raise
```
Guard the persist step against destructive outcomes: if every sub-step failed, fail the job and keep previous results instead of replacing them with nothing. Re-check under the persist lock any precondition that can change meanwhile. Run one reserved task per worker process (`worker_prefetch_multiplier=1`) so a long job doesn't hold others hostage, and keep the time limit below the broker's redelivery timeout.

## Trade-offs
- **Pro:** No long transactions or lock contention; cancellation takes effect immediately; crash-safe via sweeper + redelivery check.
- **Con:** Work is lost (and paid for) if the job is cancelled mid-flight.
- **Con:** Context loaded at claim time may be stale — re-read what you mutate in the persist step.

## Where this lives in the project
- **Not yet implemented in this template** (no Celery tasks or job entities exist).
- Building blocks present: `task_acks_late=True` and `task_reject_on_worker_lost=True` in `src/worker.py` (so redelivery happens — the claim step must handle it); per-child container and event loop in `src/shared/infrastructure/celery/runtime.py`; DI bridge `src/shared/infrastructure/celery/di.py`; a tiny worker DB pool (`DATABASE__WORKER_POOL_SIZE`). Missing: a `get_for_update` repository method, `worker_prefetch_multiplier=1`, beat schedule for the sweeper.

## Cross-references
- [[architecture/unit-of-work-transactions]] — the single-commit rule this deliberately breaks.
- [[architecture/fastapi-di-outside-http]] — how the task gets its handler.
- [[architecture/redis-setnx-once-guard]] — the lighter, non-durable dedup alternative.

## History
- 2026-12-21: Ported from a sibling project's knowledge base; generic pattern, not yet implemented here.
