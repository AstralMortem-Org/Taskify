import asyncio
import contextlib
from contextlib import asynccontextmanager

from fastapi import FastAPI

from shared.infrastructure.container import (
    create_container,
    reset_container,
    set_container,
)
from shared.infrastructure.observability import shutdown_tracing
from shared.infrastructure.observability.pools import run_runtime_sampler


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with create_container() as container:
        set_container(container)
        app.state.container = container
        sampler = None
        if container.config.observability.metrics_enabled:
            sampler = asyncio.create_task(
                run_runtime_sampler(container.engine, container.redis_client)
            )
        try:
            yield
        finally:
            if sampler is not None:
                sampler.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await sampler
            reset_container()
            shutdown_tracing()
