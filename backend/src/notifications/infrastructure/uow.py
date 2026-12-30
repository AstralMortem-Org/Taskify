from typing import Self

from notifications.application.ports.uow import INotificationUnitOfWork
from notifications.infrastructure.repository import SANotificationRepository
from shared.infrastructure.db.uow import SAUnitOfWork


class SANotificationUnitOfWork(SAUnitOfWork, INotificationUnitOfWork):
    async def __aenter__(self) -> Self:
        await super().__aenter__()
        self._notifications = SANotificationRepository(self.session)
        return self

    @property
    def notifications(self) -> SANotificationRepository:
        return self._notifications
