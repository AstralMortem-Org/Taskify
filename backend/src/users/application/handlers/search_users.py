from shared.application.handlers import QueryHandler
from users.application.ports.uow import IUserUnitOfWork
from users.application.queries import SearchUsersQuery, UserSummaryResultDTO

SEARCH_LIMIT = 10


class SearchUsersQueryHandler(
    QueryHandler[SearchUsersQuery, list[UserSummaryResultDTO]]
):
    def __init__(self, uow: IUserUnitOfWork):
        self._uow = uow

    async def handle(self, query: SearchUsersQuery) -> list[UserSummaryResultDTO]:
        async with self._uow:
            users = await self._uow.users.search(
                query.text, exclude=query.user_id, limit=SEARCH_LIMIT
            )
        return [UserSummaryResultDTO.from_entity(user) for user in users]
