---
name: fixed-window-rate-limit
type: architecture
status: draft
description: Brute-force/enumeration bound for credential endpoints — fixed-window Redis counters per client IP and per target identity, counted in the handler before any lookup, identity keys hashed, exceeded → 429 via an ApplicationError.
related: ["architecture/token-revocation-cutoff", "architecture/redis-setnx-once-guard", "architecture/exception-http-mapping"]
---

# Fixed-Window Rate Limit for Credential Endpoints

## What it is
An application port `IRateLimiter.hit(action, ip, identity) -> bool` counts one attempt and says whether it is still allowed. The Redis implementation keeps two counters per action: one per client IP (loose, so an office behind one NAT isn't locked out) and one per target identity such as an email (tight — the real per-account bound). Both are always incremented, so one IP spraying many identities and many IPs hammering one identity are both bounded. The handler calls it **first**, before loading anything, and raises an `ApplicationError` mapped to 429 — so a 429 says nothing about whether the account exists.

## When to use
- Login, password reset, email/OTP confirmation — anything an attacker can guess at.
- A shared fast store (Redis) already exists and approximate limits are fine.

## When NOT to use
- Smooth per-second API throttling: a fixed window allows a 2× burst at the boundary; use a sliding window/token bucket, ideally at the proxy.
- Without a trusted client IP: behind a proxy the IP must come from forwarded headers the proxy sets (and the server must trust only that proxy), otherwise every request shares one IP.

## Structure
```python
# Redis: SET NX opens the window with its TTL; INCR keeps that TTL.
pipe.set(key, 0, nx=True, ex=window); pipe.incr(key); _, count = await pipe.execute()
return count <= limit

# handler — counted before the lookup
if not await self._rate_limiter.hit("login", cmd.client_ip, cmd.email):
    raise TooManyAttempts()                      # code mapped to 429
```
Keys: `auth:rate:<action>:<ip|id>:<sha256(lowercased identity)>` — never a raw email in Redis. Resolve the client IP at the edge (a dependency) and carry it on the command, so the handler stays HTTP-free.

## Trade-offs
- **Pro:** Two Redis round-trips per attempt, self-expiring, no cleanup.
- **Con:** An attacker can lock a victim's identity out for one window — keep windows short.
- **Con:** Fails closed if Redis is down (acceptable when the auth path already depends on it).

## Where this lives in the project
- **Not yet implemented in this template.** Natural callers: `src/users/application/handlers/login.py`, `request_password_reset.py`, `confirm_password_reset.py`, `request_email_verification.py`.
- When adding it: port in `src/users/application/ports/`, Redis impl in `src/users/infrastructure/`, key builder in `src/users/domain/cache_keys.py`, a new `UserErrorCode` mapped to 429 in `src/users/presentation/errors.py` (the boot guard enforces the mapping), a client-IP dependency in `src/users/presentation/`, a fake in `tests/fakes/`. Behind a proxy, set gunicorn's `FORWARDED_ALLOW_IPS` (`gunicorn.conf.py`).

## Cross-references
- [[architecture/token-revocation-cutoff]] — the other Redis-backed auth control.
- [[architecture/redis-setnx-once-guard]] — the SET NX / INCR primitives.
- [[architecture/exception-http-mapping]] — mapping the new code to 429.

## History
- 2026-12-21: Ported from a sibling project's knowledge base; generic pattern, not yet implemented here.
