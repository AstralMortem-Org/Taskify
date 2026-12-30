"""Board test data. The canonical board belongs to ``USER_ID``."""

import uuid

from boards.domain.entities import Board, BoardList, Card, Label
from boards.domain.enums import BoardRole
from boards.domain.ids import BoardID, CardID, LabelID, ListID
from tests.factories import users as u
from tests.factories.workspaces import WORKSPACE_ID
from users.domain.ids import UserID

BOARD_ID = BoardID(uuid.UUID("00000000-0000-0000-0000-0000000000b1"))
STRANGER_ID = UserID(uuid.UUID("00000000-0000-0000-0000-000000000003"))


def make_board(
    *,
    id: BoardID = BOARD_ID,
    title: str = "Roadmap",
    owner_id: UserID = u.USER_ID,
    member_ids: set[UserID] | None = None,
    members: dict[UserID, BoardRole] | None = None,
    is_shared: bool = False,
) -> Board:
    """``member_ids`` become editors; use ``members`` to choose the roles."""
    return Board(
        id=id,
        workspace_id=WORKSPACE_ID,
        is_shared=is_shared,
        title=title,
        key="ROAD",
        description=None,
        background=None,
        owner_id=owner_id,
        members=members or dict.fromkeys(member_ids or (), BoardRole.EDITOR),
    )


def make_list(
    *, title: str = "Todo", position: int = 0, board_id: BoardID = BOARD_ID
) -> BoardList:
    return BoardList(id=ListID(), board_id=board_id, title=title, position=position)


def make_card(
    *,
    list_id: ListID,
    title: str = "Task",
    position: int = 0,
    assigned_to_id: UserID | None = None,
    board_id: BoardID = BOARD_ID,
    number: int = 1,
) -> Card:
    return Card(
        id=CardID(),
        board_id=board_id,
        list_id=list_id,
        number=number,
        title=title,
        description="",
        position=position,
        assigned_to_id=assigned_to_id,
    )


def make_label(*, name: str = "Urgent", board_id: BoardID = BOARD_ID) -> Label:
    return Label(id=LabelID(), board_id=board_id, name=name, color="#ff0000")
