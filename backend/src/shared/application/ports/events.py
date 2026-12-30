from collections.abc import Iterable
from typing import Protocol


class IEventPublisher(Protocol):
    async def publish(self, topics: Iterable[str]) -> None:
        """Tells open browsers that something changed. Never fails: the change itself
        is already saved."""
        ...
