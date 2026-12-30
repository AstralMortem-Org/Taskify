"""Loads boards, lists and cards on behalf of a user.

Something the user has no access to is reported as missing, so ids of other
people's boards cannot be probed.
"""

from boards.application.exceptions import (
    AttachmentNotFound,
    BoardNotFound,
    BoardOwnerRequired,
    CardNotFound,
    ChecklistItemNotFound,
    CommentNotFound,
    LabelNotFound,
    ListNotFound,
)
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.entities import (
    Attachment,
    Board,
    BoardList,
    Card,
    ChecklistItem,
    Comment,
    Label,
)
from boards.domain.ids import (
    AttachmentID,
    BoardID,
    CardID,
    ChecklistItemID,
    CommentID,
    LabelID,
    ListID,
)
from users.domain.ids import UserID


async def get_board(uow: IBoardUnitOfWork, board_id: BoardID, user_id: UserID) -> Board:
    board = await uow.boards.get(board_id)
    if board is None or not board.is_accessible_by(user_id):
        raise BoardNotFound({"board_id": str(board_id)})
    return board


async def get_list(
    uow: IBoardUnitOfWork, list_id: ListID, user_id: UserID
) -> tuple[BoardList, Board]:
    board_list = await uow.lists.get(list_id)
    board = await uow.boards.get(board_list.board_id) if board_list else None
    if board_list is None or board is None or not board.is_accessible_by(user_id):
        raise ListNotFound({"list_id": str(list_id)})
    return board_list, board


async def _find_card(
    uow: IBoardUnitOfWork, card: Card | None, user_id: UserID
) -> tuple[Card, Board] | None:
    board = await uow.boards.get(card.board_id) if card else None
    if card is None or board is None or not board.is_accessible_by(user_id):
        return None
    return card, board


async def get_card(
    uow: IBoardUnitOfWork, card_id: CardID, user_id: UserID, *, lock: bool = False
) -> tuple[Card, Board]:
    card = await (uow.cards.get_locked(card_id) if lock else uow.cards.get(card_id))
    found = await _find_card(uow, card, user_id)
    if found is None:
        raise CardNotFound({"card_id": str(card_id)})
    return found


async def get_label(
    uow: IBoardUnitOfWork, label_id: LabelID, user_id: UserID
) -> tuple[Label, Board]:
    label = await uow.labels.get(label_id)
    board = await uow.boards.get(label.board_id) if label else None
    if label is None or board is None or not board.is_accessible_by(user_id):
        raise LabelNotFound({"label_id": str(label_id)})
    return label, board


async def get_checklist_item(
    uow: IBoardUnitOfWork, item_id: ChecklistItemID, user_id: UserID
) -> ChecklistItem:
    item = await uow.checklist.get(item_id)
    card = await uow.cards.get(item.card_id) if item else None
    if item is None or await _find_card(uow, card, user_id) is None:
        raise ChecklistItemNotFound({"item_id": str(item_id)})
    return item


async def get_comment(
    uow: IBoardUnitOfWork, comment_id: CommentID, user_id: UserID
) -> tuple[Comment, Board]:
    comment = await uow.comments.get(comment_id)
    card = await uow.cards.get(comment.card_id) if comment else None
    found = await _find_card(uow, card, user_id)
    if comment is None or found is None:
        raise CommentNotFound({"comment_id": str(comment_id)})
    return comment, found[1]


async def get_attachment(
    uow: IBoardUnitOfWork, attachment_id: AttachmentID, user_id: UserID
) -> tuple[Attachment, Card, Board]:
    attachment = await uow.attachments.get(attachment_id)
    card = await uow.cards.get(attachment.card_id) if attachment else None
    found = await _find_card(uow, card, user_id)
    if attachment is None or found is None:
        raise AttachmentNotFound({"attachment_id": str(attachment_id)})
    return attachment, *found


def require_owner(board: Board, user_id: UserID) -> None:
    if not board.is_owned_by(user_id):
        raise BoardOwnerRequired({"board_id": str(board.id)})
