import asyncio

from redis.exceptions import ConnectionError as RedisConnectionError

from shared.infrastructure.events import EventHub, RedisEventPublisher


class _Redis:
    """One channel, in memory."""

    def __init__(self):
        self.queue = asyncio.Queue()

    async def publish(self, channel, message):
        self.queue.put_nowait({"data": message.encode()})

    def pubsub(self, **_):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        pass

    async def subscribe(self, channel):
        pass

    async def get_message(self, timeout):
        return await self.queue.get()


async def test_a_browser_hears_only_of_its_own_topics():
    redis = _Redis()
    hub = EventHub(redis)
    stream = hub.stream(["board:1", "user:1"])
    assert (await anext(stream)).startswith(":")

    publisher = RedisEventPublisher(redis)
    await publisher.publish(["board:2"])
    await publisher.publish(["board:1", "board:3"])

    async with asyncio.timeout(1):
        assert await anext(stream) == "data: board:1\n\n"
    await hub.aclose()


async def test_streams_end_when_the_server_stops():
    hub = EventHub(_Redis())
    stream = hub.stream(["board:1"])
    await anext(stream)

    hub.close_streams()

    async with asyncio.timeout(1):
        assert [event async for event in stream] == []
    await hub.aclose()


async def test_an_outage_does_not_fail_the_request():
    class Down:
        async def publish(self, *_):
            raise RedisConnectionError

    await RedisEventPublisher(Down()).publish(["board:1"])
