from typing import Any

import redis.asyncio as aioredis

from shared.application.ports.cache import ICacheClient
from shared.infrastructure.serializers import OrjsonSerializer


class RedisCache(ICacheClient):
    def __init__(self, client: aioredis.Redis):
        self._client = client

    async def get(self, key: str) -> Any:
        return await self._client.get(key)

    async def set(self, key: str, value: Any, ttl: int | None) -> None:
        raw = OrjsonSerializer.dumps(value)
        await self._client.set(key, raw, ex=ttl)

    async def delete(self, key: str) -> None:
        await self._client.delete(key)

    async def exists(self, key: str) -> bool:
        return bool(await self._client.exists(key))

    async def upsert(self, key: str, value: Any, ttl: int | None) -> bool:
        raw = OrjsonSerializer.dumps(value)
        return bool(await self._client.set(key, raw, nx=True, ex=ttl))
