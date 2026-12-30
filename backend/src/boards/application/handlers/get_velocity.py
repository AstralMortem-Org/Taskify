from boards.application import access
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import (
    GetVelocityQuery,
    SprintResultDTO,
    SprintVelocityResultDTO,
)
from boards.domain.enums import BoardRight
from boards.domain.reports import History
from shared.application.handlers import QueryHandler

SPRINTS_SHOWN = 8


class GetVelocityQueryHandler(
    QueryHandler[GetVelocityQuery, list[SprintVelocityResultDTO]]
):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, query: GetVelocityQuery) -> list[SprintVelocityResultDTO]:
        async with self._uow:
            board = await access.get_board(
                self._uow, query.board_id, query.user_id, BoardRight.VIEW
            )
            sprints = [
                (sprint, sprint.started_at, sprint.completed_at)
                for sprint in await self._uow.sprints.list_by_board(board.id)
                if sprint.started_at and sprint.completed_at
            ]
            sprints = sorted(sprints, key=lambda item: item[2])[-SPRINTS_SHOWN:]
            if not sprints:
                return []
            cards = await self._uow.cards.list_by_board(board.id)
            activity = await self._uow.activities.list_by_board(board.id, sprints[0][1])
        history = History(cards, activity)
        # Sprints do not overlap, so this only ever goes back in time.
        result = []
        for sprint, started_at, completed_at in reversed(sprints):
            at_end = history.totals(sprint.id, completed_at)
            at_start = history.totals(sprint.id, started_at)
            result.append(
                SprintVelocityResultDTO(
                    sprint=SprintResultDTO.from_entity(sprint),
                    at_start=at_start,
                    at_end=at_end,
                )
            )
        return result[::-1]
