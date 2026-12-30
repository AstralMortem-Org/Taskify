from typing import Self

from shared.infrastructure.db.uow import SAUnitOfWork
from users.application.ports.uow import IUserUnitOfWork
from users.domain.repository import IApiTokenRepository, IUserRepository
from users.infrastructure.repository import SAApiTokenRepository, SAUserRepository


class SAUserUnitOfWork(SAUnitOfWork, IUserUnitOfWork):
    _users: IUserRepository | None = None

    async def __aenter__(self) -> Self:
        self._users = None
        return await super().__aenter__()

    @property
    def users(self) -> IUserRepository:
        if self._users is None:
            self._users = SAUserRepository(self.session)
        return self._users

    @property
    def api_tokens(self) -> IApiTokenRepository:
        return SAApiTokenRepository(self.session)
