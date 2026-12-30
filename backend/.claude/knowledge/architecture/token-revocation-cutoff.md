---
name: token-revocation-cutoff
type: architecture
status: current
description: Stateless JWT "log out everywhere" via a per-user "tokens issued before T are revoked" cutoff in a TTL cache, plus a sha256-keyed per-token refresh denylist; cutoff checked on every authenticated request and on refresh; cutoff and iat must share precision (both sub-second here).
related: ["architecture/fixed-window-rate-limit", "architecture/di-composition-root"]
---

# Token Revocation by Per-User Cutoff

## What it is
JWTs can't be revoked individually without tracking each one. Instead, logout stores a per-user **cutoff timestamp** in a cache with a TTL equal to the refresh-token lifetime; any token whose `iat` is earlier is rejected. The presented refresh token is also added to a denylist under its sha256 digest with a TTL equal to its remaining life. Refresh checks both; every access-token request checks the cutoff. The trade-off: one cache read per request, in exchange for instant "log out everywhere" with O(1) storage per user.

## When to use
- Stateless JWT auth where logout, a password change or a compromise must kill all of a user's sessions.
- A fast key-value store is already on the request path.

## When NOT to use
- Per-device logout where other sessions must survive — that needs session ids in the token.
- If the cache is down the check fails open or closed — decide explicitly; if neither is acceptable, use server-side sessions.

## Structure
```python
# logout (idempotent: an invalid/expired/non-refresh token is nothing to revoke, not an error)
now = clock.now()   # iat must carry the same (sub-second) precision, or a login in the same second dies
await denylist.revoke(token, ttl=int((payload.expires_at - now).total_seconds()))
await denylist.revoke_user_tokens_before(user_id, cutoff=now, ttl=REFRESH_LIFETIME)

# auth dependency (every request)
payload = tokens.decode(bearer)
if payload.token_type is not ACCESS: raise InvalidToken
if await denylist.is_user_revoked(payload.user_id, payload.issued_at): raise InvalidToken

# refresh
if await denylist.is_revoked(refresh) or await denylist.is_user_revoked(uid, iat): raise InvalidToken
```
Keys: `auth:revoked-refresh:<sha256(token)>` (never store the raw token) and `auth:tokens-revoked-before:<user_id>`. Entries self-expire exactly when the tokens they guard would stop working anyway. Reuse the same cutoff for "password changed" and "account compromised".

## Trade-offs
- **Pro:** O(1) storage per user, no token registry, TTL-bounded.
- **Con:** All-or-nothing per user; one cache read per request.
- **Con:** Roles/claims in an access token stay stale until it expires or is refreshed.

## Where this lives in the project
- Port: `src/users/application/ports/token_denylist.py` (`IRefreshTokenDenylist`); impl `src/users/infrastructure/token_denylist.py` (`RedisRefreshTokenDenylist`); keys `src/users/domain/cache_keys.py`.
- Writers/readers: `src/users/application/handlers/logout.py`, `refresh.py`; per-request check in `src/users/presentation/security.py` (`get_token_payload`).
- Token encoding: `src/users/infrastructure/jwt_tokens.py` writes `iat` as a float timestamp (RFC 7519 NumericDate allows fractions); PyJWT would otherwise floor a `datetime` to whole seconds and a login right after a logout would compare as older than the cutoff (`tests/users/infrastructure/test_jwt_tokens.py`).
- Fake: `tests/fakes/token_denylist.py`.

## Cross-references
- [[architecture/fixed-window-rate-limit]] — the companion Redis-backed auth control.
- [[architecture/di-composition-root]] — how the denylist adapter is provided.

## History
- 2026-12-21: Ported from a sibling project's knowledge base; rewritten against this template's code.
