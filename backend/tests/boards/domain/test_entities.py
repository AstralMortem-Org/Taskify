import pytest

from boards.domain.enums import BoardRight, BoardRole
from tests import factories as f
from workspaces.domain.enums import WorkspaceRole


def test_republishing_revokes_the_old_link():
    board = f.make_board()
    board.publish()
    first = board.public_hash

    board.publish()
    assert board.public_hash == first

    board.unpublish()
    board.publish()
    assert board.public_hash != first


def test_owner_is_never_added_as_a_member():
    board = f.make_board()

    board.set_member(board.owner_id, BoardRole.EDITOR)
    board.set_member(f.OTHER_USER_ID, BoardRole.VIEWER)

    assert board.members == {f.OTHER_USER_ID: BoardRole.VIEWER}


ADMIN, MEMBER, VIEWER = WorkspaceRole.ADMIN, WorkspaceRole.MEMBER, WorkspaceRole.VIEWER


@pytest.mark.parametrize(
    ("role", "is_owner", "is_shared", "board_role", "right"),
    [
        (ADMIN, False, False, None, BoardRight.MANAGE),
        (MEMBER, True, False, None, BoardRight.MANAGE),
        (MEMBER, False, False, None, BoardRight.NONE),
        (MEMBER, False, True, None, BoardRight.EDIT),
        # Being added as a viewer does not take away what the workspace gives.
        (MEMBER, False, True, BoardRole.VIEWER, BoardRight.EDIT),
        (VIEWER, True, False, None, BoardRight.VIEW),
        (VIEWER, False, True, None, BoardRight.VIEW),
        (VIEWER, False, False, None, BoardRight.NONE),
        (VIEWER, False, True, BoardRole.EDITOR, BoardRight.EDIT),
        # Outside the workspace only being added to the board counts.
        (None, False, True, None, BoardRight.NONE),
        (None, True, True, None, BoardRight.NONE),
        (None, False, False, BoardRole.VIEWER, BoardRight.VIEW),
        (None, False, False, BoardRole.EDITOR, BoardRight.EDIT),
    ],
)
def test_right_on_a_board(role, is_owner, is_shared, board_role, right):
    user = f.USER_ID if is_owner else f.OTHER_USER_ID
    members = {user: board_role} if board_role else {}
    board = f.make_board(is_shared=is_shared, members=members)

    assert board.right_of(user, role) is right
