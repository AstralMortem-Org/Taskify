from datetime import datetime

import redis.asyncio as aioredis

from users.application.ports.token_denylist import IRefreshTokenDenylist
from users.domain import cache_keys
from users.domain.ids import UserID


class RedisRefreshTokenDenylist(IRefreshTokenDenylist):
    def __init__(self, redis_client: aioredis.Redis, key_prefix: str = "") -> None:
        self._redis = redis_client
        self._prefix = key_prefix

    async def revoke(self, token: str, ttl_seconds: int) -> None:
        # TTL = the token's remaining life, so the entry self-expires exactly when
        # the token would stop working anyway.
        await self._redis.set(
            self._prefix + cache_keys.refresh_denylist_key(token), "1", ex=ttl_seconds
        )

    async def is_revoked(self, token: str) -> bool:
        return bool(
            await self._redis.exists(
                self._prefix + cache_keys.refresh_denylist_key(token)
            )
        )

    async def revoke_user_tokens_before(
        self, user_id: UserID, cutoff: datetime, ttl_seconds: int
    ) -> None:
        await self._redis.set(
            self._prefix + cache_keys.user_tokens_revoked_before_key(user_id),
            str(cutoff.timestamp()),
            ex=ttl_seconds,
        )

    async def is_user_revoked(self, user_id: UserID, issued_at: datetime) -> bool:
        raw = await self._redis.get(
            self._prefix + cache_keys.user_tokens_revoked_before_key(user_id)
        )
        if raw is None:
            return False
        cutoff = float(raw.decode() if isinstance(raw, bytes) else raw)
        return issued_at.timestamp() < cutoff
