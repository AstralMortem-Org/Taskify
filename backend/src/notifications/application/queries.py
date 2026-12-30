from dataclasses import dataclass

from notifications.domain.entities import Notification
from shared.application.queries import Query, QueryResultDTO
from users.application.queries import UserSummaryResultDTO
from users.domain.ids import UserID


@dataclass(slots=True, frozen=True)
class ListNotificationsQuery(Query):
    user_id: UserID


@dataclass(slots=True, frozen=True)
class NotificationResultDTO(QueryResultDTO):
    notification: Notification
    actor: UserSummaryResultDTO | None


@dataclass(slots=True, frozen=True)
class NotificationsResultDTO(QueryResultDTO):
    items: list[NotificationResultDTO]
    unread: int  # may be more than there are items
