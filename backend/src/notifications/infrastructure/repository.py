from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import delete, func, select, tuple_, update
from sqlalchemy.ext.asyncio import AsyncSession

from notifications.application.ports.notifier import INotifier
from notifications.domain.entities import Notification
from notifications.domain.enums import NotificationKind
from notifications.domain.ids import NotificationID
from notifications.domain.repository import INotificationRepository
from notifications.infrastructure.orm import NotificationORM
from shared.domain import clock
from users.domain.ids import UserID

# An unread one of these gives way to the next about the same subject: somebody who
# drags a card around or keeps saving it should not fill the list.
_REPLACED = (NotificationKind.EDITED, NotificationKind.MOVED)


def _to_entity(row: NotificationORM) -> Notification:
    return Notification(
        id=NotificationID(row.id),
        user_id=UserID(row.user_id),
        kind=NotificationKind(row.kind),
        actor_id=UserID(row.actor_id) if row.actor_id else None,
        subject_id=row.subject_id,
        text=row.text,
        link=row.link,
        created_at=row.created_at,
        read_at=row.read_at,
    )


class SANotifier(INotifier):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def add(self, notifications: Sequence[Notification]) -> None:
        replaced = [
            (item.user_id.value, item.subject_id, item.kind)
            for item in notifications
            if item.kind in _REPLACED
        ]
        if replaced:
            await self._session.execute(
                delete(NotificationORM).where(
                    tuple_(
                        NotificationORM.user_id,
                        NotificationORM.subject_id,
                        NotificationORM.kind,
                    ).in_(replaced),
                    NotificationORM.read_at.is_(None),
                )
            )
        self._session.add_all(
            NotificationORM(
                id=item.id.value,
                user_id=item.user_id.value,
                kind=item.kind,
                actor_id=item.actor_id.value if item.actor_id else None,
                subject_id=item.subject_id,
                text=item.text,
                link=item.link,
                created_at=item.created_at,
            )
            for item in notifications
        )


class SANotificationRepository(INotificationRepository):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def list_latest(self, user_id: UserID, limit: int) -> list[Notification]:
        rows = await self._session.scalars(
            select(NotificationORM)
            .where(NotificationORM.user_id == user_id.value)
            .order_by(NotificationORM.created_at.desc())
            .limit(limit)
        )
        return [_to_entity(row) for row in rows]

    async def count_unread(self, user_id: UserID) -> int:
        count = await self._session.scalar(
            select(func.count()).where(
                NotificationORM.user_id == user_id.value,
                NotificationORM.read_at.is_(None),
            )
        )
        return count or 0

    async def mark_read(
        self, user_id: UserID, ids: Sequence[NotificationID] | None
    ) -> None:
        stmt = (
            update(NotificationORM)
            .where(
                NotificationORM.user_id == user_id.value,
                NotificationORM.read_at.is_(None),
            )
            .values(read_at=clock.now())
        )
        if ids is not None:
            stmt = stmt.where(NotificationORM.id.in_([id.value for id in ids]))
        await self._session.execute(stmt)

    async def claim_for_email(
        self, *, created_before: datetime, limit: int
    ) -> list[Notification]:
        due = (
            select(NotificationORM.id)
            .where(
                NotificationORM.read_at.is_(None),
                NotificationORM.emailed_at.is_(None),
                NotificationORM.created_at < created_before,
            )
            .order_by(NotificationORM.created_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        rows = await self._session.scalars(
            update(NotificationORM)
            .where(NotificationORM.id.in_(due.scalar_subquery()))
            .values(emailed_at=clock.now())
            .returning(NotificationORM)
        )
        return sorted(map(_to_entity, rows), key=lambda item: item.created_at)
