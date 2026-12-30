from boards.application import access
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import CardResultDTO, ListCardsToPlanQuery
from boards.domain.enums import BoardRight
from boards.domain.repository import CardCounts
from shared.application.handlers import QueryHandler


class ListCardsToPlanQueryHandler(
    QueryHandler[ListCardsToPlanQuery, list[CardResultDTO]]
):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, query: ListCardsToPlanQuery) -> list[CardResultDTO]:
        async with self._uow:
            board = await access.get_board(
                self._uow, query.board_id, query.user_id, BoardRight.VIEW
            )
            cards = await self._uow.cards.list_to_plan(board.id)
            counts = await self._uow.cards.count_details(board.id)
        return [
            CardResultDTO.from_entity(card, counts.get(card.id, CardCounts()))
            for card in cards
        ]
