from boards.application import access
from boards.application.exceptions import CardNotFound
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import ListTimersQuery, TimerResultDTO
from boards.domain.enums import BoardRight
from shared.application.handlers import QueryHandler


class ListTimersQueryHandler(QueryHandler[ListTimersQuery, list[TimerResultDTO]]):
    """Without cards the user can no longer see."""

    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, query: ListTimersQuery) -> list[TimerResultDTO]:
        result = []
        async with self._uow:
            # shortcut: a few queries per timer, join them once people keep dozens
            for timer in await self._uow.timers.list_by_user(query.user_id):
                try:
                    card, board = await access.get_card(
                        self._uow, timer.card_id, query.user_id, BoardRight.VIEW
                    )
                except CardNotFound:
                    continue
                result.append(
                    TimerResultDTO(
                        card_id=card.id,
                        card_number=card.number,
                        card_title=card.title,
                        board_id=board.id,
                        board_key=board.key,
                        seconds=timer.elapsed,
                        is_running=timer.started_at is not None,
                        is_completed=card.is_completed,
                    )
                )
        return result
