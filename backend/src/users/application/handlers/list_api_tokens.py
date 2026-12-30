from shared.application.handlers import QueryHandler
from users.application.ports.uow import IUserUnitOfWork
from users.application.queries import ApiTokenResultDTO, ListApiTokensQuery


class ListApiTokensQueryHandler(
    QueryHandler[ListApiTokensQuery, list[ApiTokenResultDTO]]
):
    def __init__(self, uow: IUserUnitOfWork):
        self._uow = uow

    async def handle(self, query: ListApiTokensQuery) -> list[ApiTokenResultDTO]:
        async with self._uow:
            tokens = await self._uow.api_tokens.list_by_user(query.user_id)
        return [ApiTokenResultDTO.from_entity(token) for token in tokens]
