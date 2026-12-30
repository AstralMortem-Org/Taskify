from boards.application.exceptions import BoardNotFound
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import (
    BoardResultDTO,
    GetPublicBoardQuery,
    LabelResultDTO,
    ListResultDTO,
    PublicBoardResultDTO,
)
from shared.application.handlers import QueryHandler


class GetPublicBoardQueryHandler(
    QueryHandler[GetPublicBoardQuery, PublicBoardResultDTO]
):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, query: GetPublicBoardQuery) -> PublicBoardResultDTO:
        async with self._uow:
            board = await self._uow.boards.get_public(query.public_hash)
            if board is None:
                raise BoardNotFound()
            lists = await self._uow.lists.list_by_board(board.id)
            cards = await self._uow.cards.list_on_board(board.id)
            labels = await self._uow.labels.list_by_board(board.id)
        return PublicBoardResultDTO(
            board=BoardResultDTO.from_entity(board),
            lists=[ListResultDTO.from_entity(item, cards) for item in lists],
            labels=[LabelResultDTO.from_entity(label) for label in labels],
        )
