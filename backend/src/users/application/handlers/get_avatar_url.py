from shared.application.handlers import QueryHandler
from shared.application.ports.storage import IStorage
from shared.domain.storage import MediaKey
from users.application.exceptions import AvatarNotFound
from users.application.ports.uow import IUserUnitOfWork
from users.application.queries import GetAvatarUrlQuery


class GetAvatarUrlQueryHandler(QueryHandler[GetAvatarUrlQuery, str]):
    def __init__(self, uow: IUserUnitOfWork, storage: IStorage):
        self._uow = uow
        self._storage = storage

    async def handle(self, query: GetAvatarUrlQuery) -> str:
        async with self._uow:
            user = await self._uow.users.get(query.user_id)
        if user is None or user.avatar is None:
            raise AvatarNotFound({"user_id": str(query.user_id)})
        return await self._storage.create_download_url(MediaKey(user.avatar))
