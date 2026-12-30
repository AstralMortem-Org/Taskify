import redis.asyncio as aioredis
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from health.application.ports import IHealthProbe


class HealthProbe(IHealthProbe):
    def __init__(self, engine: AsyncEngine, redis_client: aioredis.Redis) -> None:
        self._engine = engine
        self._redis = redis_client

    async def check_database(self) -> bool:
        # A probe reports "down" instead of raising — a dependency being
        # unreachable is the answer, not an error to propagate.
        try:
            async with self._engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return True
        except SQLAlchemyError:
            return False

    async def check_cache(self) -> bool:
        try:
            return bool(await self._redis.ping())
        except RedisError:
            return False
