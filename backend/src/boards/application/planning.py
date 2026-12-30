"""Moves cards between sprints, the backlog and the board."""

from typing import Any

from boards.application import history
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.entities import Board, Card, Sprint
from boards.domain.enums import ActivityKind
from users.domain.ids import UserID


async def move(
    uow: IBoardUnitOfWork,
    cards: list[Card],
    board: Board,
    actor_id: UserID,
    *,
    source: Sprint | None,
    target: Sprint | None,
    in_backlog: bool,
    position: int | None = None,
) -> None:
    """All ``cards`` come from the same place and stay in their order."""
    target_id = target.id if target else None
    moving = {card.id for card in cards}
    others = [
        card
        for card in await uow.cards.list_planned(
            board.id, target_id, in_backlog=in_backlog and target is None
        )
        if card.id not in moving
    ]
    index = len(others) if position is None else position
    for card in cards:
        before = (card.sprint_id, card.in_backlog)
        old_name = _name(source, card.in_backlog)
        card.plan(target_id, in_backlog=in_backlog)
        if (card.sprint_id, card.in_backlog) == before:
            continue
        moved: dict[str, Any] = {
            "from": old_name,
            "to": _name(target, card.in_backlog),
            "from_sprint_id": str(source.id) if source else None,
            "to_sprint_id": str(target.id) if target else None,
        }
        await history.record(
            uow,
            card,
            board,
            actor_id,
            ActivityKind.PLANNED,
            **moved,
        )
    ordered = [*others[:index], *cards, *others[index:]]
    for rank, card in enumerate(ordered):
        card.rank = rank
    await uow.cards.save_plan(ordered)


def _name(sprint: Sprint | None, in_backlog: bool) -> str:
    if sprint:
        return sprint.name
    return "the backlog" if in_backlog else "the board"
