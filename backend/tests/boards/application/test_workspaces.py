"""Boards inside workspaces."""

import pytest

from boards.application import commands as c
from boards.application.exceptions import (
    BoardIsReadOnly,
    BoardNotFound,
    CannotCreateBoardsHere,
)
from boards.application.handlers.create_board import CreateBoardCommandHandler
from boards.application.handlers.edit_board import EditBoardCommandHandler
from boards.application.handlers.get_board import GetBoardQueryHandler
from boards.application.handlers.list_boards import ListBoardsQueryHandler
from boards.application.handlers.move_board import MoveBoardCommandHandler
from boards.application.queries import GetBoardQuery, ListBoardsQuery
from boards.domain.enums import BoardRight
from tests import factories as f
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.ids import WorkspaceID

OTHER = f.OTHER_USER_ID


def _create(workspace_id=None, user=f.USER_ID):
    return c.CreateBoardCommand(user, workspace_id, False, "New", None, None, None)


async def test_first_board_brings_a_workspace_with_it(boards_uow, workspaces_uow):
    handler = CreateBoardCommandHandler(boards_uow, workspaces_uow)

    first = await handler.handle(_create(user=f.STRANGER_ID))
    second = await handler.handle(_create(user=f.STRANGER_ID))

    assert first.workspace_id == second.workspace_id
    workspace = await workspaces_uow.workspaces.get(first.workspace_id)
    assert workspace.roles == {f.STRANGER_ID: WorkspaceRole.ADMIN}


@pytest.mark.parametrize("role", [None, WorkspaceRole.VIEWER])
async def test_outsiders_and_viewers_create_no_boards(boards_uow, workspaces_uow, role):
    workspace = await workspaces_uow.workspaces.get(f.WORKSPACE_ID)
    if role:
        workspace.set_role(OTHER, role)

    with pytest.raises(CannotCreateBoardsHere):
        await CreateBoardCommandHandler(boards_uow, workspaces_uow).handle(
            _create(f.WORKSPACE_ID, OTHER)
        )


async def test_workspace_viewer_reads_but_does_not_edit(
    boards_uow, workspaces_uow, uow
):
    board = f.make_board(is_shared=True)
    boards_uow.boards.seed(board)
    uow.users.seed(f.make_user(id=OTHER, email="v@example.com", username="v"))
    (await workspaces_uow.workspaces.get(f.WORKSPACE_ID)).set_role(
        OTHER, WorkspaceRole.VIEWER
    )

    detail = await GetBoardQueryHandler(boards_uow, uow).handle(
        GetBoardQuery(OTHER, board.id)
    )
    assert detail.right is BoardRight.VIEW

    with pytest.raises(BoardIsReadOnly):
        await EditBoardCommandHandler(boards_uow).handle(
            c.EditBoardCommand(OTHER, board.id, "T", None, None, None)
        )


async def test_private_boards_are_listed_for_owner_and_admins_only(
    boards_uow, workspaces_uow
):
    boards_uow.boards.seed(f.make_board())
    (await workspaces_uow.workspaces.get(f.WORKSPACE_ID)).set_role(
        OTHER, WorkspaceRole.MEMBER
    )
    handler = ListBoardsQueryHandler(boards_uow)

    async def rights(user):
        return [item.right for item in await handler.handle(ListBoardsQuery(user))]

    assert await rights(f.USER_ID) == [BoardRight.MANAGE]
    assert await rights(f.ADMIN_ID) == [BoardRight.MANAGE]
    assert await rights(OTHER) == []


async def test_leaving_the_workspace_takes_the_boards_away(
    boards_uow, workspaces_uow, uow
):
    board = f.make_board(is_shared=True)
    boards_uow.boards.seed(board)
    (await workspaces_uow.workspaces.get(f.WORKSPACE_ID)).remove(f.USER_ID)

    with pytest.raises(BoardNotFound):
        await GetBoardQueryHandler(boards_uow, uow).handle(
            GetBoardQuery(board.owner_id, board.id)
        )


async def test_moved_board_is_private_and_has_an_owner_who_can_open_it(
    boards_uow, workspaces_uow
):
    board = f.make_board(is_shared=True)
    boards_uow.boards.seed(board)
    target = f.make_workspace(id=WorkspaceID(), roles={f.ADMIN_ID: WorkspaceRole.ADMIN})
    workspaces_uow.workspaces.seed(target)
    handler = MoveBoardCommandHandler(boards_uow)

    with pytest.raises(CannotCreateBoardsHere):
        await handler.handle(c.MoveBoardCommand(f.USER_ID, board.id, target.id))

    moved = await handler.handle(c.MoveBoardCommand(f.ADMIN_ID, board.id, target.id))
    assert (moved.workspace_id, moved.owner_id) == (target.id, f.ADMIN_ID)
    assert not moved.is_shared
