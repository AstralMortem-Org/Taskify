from collections.abc import Sequence
from typing import Protocol

from notifications.domain.entities import Notification


class INotifier(Protocol):
    """How other modules tell people something, inside their own transaction."""

    async def add(self, notifications: Sequence[Notification]) -> None: ...
