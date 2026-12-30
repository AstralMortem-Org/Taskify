import asyncio
from collections.abc import AsyncIterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import AsyncExitStack, asynccontextmanager
from dataclasses import dataclass
from typing import Any

import aioboto3  # type: ignore[import-untyped]
import httpx
import redis.asyncio as aioredis
from aiobotocore.config import AioConfig  # type: ignore[import-untyped]
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from shared.infrastructure.config import Config, get_config
from shared.infrastructure.db.conn import new_engine, new_session_maker
from shared.infrastructure.events import EventHub
from shared.infrastructure.observability import (
    instrument_runtime,
    instrument_sqlalchemy,
)

_container: Container | None = None


@dataclass(slots=True)
class Container:
    config: Config
    httpx_client: httpx.AsyncClient
    engine: AsyncEngine
    session_maker: async_sessionmaker[AsyncSession]
    redis_client: aioredis.Redis
    events: EventHub
    # None when STORAGE__BUCKET is unset.
    s3_client: Any | None
    executor: ThreadPoolExecutor


def get_container() -> Container:
    if _container is None:
        raise RuntimeError("Application container is not initialized")
    return _container


def set_container(container: Container) -> None:
    global _container
    _container = container


def reset_container() -> None:
    global _container
    _container = None


@asynccontextmanager
async def create_redis(config: Config) -> AsyncIterator[aioredis.Redis]:
    # Blocking pool: callers wait for a free connection instead of failing fast.
    pool = aioredis.BlockingConnectionPool.from_url(
        str(config.cache.redis_url),
        max_connections=config.cache.max_connections,
        timeout=config.cache.socket_timeout,
        socket_timeout=config.cache.socket_timeout,
        socket_connect_timeout=config.cache.connect_timeout,
        health_check_interval=30,
    )
    redis = aioredis.Redis.from_pool(pool)
    try:
        yield redis
    finally:
        await redis.aclose()


@asynccontextmanager
async def create_httpx_client(config: Config) -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(
        timeout=config.http.timeout,
        limits=httpx.Limits(
            max_connections=config.http.max_connections,
            max_keepalive_connections=config.http.max_keepalive,
        ),
    ) as client:
        yield client


async def create_s3_client(config: Config, stack: AsyncExitStack) -> Any | None:
    """One long-lived client per process: its connection pool is reused across calls."""
    storage = config.storage
    if not storage.bucket:
        return None
    session = aioboto3.Session(
        aws_access_key_id=storage.access_key and storage.access_key.get_secret_value(),
        aws_secret_access_key=storage.secret_key
        and storage.secret_key.get_secret_value(),
    )
    return await stack.enter_async_context(
        session.client(
            "s3",
            region_name=storage.region,
            endpoint_url=storage.endpoint_url,
            config=AioConfig(max_pool_connections=storage.max_pool_connections),
        )
    )


@asynccontextmanager
async def create_container(*, for_worker: bool = False) -> AsyncIterator[Container]:
    config = get_config()
    db = config.database
    engine = new_engine(
        db,
        application_name=config.observability.service_name,
        pool_size=db.worker_pool_size if for_worker else None,
        max_overflow=0 if for_worker else None,
    )
    session_maker = new_session_maker(engine)

    # Bounded default executor for asyncio.to_thread (password hashing, blocking SDKs).
    executor = ThreadPoolExecutor(
        max_workers=config.app.threadpool_size, thread_name_prefix="app"
    )
    asyncio.get_running_loop().set_default_executor(executor)

    # Instrument runtime clients now that the engine and process-wide HTTP/Redis
    # clients exist. No-op unless tracing is enabled.
    instrument_sqlalchemy(engine.sync_engine)
    instrument_runtime(config)

    async with AsyncExitStack() as stack:
        stack.callback(executor.shutdown, wait=False)
        stack.push_async_callback(engine.dispose)
        httpx_client = await stack.enter_async_context(create_httpx_client(config))
        redis_client = await stack.enter_async_context(create_redis(config))
        events = EventHub(redis_client, config.cache.redis_key_prefix)
        stack.push_async_callback(events.aclose)
        s3_client = await create_s3_client(config, stack)
        yield Container(
            config=config,
            httpx_client=httpx_client,
            engine=engine,
            session_maker=session_maker,
            redis_client=redis_client,
            events=events,
            s3_client=s3_client,
            executor=executor,
        )
