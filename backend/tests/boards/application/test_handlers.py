from dataclasses import replace
from datetime import datetime

import pytest

from boards.application import commands as c
from boards.application.exceptions import (
    AssigneeNotOnBoard,
    BoardNotFound,
    ListNotFound,
)
from boards.application.handlers.add_member import AddMemberCommandHandler
from boards.application.handlers.create_card import CreateCardCommandHandler
from boards.application.handlers.edit_card import EditCardCommandHandler
from boards.application.handlers.get_board import GetBoardQueryHandler
from boards.application.handlers.get_public_board import GetPublicBoardQueryHandler
from boards.application.handlers.move_card import MoveCardCommandHandler
from boards.application.handlers.set_card_look import SetCardLookCommandHandler
from boards.application.queries import (
    GetBoardQuery,
    GetPublicBoardQuery,
)
from boards.domain.enums import BoardRight, BoardRole, CardField
from boards.domain.ids import BoardID
from tests import factories as f
from users.application.exceptions import UserNotFound

MEMBER = f.OTHER_USER_ID


@pytest.fixture
def board(boards_uow):
    board = f.make_board(member_ids={MEMBER})
    boards_uow.boards.seed(board)
    return board


@pytest.fixture
def todo(boards_uow, board):
    todo = f.make_list(title="Todo")
    boards_uow.lists.seed(todo)
    return todo


def _edit(card, *, version=None, **changes) -> c.EditCardCommand:
    return c.EditCardCommand(
        f.USER_ID,
        card.id,
        card.version if version is None else version,
        replace(card.fields, **changes),
    )


async def test_board_detail_nests_cards_and_people(boards_uow, uow, board, todo):
    card = f.make_card(list_id=todo.id)
    boards_uow.cards.seed(card)
    uow.users.seed(
        f.make_user(), f.make_user(id=MEMBER, email="m@example.com", username="m")
    )

    result = await GetBoardQueryHandler(boards_uow, uow).handle(
        GetBoardQuery(MEMBER, board.id)
    )

    assert [item.id for item in result.lists[0].cards] == [card.id]
    assert result.right is BoardRight.EDIT
    assert {p.person.id: (p.right, p.role) for p in result.people} == {
        f.USER_ID: (BoardRight.MANAGE, None),
        MEMBER: (BoardRight.EDIT, BoardRole.EDITOR),
    }


async def test_public_link_works_only_while_public(boards_uow, board):
    handler = GetPublicBoardQueryHandler(boards_uow)
    board.publish()
    query = GetPublicBoardQuery(board.public_hash)

    assert (await handler.handle(query)).board.title == board.title

    board.unpublish()
    with pytest.raises(BoardNotFound):
        await handler.handle(query)


async def test_unknown_user_cannot_become_a_member(boards_uow, uow, board):
    with pytest.raises(UserNotFound):
        await AddMemberCommandHandler(boards_uow, uow).handle(
            c.AddMemberCommand(f.USER_ID, board.id, f.STRANGER_ID, BoardRole.EDITOR)
        )

    assert boards_uow.commits == 0


async def test_new_card_goes_last(boards_uow, todo):
    boards_uow.cards.seed(f.make_card(list_id=todo.id, position=3))

    result = await CreateCardCommandHandler(boards_uow).handle(
        c.CreateCardCommand(f.USER_ID, todo.id, "New", "")
    )

    assert result.position == 4


async def test_card_fields_can_be_set_and_cleared(boards_uow, todo):
    card = f.make_card(list_id=todo.id)
    boards_uow.cards.seed(card)
    handler = EditCardCommandHandler(boards_uow)
    due = datetime(2027, 1, 2, 3, 4)  # noqa: DTZ001  (wall-clock on purpose)

    result = await handler.handle(_edit(card, assigned_to_id=MEMBER, due_date=due))
    assert (result.assigned_to_id, result.due_date) == (MEMBER, due)

    result = await handler.handle(
        _edit(card, version=2, assigned_to_id=None, due_date=None)
    )
    assert (result.assigned_to_id, result.due_date) == (None, None)


async def test_assignee_must_be_on_the_board(boards_uow, todo):
    card = f.make_card(list_id=todo.id)
    boards_uow.cards.seed(card)

    with pytest.raises(AssigneeNotOnBoard):
        await EditCardCommandHandler(boards_uow).handle(
            _edit(card, assigned_to_id=f.STRANGER_ID)
        )


async def test_card_of_a_removed_member_stays_editable(boards_uow, todo):
    card = f.make_card(list_id=todo.id, assigned_to_id=f.STRANGER_ID)
    boards_uow.cards.seed(card)

    result = await EditCardCommandHandler(boards_uow).handle(_edit(card, title="New"))

    assert result.title == "New"


async def test_card_moves_into_another_list(boards_uow, todo):
    done = f.make_list(title="Done", position=1)
    boards_uow.lists.seed(done)
    card = f.make_card(list_id=todo.id, title="moved")
    first = f.make_card(list_id=done.id, title="first", position=0)
    second = f.make_card(list_id=done.id, title="second", position=1)
    boards_uow.cards.seed(card, first, second)

    await MoveCardCommandHandler(boards_uow).handle(
        c.MoveCardCommand(f.USER_ID, card.id, done.id, 1)
    )

    cards = await boards_uow.cards.list_by_list(done.id)
    assert [item.title for item in cards] == ["first", "moved", "second"]


async def test_card_cannot_leave_its_board(boards_uow, todo):
    elsewhere = f.make_list(board_id=BoardID())
    boards_uow.lists.seed(elsewhere)
    card = f.make_card(list_id=todo.id)
    boards_uow.cards.seed(card)

    with pytest.raises(ListNotFound):
        await MoveCardCommandHandler(boards_uow).handle(
            c.MoveCardCommand(f.USER_ID, card.id, elsewhere.id, 0)
        )


async def test_card_look_is_kept_and_shown_to_everybody(boards_uow, board):
    hidden = frozenset({CardField.KEY, CardField.LABELS})
    await SetCardLookCommandHandler(boards_uow).handle(
        c.SetCardLookCommand(f.USER_ID, board.id, hidden)
    )
    board.publish()

    shown = await GetPublicBoardQueryHandler(boards_uow).handle(
        GetPublicBoardQuery(board.public_hash)
    )

    assert shown.board.hidden_card_fields == hidden
