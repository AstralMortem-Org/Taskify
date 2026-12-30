from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from notifications.domain.entities import Notification
from notifications.domain.ids import NotificationID
from users.domain.ids import UserID


class INotificationRepository(Protocol):
    async def list_latest(self, user_id: UserID, limit: int) -> list[Notification]: ...
    async def count_unread(self, user_id: UserID) -> int: ...
    async def mark_read(
        self, user_id: UserID, ids: Sequence[NotificationID] | None
    ) -> None:
        """All of them when ``ids`` is None."""
        ...

    async def claim_for_email(
        self, *, created_before: datetime, limit: int
    ) -> list[Notification]:
        """Unread ones not claimed yet, oldest first. No other caller gets them again."""
        ...
