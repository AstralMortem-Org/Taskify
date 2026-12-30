from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import (
    BoardResultDTO,
    ListBoardsQuery,
    ListedBoardResultDTO,
)
from shared.application.handlers import QueryHandler


class ListBoardsQueryHandler(QueryHandler[ListBoardsQuery, list[ListedBoardResultDTO]]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, query: ListBoardsQuery) -> list[ListedBoardResultDTO]:
        async with self._uow:
            roles = await self._uow.workspace_roles.list_for_user(query.user_id)
            boards = await self._uow.boards.list_accessible(query.user_id, roles)
        return [
            ListedBoardResultDTO(
                board=BoardResultDTO.from_entity(board),
                right=board.right_of(query.user_id, roles.get(board.workspace_id)),
            )
            for board in boards
        ]
