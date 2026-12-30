import asyncio
import contextlib
from collections.abc import AsyncIterator, Collection, Iterable

import redis.asyncio as aioredis
from redis.exceptions import RedisError

from shared.application.ports.events import IEventPublisher
from shared.infrastructure.observability import get_logger

logger = get_logger("events")

_CHANNEL = "taskify:events"  # pub/sub ignores Redis database numbers
_HEARTBEAT = 20  # seconds; below the idle timeout of any proxy
# Clients reconnect with a fresh token, so lost access does not last longer.
_LIFETIME = 15 * 60


class RedisEventPublisher(IEventPublisher):
    def __init__(self, client: aioredis.Redis, key_prefix: str = ""):
        self._client = client
        self._channel = key_prefix + _CHANNEL

    async def publish(self, topics: Iterable[str]) -> None:
        message = "\n".join(topics)
        if not message:
            return
        try:
            await self._client.publish(self._channel, message)
        except (RedisError, OSError) as exc:
            logger.warning("events.publish_failed", error=str(exc))


class _Subscriber:
    def __init__(self, topics: Collection[str]):
        self.topics = frozenset(topics)
        self.changed: set[str] = set()
        self.wake = asyncio.Event()

    def tell(self, topics: Iterable[str]) -> None:
        if news := self.topics.intersection(topics):
            self.changed |= news
            self.wake.set()


class EventHub:
    """Passes events from Redis on to the browsers connected to this process. All of
    them share one Redis connection."""

    def __init__(self, client: aioredis.Redis, key_prefix: str = ""):
        self._client = client
        self._channel = key_prefix + _CHANNEL
        self._subscribers: set[_Subscriber] = set()
        self._listener: asyncio.Task[None] | None = None
        self._ready = asyncio.Event()
        self._closing = False

    async def stream(self, topics: Collection[str]) -> AsyncIterator[str]:
        """Server-sent events, each naming a topic that changed."""
        if self._listener is None:
            self._listener = asyncio.create_task(self._listen())
        loop = asyncio.get_running_loop()
        until = loop.time() + _LIFETIME
        subscriber = _Subscriber(topics)
        self._subscribers.add(subscriber)
        try:
            await self._ready.wait()
            yield ": connected\n\n"
            while not self._closing and (left := until - loop.time()) > 0:
                try:
                    async with asyncio.timeout(min(_HEARTBEAT, left)):
                        await subscriber.wake.wait()
                except TimeoutError:
                    yield ": ping\n\n"
                    continue
                subscriber.wake.clear()
                changed, subscriber.changed = subscriber.changed, set()
                for topic in changed:
                    yield f"data: {topic}\n\n"
        finally:
            self._subscribers.discard(subscriber)

    def close_streams(self) -> None:
        """The server waits for open responses when it stops, so end them first."""
        self._closing = True
        self._ready.set()
        for subscriber in self._subscribers:
            subscriber.wake.set()

    async def aclose(self) -> None:
        self.close_streams()
        if self._listener is not None:
            self._listener.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._listener

    async def _listen(self) -> None:
        while True:
            try:
                async with self._client.pubsub(ignore_subscribe_messages=True) as redis:
                    await redis.subscribe(self._channel)
                    if self._ready.is_set():
                        self._tell_everybody()  # something may have been missed
                    self._ready.set()
                    while True:
                        message = await redis.get_message(timeout=30)
                        if message is not None:
                            topics = message["data"].decode().split("\n")
                            for subscriber in self._subscribers:
                                subscriber.tell(topics)
            except (RedisError, OSError) as exc:
                logger.warning("events.listener_failed", error=str(exc))
                await asyncio.sleep(2)

    def _tell_everybody(self) -> None:
        for subscriber in self._subscribers:
            subscriber.tell(subscriber.topics)
