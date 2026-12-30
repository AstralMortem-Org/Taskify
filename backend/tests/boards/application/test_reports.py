from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from boards.application import commands as c
from boards.application.handlers.archive_card import ArchiveCardCommandHandler
from boards.application.handlers.complete_sprint import CompleteSprintCommandHandler
from boards.application.handlers.create_card import CreateCardCommandHandler
from boards.application.handlers.create_sprint import CreateSprintCommandHandler
from boards.application.handlers.delete_card import DeleteCardCommandHandler
from boards.application.handlers.edit_card import EditCardCommandHandler
from boards.application.handlers.get_burndown import GetBurndownQueryHandler
from boards.application.handlers.get_cycle_time import GetCycleTimeQueryHandler
from boards.application.handlers.get_velocity import GetVelocityQueryHandler
from boards.application.handlers.move_card import MoveCardCommandHandler
from boards.application.handlers.start_sprint import StartSprintCommandHandler
from boards.application.queries import (
    GetBurndownQuery,
    GetCycleTimeQuery,
    GetVelocityQuery,
)
from boards.domain.entities import CardFields
from boards.domain.enums import ListCategory
from shared.domain import clock
from tests import factories as f

OWNER = f.USER_ID


class Board:
    """A board whose days pass when told so."""

    def __init__(self, uow, monkeypatch):
        self.uow = uow
        self.now = datetime(2026, 3, 2, 9, tzinfo=UTC)
        monkeypatch.setattr(clock, "now", self._tick)
        self.board = f.make_board()
        self.todo, self.doing, self.done = (
            f.make_list(title=title, position=i)
            for i, title in enumerate(("Todo", "Doing", "Done"))
        )
        self.doing.category = ListCategory.IN_PROGRESS
        self.done.category = ListCategory.DONE
        uow.boards.seed(self.board)
        uow.lists.seed(self.todo, self.doing, self.done)

    def _tick(self):
        self.now += timedelta(seconds=1)  # no two things happen at once
        return self.now

    def next_day(self):
        self.now += timedelta(days=1)

    async def add(self, estimate=None):
        card = await CreateCardCommandHandler(self.uow).handle(
            c.CreateCardCommand(OWNER, self.todo.id, "Card")
        )
        await self.edit(card, estimate=estimate)
        return card

    async def edit(self, card, **changes):
        card = await self.uow.cards.get(card.id)
        fields = {name: getattr(card.fields, name) for name in CardFields.__slots__}
        await EditCardCommandHandler(self.uow).handle(
            c.EditCardCommand(
                OWNER, card.id, card.version, CardFields(**fields | changes)
            )
        )

    async def move(self, card, board_list):
        await MoveCardCommandHandler(self.uow).handle(
            c.MoveCardCommand(OWNER, card.id, board_list.id, 0)
        )

    async def start_sprint(self):
        sprint = await CreateSprintCommandHandler(self.uow).handle(
            c.CreateSprintCommand(OWNER, self.board.id, "Sprint")
        )
        await StartSprintCommandHandler(self.uow).handle(
            c.StartSprintCommand(OWNER, sprint.id)
        )
        return sprint

    async def complete(self, sprint):
        await CompleteSprintCommandHandler(self.uow).handle(
            c.CompleteSprintCommand(OWNER, sprint.id, None)
        )

    async def left(self, sprint):
        result = await GetBurndownQueryHandler(self.uow).handle(
            GetBurndownQuery(OWNER, sprint.id, ZoneInfo("UTC"))
        )
        return [p.totals.points - p.totals.done_points for p in result.points]


@pytest.fixture
def board(boards_uow, monkeypatch):
    return Board(boards_uow, monkeypatch)


async def test_burndown_follows_the_sprint(board):
    sprint = await board.start_sprint()
    first, second, third = await board.add(3), await board.add(5), await board.add(2)
    board.next_day()
    await board.move(first, board.done)
    board.next_day()
    await board.add(8)  # the line rises
    board.next_day()
    await DeleteCardCommandHandler(board.uow, None).handle(
        c.DeleteCardCommand(OWNER, second.id)
    )
    await ArchiveCardCommandHandler(board.uow).handle(
        c.ArchiveCardCommand(OWNER, third.id, True)
    )
    assert await board.left(sprint) == [0, 10, 7, 15, 8]

    board.next_day()
    await board.complete(sprint)
    board.next_day()
    # What was left at the end stays on the chart, though it is in the backlog now.
    assert await board.left(sprint) == [0, 10, 7, 15, 8, 8]


async def test_days_end_where_the_user_is(board):
    board.now = datetime(2026, 3, 2, 23, tzinfo=UTC)
    sprint = await board.start_sprint()
    stored = await board.uow.sprints.get(sprint.id)
    stored.end_date = date(2026, 3, 9)
    result = await GetBurndownQueryHandler(board.uow).handle(
        GetBurndownQuery(OWNER, sprint.id, ZoneInfo("Europe/Kyiv"))
    )
    assert result.ends_at == datetime(2026, 3, 9, 22, tzinfo=UTC)


async def test_velocity_compares_the_plan_with_the_result(board):
    first = await board.start_sprint()
    await board.complete(first)
    second_card = await board.add(5)
    sprint = await board.start_sprint()
    late = await board.add(3)
    await board.move(late, board.done)
    await board.complete(sprint)
    await board.edit(late, estimate=100)  # afterwards, so it changes nothing

    result = await GetVelocityQueryHandler(board.uow).handle(
        GetVelocityQuery(OWNER, board.board.id)
    )
    assert second_card.sprint_id is None  # it was on the board, in no sprint
    assert [(r.at_start.points, r.at_end.done_points) for r in result] == [
        (0, 0),
        (0, 3),
    ]


async def test_cycle_time_runs_from_first_progress_to_last_done(board):
    card, untouched = await board.add(), await board.add()
    await board.move(card, board.doing)
    board.next_day()
    await board.move(card, board.done)
    await board.move(card, board.doing)
    board.next_day()
    await board.move(card, board.done)
    await board.edit(untouched, is_completed=True)  # nobody saw it in progress

    [cycle] = await GetCycleTimeQueryHandler(board.uow).handle(
        GetCycleTimeQuery(OWNER, board.board.id, 90)
    )
    assert cycle.card.id == card.id
    assert (cycle.completed_at - cycle.started_at).days == 2
