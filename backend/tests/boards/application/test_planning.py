import pytest

from boards.application import commands as c
from boards.application.exceptions import (
    AnotherSprintActive,
    CardNotOnBoard,
    InvalidParent,
    LinkExists,
    LinkMakesCycle,
    SprintNotFound,
    WrongSprintStatus,
)
from boards.application.handlers.archive_card import ArchiveCardCommandHandler
from boards.application.handlers.complete_sprint import CompleteSprintCommandHandler
from boards.application.handlers.create_card import CreateCardCommandHandler
from boards.application.handlers.create_sprint import CreateSprintCommandHandler
from boards.application.handlers.delete_sprint import DeleteSprintCommandHandler
from boards.application.handlers.edit_card import EditCardCommandHandler
from boards.application.handlers.link_cards import LinkCardsCommandHandler
from boards.application.handlers.move_card import MoveCardCommandHandler
from boards.application.handlers.plan_card import PlanCardCommandHandler
from boards.application.handlers.start_sprint import StartSprintCommandHandler
from boards.domain.entities import CardFields
from boards.domain.enums import (
    ActivityKind,
    CardType,
    LinkKind,
    ListCategory,
    SprintStatus,
)
from boards.domain.ids import BoardID
from tests import factories as f

OWNER, STRANGER = f.USER_ID, f.STRANGER_ID


@pytest.fixture
def board(boards_uow):
    board = f.make_board()
    boards_uow.boards.seed(board)
    return board


@pytest.fixture
def todo(boards_uow, board):
    todo = f.make_list()
    boards_uow.lists.seed(todo)
    return todo


@pytest.fixture
def add(boards_uow, todo):
    async def add(title="Card", **more):
        return await CreateCardCommandHandler(boards_uow).handle(
            c.CreateCardCommand(OWNER, todo.id, title, **more)
        )

    return add


@pytest.fixture
def sprint(boards_uow, board):
    async def sprint(name="Sprint", *, started=False):
        made = await CreateSprintCommandHandler(boards_uow).handle(
            c.CreateSprintCommand(OWNER, board.id, name)
        )
        if started:
            await start(boards_uow, made)
        return made

    return sprint


async def start(uow, sprint, user=OWNER):
    await StartSprintCommandHandler(uow).handle(c.StartSprintCommand(user, sprint.id))


async def plan(uow, card, sprint=None, *, in_backlog=False, position=None):
    await PlanCardCommandHandler(uow).handle(
        c.PlanCardCommand(
            OWNER, card.id, sprint.id if sprint else None, in_backlog, position
        )
    )


async def edit(uow, card, **changes):
    card = await uow.cards.get(card.id)
    fields = {name: getattr(card.fields, name) for name in CardFields.__slots__}
    return await EditCardCommandHandler(uow).handle(
        c.EditCardCommand(OWNER, card.id, card.version, CardFields(**fields | changes))
    )


async def on_board(uow, board):
    return [card.title for card in await uow.cards.list_on_board(board.id)]


async def test_a_board_has_one_active_sprint(boards_uow, sprint):
    first, second = await sprint(), await sprint()
    await start(boards_uow, first)
    with pytest.raises(AnotherSprintActive):
        await start(boards_uow, second)
    with pytest.raises(WrongSprintStatus):
        await start(boards_uow, first)
    with pytest.raises(SprintNotFound):
        await start(boards_uow, second, STRANGER)


async def test_the_board_shows_the_active_sprint(boards_uow, board, add, sprint):
    next_up = await sprint()
    planned = await add("Planned", sprint_id=next_up.id)
    await add("Later", in_backlog=True)
    loose = await add("Loose")
    assert await on_board(boards_uow, board) == ["Loose"]

    await start(boards_uow, next_up)
    assert set(await on_board(boards_uow, board)) == {"Planned", "Loose"}
    assert (await add("New")).sprint_id == next_up.id

    await plan(boards_uow, planned, in_backlog=True)
    await plan(boards_uow, loose, next_up)
    assert set(await on_board(boards_uow, board)) == {"Loose", "New"}
    kinds = [item.kind for item in boards_uow.activities.recorded]
    assert kinds.count(ActivityKind.PLANNED) == 2


@pytest.mark.parametrize("to_next", [True, False])
async def test_open_cards_leave_a_completed_sprint(
    boards_uow, board, add, sprint, to_next
):
    now, later = await sprint(started=True), await sprint()
    done, open_ = await add("Done"), await add("Open")
    await edit(boards_uow, done, is_completed=True)
    complete = CompleteSprintCommandHandler(boards_uow)
    with pytest.raises(WrongSprintStatus):  # it cannot take its own cards
        await complete.handle(c.CompleteSprintCommand(OWNER, now.id, now.id))
    await complete.handle(
        c.CompleteSprintCommand(OWNER, now.id, later.id if to_next else None)
    )

    moved = await boards_uow.cards.get(open_.id)
    assert (moved.sprint_id, moved.in_backlog) == (
        (later.id, False) if to_next else (None, True)
    )
    assert (await boards_uow.cards.get(done.id)).sprint_id == now.id
    assert await on_board(boards_uow, board) == []
    with pytest.raises(WrongSprintStatus):
        await plan(boards_uow, open_, now)
    with pytest.raises(WrongSprintStatus):
        await DeleteSprintCommandHandler(boards_uow).handle(
            c.DeleteSprintCommand(OWNER, now.id)
        )

    # Restored from the archive it must not hide in the finished sprint.
    archive = ArchiveCardCommandHandler(boards_uow)
    await archive.handle(c.ArchiveCardCommand(OWNER, done.id, True))
    await archive.handle(c.ArchiveCardCommand(OWNER, done.id, False))
    assert await on_board(boards_uow, board) == ["Done"]


async def test_cards_of_a_deleted_sprint_go_to_the_backlog(boards_uow, add, sprint):
    doomed = await sprint()
    card = await add(sprint_id=doomed.id)
    await DeleteSprintCommandHandler(boards_uow).handle(
        c.DeleteSprintCommand(OWNER, doomed.id)
    )
    assert (await boards_uow.cards.get(card.id)).in_backlog


async def test_backlog_keeps_its_order(boards_uow, board, add):
    a, _, third = [await add(title, in_backlog=True) for title in "ABC"]

    async def titles():
        return [
            card.title
            for card in await boards_uow.cards.list_planned(
                board.id, None, in_backlog=True
            )
        ]

    await plan(boards_uow, third, in_backlog=True, position=0)
    assert await titles() == ["C", "A", "B"]
    await plan(boards_uow, a, in_backlog=True)
    await add("D", in_backlog=True)
    assert await titles() == ["C", "B", "A", "D"]


async def test_done_columns_complete_cards(boards_uow, add, todo):
    done = f.make_list(title="Done", position=1)
    done.category = ListCategory.DONE
    review = f.make_list(title="Review", position=2)
    boards_uow.lists.seed(done, review)
    card = await add()
    move = MoveCardCommandHandler(boards_uow)

    moved = await move.handle(c.MoveCardCommand(OWNER, card.id, done.id, 0))
    # An outdated copy must not silently reopen it.
    assert (moved.is_completed, moved.version) == (True, card.version + 1)
    moved = await move.handle(c.MoveCardCommand(OWNER, card.id, review.id, 0))
    assert not moved.is_completed

    await edit(boards_uow, card, is_completed=True)
    moved = await move.handle(c.MoveCardCommand(OWNER, card.id, todo.id, 0))
    assert moved.is_completed  # somebody said so, and this is not about "done"


async def test_families(boards_uow, add, sprint):
    epic = await add("Epic", type=CardType.EPIC)
    task = await add("Task", parent_id=epic.id)
    with pytest.raises(InvalidParent):  # an epic holds tasks, not subtasks
        await add("Sub", type=CardType.SUBTASK, parent_id=epic.id)
    with pytest.raises(InvalidParent):
        await edit(boards_uow, epic, parent_id=task.id)
    with pytest.raises(InvalidParent):  # it has children
        await edit(boards_uow, epic, type=CardType.TASK)
    with pytest.raises(InvalidParent):
        await edit(boards_uow, task, type=CardType.SUBTASK)

    planned = await sprint()
    await plan(boards_uow, task, planned)
    sub = await add("Sub", type=CardType.SUBTASK, parent_id=task.id)
    assert sub.sprint_id == planned.id
    await plan(boards_uow, task, in_backlog=True)
    assert (await boards_uow.cards.get(sub.id)).in_backlog
    await plan(boards_uow, epic, planned)  # its tasks are planned on their own
    assert (await boards_uow.cards.get(task.id)).in_backlog


async def test_links_make_no_cycles_and_stay_on_the_board(boards_uow, add, todo):
    a, b, third = [await add(title) for title in "ABC"]
    link = LinkCardsCommandHandler(boards_uow)

    async def connect(source, target, kind=LinkKind.BLOCKS):
        await link.handle(c.LinkCardsCommand(OWNER, kind, source.id, target.id))

    await connect(a, b)
    await connect(b, third)
    for source, target in ((b, a), (third, a), (a, a)):
        with pytest.raises(LinkMakesCycle):
            await connect(source, target)
    with pytest.raises(LinkExists):
        await connect(a, b)
    await connect(third, a, LinkKind.RELATES)
    with pytest.raises(LinkExists):
        await connect(a, third, LinkKind.RELATES)

    foreign = f.make_card(list_id=todo.id, board_id=BoardID())
    boards_uow.cards.seed(foreign)
    with pytest.raises(CardNotOnBoard):
        await connect(a, foreign)


async def test_sprint_statuses(boards_uow, sprint):
    done = await sprint(started=True)
    await CompleteSprintCommandHandler(boards_uow).handle(
        c.CompleteSprintCommand(OWNER, done.id, None)
    )
    stored = await boards_uow.sprints.get(done.id)
    assert stored.status is SprintStatus.COMPLETED
    assert stored.completed_at >= stored.started_at
