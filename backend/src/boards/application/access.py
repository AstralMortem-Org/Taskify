"""Loads boards and what is on them on behalf of a user.

Something the user may not even see is reported as missing, so ids of other
people's boards cannot be probed. Every function asks for the right to edit
unless told that seeing is enough.
"""

from boards.application.exceptions import (
    AttachmentNotFound,
    BoardIsReadOnly,
    BoardNotFound,
    BoardOwnerRequired,
    CardArchived,
    CardNotFound,
    ChecklistItemNotFound,
    CommentNotFound,
    LabelNotFound,
    LinkNotFound,
    ListNotFound,
    SprintNotFound,
    WorklogNotFound,
)
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.entities import (
    Attachment,
    Board,
    BoardList,
    Card,
    CardLink,
    ChecklistItem,
    Comment,
    Label,
    Sprint,
    Worklog,
)
from boards.domain.enums import BoardRight
from boards.domain.ids import (
    AttachmentID,
    BoardID,
    CardID,
    ChecklistItemID,
    CommentID,
    LabelID,
    LinkID,
    ListID,
    SprintID,
    WorklogID,
)
from users.domain.ids import UserID


def board_topic(board_id: BoardID) -> str:
    return f"board:{board_id}"


async def right_on(uow: IBoardUnitOfWork, board: Board, user_id: UserID) -> BoardRight:
    role = await uow.workspace_roles.get(board.workspace_id, user_id)
    return board.right_of(user_id, role)


async def list_people(uow: IBoardUnitOfWork, board: Board) -> dict[UserID, BoardRight]:
    """Everybody who can open the board, with what they may do."""
    roles = await uow.workspace_roles.list_members(board.workspace_id)
    rights = {
        user_id: board.right_of(user_id, roles.get(user_id))
        for user_id in {*roles, *board.members}
    }
    return {id: right for id, right in rights.items() if right}


async def _allows(
    uow: IBoardUnitOfWork, board: Board, user_id: UserID, need: BoardRight
) -> bool:
    """False when the user must not learn that the board exists."""
    right = await right_on(uow, board, user_id)
    if right and right < need:
        _refuse(board, need)
    if right >= need > BoardRight.VIEW:
        uow.announce(board_topic(board.id))  # whoever may edit is about to
    return right >= need


def _refuse(board: Board, need: BoardRight) -> None:
    extra = {"board_id": str(board.id)}
    raise (
        BoardOwnerRequired(extra)
        if need is BoardRight.MANAGE
        else BoardIsReadOnly(extra)
    )


async def require_manager(uow: IBoardUnitOfWork, board: Board, user_id: UserID) -> None:
    if await right_on(uow, board, user_id) < BoardRight.MANAGE:
        _refuse(board, BoardRight.MANAGE)


async def get_board(
    uow: IBoardUnitOfWork,
    board_id: BoardID,
    user_id: UserID,
    need: BoardRight = BoardRight.EDIT,
) -> Board:
    board = await uow.boards.get(board_id)
    if board is None or not await _allows(uow, board, user_id, need):
        raise BoardNotFound({"board_id": str(board_id)})
    return board


async def get_list(
    uow: IBoardUnitOfWork,
    list_id: ListID,
    user_id: UserID,
    need: BoardRight = BoardRight.EDIT,
) -> tuple[BoardList, Board]:
    board_list = await uow.lists.get(list_id)
    board = await uow.boards.get(board_list.board_id) if board_list else None
    if (
        board_list is None
        or board is None
        or not await _allows(uow, board, user_id, need)
    ):
        raise ListNotFound({"list_id": str(list_id)})
    return board_list, board


async def _find_card(
    uow: IBoardUnitOfWork, card: Card | None, user_id: UserID, need: BoardRight
) -> tuple[Card, Board] | None:
    board = await uow.boards.get(card.board_id) if card else None
    if card is None or board is None or not await _allows(uow, board, user_id, need):
        return None
    return card, board


async def get_card(
    uow: IBoardUnitOfWork,
    card_id: CardID,
    user_id: UserID,
    need: BoardRight = BoardRight.EDIT,
    *,
    lock: bool = False,
) -> tuple[Card, Board]:
    card = await (uow.cards.get_locked(card_id) if lock else uow.cards.get(card_id))
    found = await _find_card(uow, card, user_id, need)
    if found is None:
        raise CardNotFound({"card_id": str(card_id)})
    return found


async def get_label(
    uow: IBoardUnitOfWork, label_id: LabelID, user_id: UserID
) -> tuple[Label, Board]:
    label = await uow.labels.get(label_id)
    board = await uow.boards.get(label.board_id) if label else None
    if (
        label is None
        or board is None
        or not await _allows(uow, board, user_id, BoardRight.EDIT)
    ):
        raise LabelNotFound({"label_id": str(label_id)})
    return label, board


async def get_checklist_item(
    uow: IBoardUnitOfWork, item_id: ChecklistItemID, user_id: UserID
) -> ChecklistItem:
    item = await uow.checklist.get(item_id)
    card = await uow.cards.get(item.card_id) if item else None
    if item is None or await _find_card(uow, card, user_id, BoardRight.EDIT) is None:
        raise ChecklistItemNotFound({"item_id": str(item_id)})
    return item


async def get_comment(
    uow: IBoardUnitOfWork, comment_id: CommentID, user_id: UserID
) -> tuple[Comment, Board]:
    comment = await uow.comments.get(comment_id)
    card = await uow.cards.get(comment.card_id) if comment else None
    found = await _find_card(uow, card, user_id, BoardRight.EDIT)
    if comment is None or found is None:
        raise CommentNotFound({"comment_id": str(comment_id)})
    return comment, found[1]


async def get_worklog(
    uow: IBoardUnitOfWork, worklog_id: WorklogID, user_id: UserID
) -> tuple[Worklog, Board]:
    worklog = await uow.worklogs.get(worklog_id)
    card = await uow.cards.get(worklog.card_id) if worklog else None
    found = await _find_card(uow, card, user_id, BoardRight.EDIT)
    if worklog is None or found is None:
        raise WorklogNotFound({"worklog_id": str(worklog_id)})
    return worklog, found[1]


async def get_attachment(
    uow: IBoardUnitOfWork,
    attachment_id: AttachmentID,
    user_id: UserID,
    need: BoardRight = BoardRight.EDIT,
) -> tuple[Attachment, Card, Board]:
    attachment = await uow.attachments.get(attachment_id)
    card = await uow.cards.get(attachment.card_id) if attachment else None
    found = await _find_card(uow, card, user_id, need)
    if attachment is None or found is None:
        raise AttachmentNotFound({"attachment_id": str(attachment_id)})
    return attachment, *found


def require_on_board(card: Card) -> None:
    if card.archived_at is not None:
        raise CardArchived({"card_id": str(card.id)})


async def get_sprint(
    uow: IBoardUnitOfWork,
    sprint_id: SprintID,
    user_id: UserID,
    need: BoardRight = BoardRight.EDIT,
    *,
    lock: bool = False,
) -> tuple[Sprint, Board, list[Sprint]]:
    """Also returns all sprints of the board, for the rules between them.

    With ``lock`` nobody else changes any of them before the commit.
    """
    sprint = await uow.sprints.get(sprint_id)
    board = await uow.boards.get(sprint.board_id) if sprint else None
    if board is None or not await _allows(uow, board, user_id, need):
        raise SprintNotFound({"sprint_id": str(sprint_id)})
    if lock:
        await uow.boards.lock(board.id)
    sprints = await uow.sprints.list_by_board(board.id)
    return find_sprint(sprints, sprint_id), board, sprints


def find_sprint(sprints: list[Sprint], sprint_id: SprintID) -> Sprint:
    for sprint in sprints:
        if sprint.id == sprint_id:
            return sprint
    raise SprintNotFound({"sprint_id": str(sprint_id)})


async def get_link(
    uow: IBoardUnitOfWork, link_id: LinkID, user_id: UserID
) -> tuple[CardLink, Card, Card, Board]:
    """With the cards at both ends."""
    link = await uow.links.get(link_id)
    source = await uow.cards.get(link.source_id) if link else None
    target = await uow.cards.get(link.target_id) if link else None
    found = await _find_card(uow, source, user_id, BoardRight.EDIT)
    if link is None or target is None or found is None:
        raise LinkNotFound({"link_id": str(link_id)})
    return link, found[0], target, found[1]
