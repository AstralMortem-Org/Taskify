from boards.application import access
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import CardResultDTO, ListArchivedCardsQuery
from boards.domain.enums import BoardRight
from shared.application.handlers import QueryHandler


class ListArchivedCardsQueryHandler(
    QueryHandler[ListArchivedCardsQuery, list[CardResultDTO]]
):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, query: ListArchivedCardsQuery) -> list[CardResultDTO]:
        async with self._uow:
            board = await access.get_board(
                self._uow, query.board_id, query.user_id, BoardRight.VIEW
            )
            cards = await self._uow.cards.list_archived(board_id=board.id)
        return [CardResultDTO.from_entity(card) for card in cards]
