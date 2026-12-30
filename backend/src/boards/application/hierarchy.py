"""Epics hold tasks, tasks hold subtasks."""

from boards.application.exceptions import InvalidParent
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.entities import Card
from boards.domain.enums import CardType
from boards.domain.ids import BoardID, CardID


async def get_parent(
    uow: IBoardUnitOfWork, board_id: BoardID, type: CardType, parent_id: CardID
) -> Card:
    # Locked, or the parent could turn into another type at the same time.
    parent = await uow.cards.get_locked(parent_id)
    if (
        parent is None
        or parent.board_id != board_id
        or parent.type.level != type.level + 1
    ):
        raise InvalidParent({"parent_id": str(parent_id)})
    return parent
