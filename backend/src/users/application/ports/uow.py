from typing import Protocol

from shared.application.ports.uow import IUnitOfWork
from users.domain.repository import IApiTokenRepository, IUserRepository


class IUserUnitOfWork(IUnitOfWork, Protocol):
    @property
    def users(self) -> IUserRepository: ...
    @property
    def api_tokens(self) -> IApiTokenRepository: ...
