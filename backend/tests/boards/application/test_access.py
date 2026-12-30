"""Who may do what: strangers get 404, members may edit, only owners delete."""

import pytest

from boards.application import commands as c
from boards.application.exceptions import (
    BoardNotFound,
    BoardOwnerRequired,
    CardNotFound,
    ListNotFound,
)
from boards.application.handlers.create_list import CreateListCommandHandler
from boards.application.handlers.delete_board import DeleteBoardCommandHandler
from boards.application.handlers.delete_card import DeleteCardCommandHandler
from boards.application.handlers.delete_list import DeleteListCommandHandler
from boards.application.handlers.edit_board import EditBoardCommandHandler
from boards.application.handlers.move_card import MoveCardCommandHandler
from boards.application.handlers.move_list import MoveListCommandHandler
from boards.application.handlers.remove_member import RemoveMemberCommandHandler
from boards.application.handlers.rename_list import RenameListCommandHandler
from boards.application.handlers.set_board_visibility import (
    SetBoardVisibilityCommandHandler,
)
from tests import factories as f

MEMBER = f.OTHER_USER_ID


@pytest.fixture
def seeded(boards_uow):
    board = f.make_board(member_ids={MEMBER})
    board_list = f.make_list()
    card = f.make_card(list_id=board_list.id)
    boards_uow.boards.seed(board)
    boards_uow.lists.seed(board_list)
    boards_uow.cards.seed(card)
    return board, board_list, card


def _shared_actions(user, board, board_list, card):
    return [
        (
            EditBoardCommandHandler,
            c.EditBoardCommand(user, board.id, "T", None, None),
            BoardNotFound,
        ),
        (
            CreateListCommandHandler,
            c.CreateListCommand(user, board.id, "T"),
            BoardNotFound,
        ),
        (
            RenameListCommandHandler,
            c.RenameListCommand(user, board_list.id, "T"),
            ListNotFound,
        ),
        (
            MoveListCommandHandler,
            c.MoveListCommand(user, board_list.id, 0),
            ListNotFound,
        ),
        (
            MoveCardCommandHandler,
            c.MoveCardCommand(user, card.id, board_list.id, 0),
            CardNotFound,
        ),
    ]


def _owner_actions(user, board, board_list, card):
    return [
        (
            SetBoardVisibilityCommandHandler,
            c.SetBoardVisibilityCommand(user, board.id, True),
            BoardNotFound,
        ),
        (
            RemoveMemberCommandHandler,
            c.RemoveMemberCommand(user, board.id, MEMBER),
            BoardNotFound,
        ),
        (
            DeleteCardCommandHandler,
            c.DeleteCardCommand(user, card.id),
            CardNotFound,
        ),
        (
            DeleteListCommandHandler,
            c.DeleteListCommand(user, board_list.id),
            ListNotFound,
        ),
        (
            DeleteBoardCommandHandler,
            c.DeleteBoardCommand(user, board.id),
            BoardNotFound,
        ),
    ]


async def test_members_may_edit(boards_uow, seeded):
    for handler, command, _ in _shared_actions(MEMBER, *seeded):
        await handler(boards_uow).handle(command)

    assert boards_uow.commits == 5


async def test_members_may_not_manage_or_delete(boards_uow, seeded):
    for handler, command, _ in _owner_actions(MEMBER, *seeded):
        with pytest.raises(BoardOwnerRequired):
            await handler(boards_uow).handle(command)

    assert boards_uow.commits == 0


async def test_owners_may_manage_and_delete(boards_uow, seeded):
    for handler, command, _ in _owner_actions(f.USER_ID, *seeded):
        await handler(boards_uow).handle(command)

    assert boards_uow.commits == 5


async def test_strangers_see_nothing(boards_uow, seeded):
    actions = _shared_actions(f.STRANGER_ID, *seeded)
    actions += _owner_actions(f.STRANGER_ID, *seeded)
    for handler, command, error in actions:
        with pytest.raises(error):
            await handler(boards_uow).handle(command)

    assert boards_uow.commits == 0
