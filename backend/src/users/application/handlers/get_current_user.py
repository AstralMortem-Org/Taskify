from shared.application.handlers import QueryHandler
from users.application.exceptions import UserNotFound
from users.application.ports.uow import IUserUnitOfWork
from users.application.queries import GetCurrentUserQuery, UserResultDTO
from users.domain.entities import User
from users.domain.ids import UserID


class GetCurrentUserQueryHandler(QueryHandler[GetCurrentUserQuery, UserResultDTO]):
    def __init__(self, uow: IUserUnitOfWork):
        self._uow = uow

    async def handle(self, query: GetCurrentUserQuery) -> UserResultDTO:
        async with self._uow:
            user = await self._get_user(query.user_id)
        return UserResultDTO.from_entity(user)

    async def _get_user(self, uid: UserID) -> User:
        user = await self._uow.users.get(uid)
        if user is None:
            raise UserNotFound({"user_id": str(uid.value)})
        return user
