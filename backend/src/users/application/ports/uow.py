from typing import Protocol

from shared.application.ports.uow import IUnitOfWork
from users.domain.repository import IUserRepository


class IUserUnitOfWork(IUnitOfWork, Protocol):
    @property
    def users(self) -> IUserRepository: ...
