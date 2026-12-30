from dataclasses import replace
from datetime import date, timedelta

import pytest

from boards.application import commands as c
from boards.application.exceptions import BoardIsReadOnly, BoardOwnerRequired
from boards.application.handlers.clear_timer import ClearTimerCommandHandler
from boards.application.handlers.delete_worklog import DeleteWorklogCommandHandler
from boards.application.handlers.edit_card import EditCardCommandHandler
from boards.application.handlers.get_card import GetCardQueryHandler
from boards.application.handlers.get_time_report import GetTimeReportQueryHandler
from boards.application.handlers.list_timers import ListTimersQueryHandler
from boards.application.handlers.log_work import LogWorkCommandHandler
from boards.application.handlers.move_card import MoveCardCommandHandler
from boards.application.handlers.run_timer import RunTimerCommandHandler
from boards.application.queries import GetCardQuery, GetTimeReportQuery, ListTimersQuery
from boards.domain.entities import Worklog
from boards.domain.enums import ActivityKind, BoardRole, ListCategory
from shared.domain import clock
from tests import factories as f
from workspaces.application.exceptions import WorkspaceAdminRequired, WorkspaceNotFound

DAY = date(2027, 1, 4)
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
        c.LogWorkCommand(user, card.id, DAY, 90, "Review", clear_timer)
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


async def test_a_done_card_stops_the_timers_of_everybody(boards_uow, card, wait):
    await _run(boards_uow, card, True)
    await _run(boards_uow, card, True, MEMBER)
    wait(60)

    await EditCardCommandHandler(boards_uow).handle(
        c.EditCardCommand(
            OWNER, card.id, card.version, replace(card.fields, is_completed=True)
        )
    )
    wait(60)

    assert await _timers(boards_uow) == [(60, False)]
    assert await _timers(boards_uow, MEMBER) == [(60, False)]
    assert {f"user:{OWNER}", f"user:{MEMBER}"} <= boards_uow.announced


async def test_so_does_moving_it_to_a_done_list(boards_uow, card, wait):
    other, done = f.make_list(), f.make_list()
    done.category = ListCategory.DONE
    boards_uow.lists.seed(other, done)
    await _run(boards_uow, card, True)

    move = MoveCardCommandHandler(boards_uow)
    await move.handle(c.MoveCardCommand(OWNER, card.id, other.id, 0))
    assert await _timers(boards_uow) == [(0, True)]
    await move.handle(c.MoveCardCommand(OWNER, card.id, done.id, 0))
    assert await _timers(boards_uow) == [(0, False)]


class TestTimeReport:
    ADMIN, WORKER = f.ADMIN_ID, f.USER_ID  # see make_workspace()

    @pytest.fixture
    def report(self, boards_uow, uow, workspaces_uow, card):
        for number, id in enumerate((self.ADMIN, self.WORKER)):
            uow.users.seed(
                f.make_user(id=id, email=f"{number}@example.com", username=str(number))
            )
            for minutes in (300, 180):
                boards_uow.worklogs.seed(
                    Worklog.create(
                        card_id=card.id,
                        author_id=id,
                        day=DAY,
                        minutes=minutes,
                        note="",
                    )
                )

        async def get(user, member=None, start=DAY):
            handler = GetTimeReportQueryHandler(boards_uow, uow, workspaces_uow)
            return await handler.handle(
                GetTimeReportQuery(user, f.WORKSPACE_ID, start, 7, member)
            )

        return get

    async def test_admins_see_everybody(self, report):
        result = await report(self.ADMIN, self.WORKER)

        assert result.shows_others
        assert {(row.author_id, row.minutes) for row in result.days} == {
            (self.ADMIN, 480),
            (self.WORKER, 480),
        }
        assert (await report(self.ADMIN, start=DAY + timedelta(days=1))).days == []

    async def test_members_see_others_only_when_allowed(self, report, workspaces_uow):
        result = await report(self.WORKER)
        assert not result.shows_others
        assert [person.id for person in result.people] == [self.WORKER]
        assert [row.author_id for row in result.days] == [self.WORKER]
        with pytest.raises(WorkspaceAdminRequired):
            await report(self.WORKER, self.ADMIN)

        workspace = await workspaces_uow.workspaces.get(f.WORKSPACE_ID)
        workspace.set_time_rules(workday_minutes=480, members_see_time=True)
        assert len((await report(self.WORKER, self.ADMIN)).days) == 2

    async def test_strangers_see_nothing(self, report):
        with pytest.raises(WorkspaceNotFound):
            await report(f.STRANGER_ID)
