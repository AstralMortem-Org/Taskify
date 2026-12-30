from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import FoundCardResultDTO, SearchCardsQuery
from shared.application.handlers import QueryHandler


class SearchCardsQueryHandler(QueryHandler[SearchCardsQuery, list[FoundCardResultDTO]]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, query: SearchCardsQuery) -> list[FoundCardResultDTO]:
        text = query.text.strip()
        if not text and not query.my_open:
            return []
        async with self._uow:
            found = await self._uow.cards.search(
                query.user_id,
                await self._uow.workspace_roles.list_for_user(query.user_id),
                text=text,
                open_and_assigned_to=query.user_id if query.my_open else None,
                limit=query.limit,
            )
        return [FoundCardResultDTO.from_found(item) for item in found]
