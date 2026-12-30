from typing import Protocol

from notifications.domain.repository import INotificationRepository
from shared.application.ports.uow import IUnitOfWork


class INotificationUnitOfWork(IUnitOfWork, Protocol):
    @property
    def notifications(self) -> INotificationRepository: ...
