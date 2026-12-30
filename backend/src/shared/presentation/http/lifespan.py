import asyncio
import contextlib
import signal
import threading
from contextlib import asynccontextmanager
from types import FrameType

from fastapi import FastAPI

from shared.infrastructure.container import (
    create_container,
    reset_container,
    set_container,
)
from shared.infrastructure.events import EventHub
from shared.infrastructure.observability import shutdown_tracing
from shared.infrastructure.observability.pools import run_runtime_sampler


def _end_streams_on_sigterm(events: EventHub) -> None:
    """The lifespan ends only after all responses have, so an open event stream would
    hold up every deploy until the server gives up waiting."""
    handler = signal.getsignal(signal.SIGTERM)  # the server's own
    if threading.current_thread() is not threading.main_thread() or not callable(
        handler
    ):
        return
    loop = asyncio.get_running_loop()

    def handle(signum: int, frame: FrameType | None) -> None:
        loop.call_soon_threadsafe(events.close_streams)
        handler(signum, frame)

    signal.signal(signal.SIGTERM, handle)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with create_container() as container:
        set_container(container)
        app.state.container = container
        _end_streams_on_sigterm(container.events)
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
