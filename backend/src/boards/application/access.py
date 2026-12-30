"""Loads boards, lists and cards on behalf of a user.

Something the user has no access to is reported as missing, so ids of other
people's boards cannot be probed.
"""

from boards.application.exceptions import (
    BoardNotFound,
    BoardOwnerRequired,
    CardNotFound,
    ListNotFound,
)
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.entities import Board, BoardList, Card
from boards.domain.ids import BoardID, CardID, ListID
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


async def get_card(
    uow: IBoardUnitOfWork, card_id: CardID, user_id: UserID
) -> tuple[Card, Board]:
    card = await uow.cards.get(card_id)
    if card is None:
        raise CardNotFound({"card_id": str(card_id)})
    try:
        _, board = await get_list(uow, card.list_id, user_id)
    except ListNotFound:
        raise CardNotFound({"card_id": str(card_id)}) from None
    return card, board


def require_owner(board: Board, user_id: UserID) -> None:
    if not board.is_owned_by(user_id):
        raise BoardOwnerRequired({"board_id": str(board.id)})
