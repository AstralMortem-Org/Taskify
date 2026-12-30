import asyncio
from contextlib import AsyncExitStack

from shared.infrastructure.container import (
    Container,
    create_container,
    reset_container,
    set_container,
)


class CeleryRuntime:
    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self.stack = AsyncExitStack()
        self._container_bound = False

    def start(self):
        asyncio.set_event_loop(self.loop)
        container = self.loop.run_until_complete(self._start())
        set_container(container)
        self._container_bound = True

    async def _start(self) -> Container:
        await self.stack.__aenter__()
        return await self.stack.enter_async_context(create_container(for_worker=True))

    def run(self, coro):
        return self.loop.run_until_complete(coro)

    def stop(self) -> None:
        try:
            if self._container_bound:
                reset_container()
                self._container_bound = False
            self.loop.run_until_complete(self.stack.aclose())
        finally:
            self.loop.close()


runtime: CeleryRuntime | None = None


def get_runtime() -> CeleryRuntime:
    if runtime is None:
        raise RuntimeError("Celery runtime not set, unable run async function")
    return runtime


def create_runtime() -> CeleryRuntime:
    global runtime
    if runtime is None:
        runtime = CeleryRuntime()
    return runtime
