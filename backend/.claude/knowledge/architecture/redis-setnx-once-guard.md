---
name: redis-setnx-once-guard
type: architecture
status: draft
description: Atomic Redis SET NX EX as a per-(actor, period) "do this exactly once" guard for idempotent scheduled actions, with a compensating delete so a failed action can be retried, marker-derived window gates, and sibling primitives (token-checked mutex, Lua compare-and-set, INCR-then-check counters).
related: ["architecture/fixed-window-rate-limit", "architecture/split-transaction-long-job"]
---

# Redis SET-NX Once-Guard with Compensation

## What it is
A recurring job must act **once per (actor, period)** — send each user one digest a day, run each account's nightly rollup — while its trigger is at-least-once (redelivered messages, two workers, a boot fan-out overlapping the schedule). The guard is a single atomic `SET key value NX EX ttl`: the key encodes actor and period (`…:{actor_id}:{YYYYMMDD}:done`), only the first caller gets `True`, everyone else no-ops. The TTL is a little longer than the period, so old keys expire on their own and adjacent periods never collide. Two refinements: **compensation** — if the real action fails after winning the guard, delete the marker so the retry can reclaim it (the guard is a claim, not a receipt); and a **marker-derived window gate** — "active" iff `opened(period)` exists and `closed(period)` does not, which needs no wall-clock math and survives schedule drift.

## When to use
- A scheduled action must be idempotent across redelivery and concurrent workers, and the target has no idempotency key of its own.
- The "already done?" state is cheap, short-lived and periodic — not durable business data.

## When NOT to use
- The decision must be durable/auditable or commit atomically with DB work — use a unique constraint or `SELECT … FOR UPDATE`.
- The external system offers an idempotency key — use it.
- You need exactly-once *effects* under all failures — this gives at-most-once *attempts per period*, converging via compensation + retry, not 2-phase atomicity.

## Structure
```python
class OncePerPeriodGate:
    TTL = 30 * 3600                               # > one daily period; self-expiring
    async def try_claim(self, actor, now) -> bool:
        return await redis.set(key(actor, now), "1", nx=True, ex=self.TTL)
    async def release(self, actor, now) -> None:  # compensation
        await redis.delete(key(actor, now))

for actor in actors:
    if not await gate.try_claim(actor.id, now): continue      # already done this period
    try:
        await external.act(actor)
    except ExternalError:
        await gate.release(actor.id, now)                     # let a retry reclaim it
```
Sibling primitives on the same store:
- **Mutex:** `SET NX EX` with a random per-holder token, released by a Lua compare-and-delete, so a holder whose TTL lapsed cannot delete the next holder's lock.
- **Compare-and-set:** Lua `if GET == expected then SET … EX` — rotate a single-use value (e.g. a session's current token id) so two concurrent rotations can't both win. Use it instead of get-compare-set whenever the value is a credential.
- **Counters with a cap:** `INCR` (TTL on first hit) then check, `DECR` on over-cap — never check-then-increment.

## Trade-offs
- **Pro:** One atomic round-trip, no schema, no reaper; the window gate needs no clock arithmetic.
- **Con:** Not durable — a Redis flush loses guards (a redo, so make the action tolerate repeats).
- **Con:** If the process dies after acting but can't reach Redis to release on failure, the action is skipped until the next period.

## Where this lives in the project
- **Not yet used in this template** (no scheduled tasks exist).
- The primitive is available: `ICacheClient.upsert(key, value, ttl)` = `SET NX EX`, returns whether this caller won (`src/shared/application/ports/cache.py`, `src/shared/infrastructure/cache.py`). There is no token-checked release or compare-and-set yet — add them to the cache port when the first mutex/rotation needs them.

## Cross-references
- [[architecture/fixed-window-rate-limit]] — another SET NX + INCR use of the same store.
- [[architecture/split-transaction-long-job]] — the durable, row-lock alternative for long jobs.

## History
- 2026-12-21: Ported from a sibling project's knowledge base; generic pattern, not yet implemented here.
