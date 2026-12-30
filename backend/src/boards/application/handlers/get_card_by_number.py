from boards.application import access
from boards.application.exceptions import CardNotFound
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import CardResultDTO, GetCardByNumberQuery
from boards.domain.enums import BoardRight
from shared.application.handlers import QueryHandler


class GetCardByNumberQueryHandler(QueryHandler[GetCardByNumberQuery, CardResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, query: GetCardByNumberQuery) -> CardResultDTO:
        async with self._uow:
            board = await access.get_board(
                self._uow, query.board_id, query.user_id, BoardRight.VIEW
            )
            card = await self._uow.cards.get_by_number(board.id, query.number)
        if card is None:
            raise CardNotFound({"number": query.number})
        return CardResultDTO.from_entity(card)
