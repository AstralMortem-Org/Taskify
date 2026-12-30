"""Connection-pool and event-loop gauges, sampled in the background.

``pool_connections{pool,state}`` feeds the shared stack's ``pool-exhausted``
alert (in_use / max). Sampling once a second keeps scrapes free of work.
"""

import asyncio

import redis.asyncio as aioredis
from prometheus_client import Gauge
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.pool import QueuePool

# livesum: the aggregate over gunicorn workers is the service-wide pool.
POOL_CONNECTIONS = Gauge(
    "pool_connections",
    "Connections per pool by state (in_use, max).",
    ["pool", "state"],
    multiprocess_mode="livesum",
)
EVENT_LOOP_LAG = Gauge(
    "event_loop_lag_seconds",
    "How late a 1s timer fires; sustained lag means CPU-bound work on the loop.",
    multiprocess_mode="livemax",
)


def sample_pools(engine: AsyncEngine, redis: aioredis.Redis) -> None:
    db = engine.pool
    if isinstance(db, QueuePool):
        POOL_CONNECTIONS.labels("postgres", "in_use").set(db.checkedout())
        POOL_CONNECTIONS.labels("postgres", "max").set(db.size() + db._max_overflow)
    cache = redis.connection_pool
    POOL_CONNECTIONS.labels("redis", "in_use").set(len(cache._in_use_connections))
    POOL_CONNECTIONS.labels("redis", "max").set(cache.max_connections)


async def run_runtime_sampler(
    engine: AsyncEngine, redis: aioredis.Redis, interval: float = 1.0
) -> None:
    loop = asyncio.get_running_loop()
    while True:
        started = loop.time()
        await asyncio.sleep(interval)
        EVENT_LOOP_LAG.set(max(0.0, loop.time() - started - interval))
        sample_pools(engine, redis)
