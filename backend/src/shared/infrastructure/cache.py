from typing import Any

import redis.asyncio as aioredis

from shared.application.ports.cache import ICacheClient
from shared.infrastructure.serializers import OrjsonSerializer


class RedisCache(ICacheClient):
    def __init__(self, client: aioredis.Redis, key_prefix: str = ""):
        self._client = client
        self._prefix = key_prefix

    async def get(self, key: str) -> Any:
        return await self._client.get(self._prefix + key)

    async def set(self, key: str, value: Any, ttl: int | None) -> None:
        raw = OrjsonSerializer.dumps(value)
        await self._client.set(self._prefix + key, raw, ex=ttl)

    async def delete(self, key: str) -> None:
        await self._client.delete(self._prefix + key)

    async def exists(self, key: str) -> bool:
        return bool(await self._client.exists(self._prefix + key))

    async def upsert(self, key: str, value: Any, ttl: int | None) -> bool:
        raw = OrjsonSerializer.dumps(value)
        return bool(await self._client.set(self._prefix + key, raw, nx=True, ex=ttl))
