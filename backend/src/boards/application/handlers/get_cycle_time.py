from collections import defaultdict
from datetime import timedelta

from boards.application import access
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import (
    CardBriefResultDTO,
    CardCycleResultDTO,
    GetCycleTimeQuery,
)
from boards.domain.entities import Activity
from boards.domain.enums import BoardRight, ListCategory
from boards.domain.ids import CardID
from boards.domain.reports import completed_at, started_at
from shared.application.handlers import QueryHandler
from shared.domain import clock


class GetCycleTimeQueryHandler(
    QueryHandler[GetCycleTimeQuery, list[CardCycleResultDTO]]
):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, query: GetCycleTimeQuery) -> list[CardCycleResultDTO]:
        async with self._uow:
            board = await access.get_board(
                self._uow, query.board_id, query.user_id, BoardRight.VIEW
            )
            since = clock.now() - timedelta(days=query.days)
            recent = await self._uow.activities.list_by_board(board.id, since)
            in_progress = {
                str(item.id)
                for item in await self._uow.lists.list_by_board(board.id)
                if item.category is ListCategory.IN_PROGRESS
            }
            touched = {item.card_id for item in recent if item.card_id}
            cards = [
                card
                for card in await self._uow.cards.list_by_ids(touched)
                if card.is_completed
            ]
            # Work on them may have begun long before.
            activity: dict[CardID | None, list[Activity]] = defaultdict(list)
            for item in await self._uow.activities.list_by_cards(
                card.id for card in cards
            ):
                activity[item.card_id].append(item)
        result = []
        for card in cards:
            start = started_at(activity[card.id], in_progress)
            end = completed_at(activity[card.id])
            if start and end and end >= max(start, since):
                result.append(
                    CardCycleResultDTO(CardBriefResultDTO.from_entity(card), start, end)
                )
        return sorted(result, key=lambda item: item.completed_at)
