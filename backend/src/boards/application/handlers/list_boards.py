from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import BoardResultDTO, BoardsResultDTO, ListBoardsQuery
from shared.application.handlers import QueryHandler


class ListBoardsQueryHandler(QueryHandler[ListBoardsQuery, BoardsResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, query: ListBoardsQuery) -> BoardsResultDTO:
        async with self._uow:
            owned = await self._uow.boards.list_owned(query.user_id)
            joined = await self._uow.boards.list_joined(query.user_id)
        return BoardsResultDTO(
            owned=[BoardResultDTO.from_entity(board) for board in owned],
            joined=[BoardResultDTO.from_entity(board) for board in joined],
        )
