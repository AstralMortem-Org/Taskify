import uuid
from datetime import datetime

from notifications.application.commands import MarkReadCommand
from notifications.application.queries import (
    NotificationResultDTO,
    NotificationsResultDTO,
)
from notifications.domain.enums import NotificationKind
from notifications.domain.ids import NotificationID
from shared.presentation.http.schemas import Schema
from users.domain.ids import UserID
from users.presentation.schemas import UserSummaryResponse


class NotificationResponse(Schema):
    id: uuid.UUID
    kind: NotificationKind
    actor: UserSummaryResponse | None
    text: str
    link: str
    created_at: datetime
    is_read: bool

    @classmethod
    def from_dto(cls, dto: NotificationResultDTO) -> NotificationResponse:
        item = dto.notification
        return cls(
            id=item.id.value,
            kind=item.kind,
            actor=UserSummaryResponse.from_dto(dto.actor) if dto.actor else None,
            text=item.text,
            link=item.link,
            created_at=item.created_at,
            is_read=item.read_at is not None,
        )


class NotificationsResponse(Schema):
    items: list[NotificationResponse]
    unread: int

    @classmethod
    def from_dto(cls, dto: NotificationsResultDTO) -> NotificationsResponse:
        return cls(
            items=[NotificationResponse.from_dto(item) for item in dto.items],
            unread=dto.unread,
        )


class MarkReadRequest(Schema):
    ids: list[uuid.UUID] | None = None  # null: all of them

    def to_dto(self, user_id: UserID) -> MarkReadCommand:
        ids = None if self.ids is None else [NotificationID(id) for id in self.ids]
        return MarkReadCommand(user_id=user_id, ids=ids)
