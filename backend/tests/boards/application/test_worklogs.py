from datetime import timedelta

import pytest

from boards.application import commands as c
from boards.application.exceptions import BoardIsReadOnly, BoardOwnerRequired
from boards.application.handlers.clear_timer import ClearTimerCommandHandler
from boards.application.handlers.delete_worklog import DeleteWorklogCommandHandler
from boards.application.handlers.get_card import GetCardQueryHandler
from boards.application.handlers.list_timers import ListTimersQueryHandler
from boards.application.handlers.log_work import LogWorkCommandHandler
from boards.application.handlers.run_timer import RunTimerCommandHandler
from boards.application.queries import GetCardQuery, ListTimersQuery
from boards.domain.enums import ActivityKind, BoardRole
from shared.domain import clock
from tests import factories as f

OWNER, MEMBER, VIEWER = f.USER_ID, f.OTHER_USER_ID, f.STRANGER_ID


@pytest.fixture
def card(boards_uow):
    boards_uow.boards.seed(
        f.make_board(members={MEMBER: BoardRole.EDITOR, VIEWER: BoardRole.VIEWER})
    )
    board_list = f.make_list()
    card = f.make_card(list_id=board_list.id)
    boards_uow.lists.seed(board_list)
    boards_uow.cards.seed(card)
    return card


@pytest.fixture
def wait(monkeypatch):
    now = clock.now()

    def forward(seconds):
        nonlocal now
        now += timedelta(seconds=seconds)

    monkeypatch.setattr(clock, "now", lambda: now)
    return forward


async def _run(boards_uow, card, run, user=OWNER):
    await RunTimerCommandHandler(boards_uow).handle(
        c.RunTimerCommand(user, card.id, run)
    )


async def _timers(boards_uow, user=OWNER):
    rows = await ListTimersQueryHandler(boards_uow).handle(ListTimersQuery(user))
    return [(row.seconds, row.is_running) for row in rows]


async def _log(boards_uow, card, user=OWNER, clear_timer=False):
    return await LogWorkCommandHandler(boards_uow).handle(
        c.LogWorkCommand(user, card.id, 90, "Review", clear_timer)
    )


async def test_a_timer_counts_only_while_it_runs(boards_uow, card, wait):
    await _run(boards_uow, card, True)
    wait(60)
    await _run(boards_uow, card, True)  # already running: keeps its time
    wait(30)
    assert await _timers(boards_uow) == [(90, True)]

    await _run(boards_uow, card, False)
    wait(500)
    await _run(boards_uow, card, False)
    assert await _timers(boards_uow) == [(90, False)]

    await _run(boards_uow, card, True)
    wait(10)
    assert await _timers(boards_uow) == [(100, True)]


async def test_everybody_has_their_own_timer(boards_uow, card, wait):
    await _run(boards_uow, card, True)
    await _run(boards_uow, card, True, MEMBER)
    wait(5)
    await ClearTimerCommandHandler(boards_uow).handle(
        c.ClearTimerCommand(OWNER, card.id)
    )

    assert await _timers(boards_uow) == []
    assert await _timers(boards_uow, MEMBER) == [(5, True)]


async def test_a_timer_can_be_stopped_after_losing_access(boards_uow, card, wait):
    await _run(boards_uow, card, True, MEMBER)
    boards_uow.boards.seed(f.make_board())

    await _run(boards_uow, card, False, MEMBER)

    assert await _timers(boards_uow, MEMBER) == []  # nor is the card shown
    timer = await boards_uow.timers.get(card.id, MEMBER)
    assert timer.started_at is None


async def test_logged_work_is_on_the_card(boards_uow, uow, card):
    await _run(boards_uow, card, True)
    await _log(boards_uow, card)
    assert len(await _timers(boards_uow)) == 1

    await _log(boards_uow, card, clear_timer=True)

    assert await _timers(boards_uow) == []
    detail = await GetCardQueryHandler(boards_uow, uow).handle(
        GetCardQuery(OWNER, card.id)
    )
    assert [(row.minutes, row.note) for row in detail.worklogs] == [(90, "Review")] * 2
    assert detail.activity[0].kind is ActivityKind.LOGGED
    assert detail.activity[0].data["minutes"] == 90


async def test_only_the_author_or_a_manager_deletes_a_worklog(boards_uow, card):
    own, other = await _log(boards_uow, card, MEMBER), await _log(boards_uow, card)
    delete = DeleteWorklogCommandHandler(boards_uow)

    with pytest.raises(BoardOwnerRequired):
        await delete.handle(c.DeleteWorklogCommand(MEMBER, other.id))
    await delete.handle(c.DeleteWorklogCommand(OWNER, own.id))
    await delete.handle(c.DeleteWorklogCommand(OWNER, other.id))

    assert await boards_uow.worklogs.list_by_card(card.id) == []


async def test_viewers_track_no_time(boards_uow, card):
    with pytest.raises(BoardIsReadOnly):
        await _run(boards_uow, card, True, VIEWER)
    with pytest.raises(BoardIsReadOnly):
        await _log(boards_uow, card, VIEWER)
