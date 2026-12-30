from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from boards.application import access
from boards.application.exceptions import WrongSprintStatus
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import (
    BurndownPointResultDTO,
    BurndownResultDTO,
    GetBurndownQuery,
)
from boards.domain.enums import BoardRight
from boards.domain.reports import History
from shared.application.handlers import QueryHandler
from shared.domain import clock


class GetBurndownQueryHandler(QueryHandler[GetBurndownQuery, BurndownResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, query: GetBurndownQuery) -> BurndownResultDTO:
        async with self._uow:
            sprint, board, _ = await access.get_sprint(
                self._uow, query.sprint_id, query.user_id, BoardRight.VIEW
            )
            if sprint.started_at is None:
                raise WrongSprintStatus({"sprint_id": str(sprint.id)})
            cards = await self._uow.cards.list_by_board(board.id)
            activity = await self._uow.activities.list_by_board(
                board.id, sprint.started_at
            )
        last = sprint.completed_at or clock.now()
        moments = [sprint.started_at]
        day = sprint.started_at.astimezone(query.timezone).date()
        while moments[-1] < last:
            day += timedelta(days=1)
            moments.append(min(_midnight(day, query.timezone), last))
        history = History(cards, activity)
        points = [
            BurndownPointResultDTO(moment, history.totals(sprint.id, moment))
            for moment in reversed(moments)
        ]
        return BurndownResultDTO(
            ends_at=(
                _midnight(sprint.end_date + timedelta(days=1), query.timezone)
                if sprint.end_date
                else None
            ),
            points=points[::-1],
        )


def _midnight(day: date, timezone: ZoneInfo) -> datetime:
    return datetime.combine(day, time(), timezone).astimezone(UTC)
