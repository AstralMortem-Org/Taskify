"""Runs the rules of a board: when something happens to a card, change the card.

What a rule does starts no other rule, so rules cannot chase each other.
"""

import uuid
from dataclasses import replace
from typing import Any

from boards.application import access, history, timers
from boards.application.changes import describe_changes
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.entities import Automation, Board, Card
from boards.domain.enums import (
    ActivityKind,
    AutomatedAction,
    CardPriority,
    Trigger,
)
from boards.domain.ids import LabelID, ListID
from boards.domain.ordering import next_position
from notifications.domain.enums import NotificationKind
from users.domain.ids import UserID


async def run(
    uow: IBoardUnitOfWork,
    card: Card,
    board: Board,
    actor_id: UserID,
    trigger: Trigger,
    list_id: ListID | None = None,
) -> None:
    """Changes ``card`` in place. A rule about something long gone does nothing."""
    if card.archived_at is not None:
        return
    for rule in await uow.automations.list_by_board(board.id):
        if not rule.reacts_to(trigger, list_id):
            continue
        if rule.action is AutomatedAction.MOVE:
            await _move(uow, card, board, actor_id, rule)
        else:
            await _edit(uow, card, board, actor_id, rule)


async def _move(
    uow: IBoardUnitOfWork, card: Card, board: Board, actor_id: UserID, rule: Automation
) -> None:
    target = await uow.lists.get(ListID(uuid.UUID(rule.value)))
    if target is None or target.board_id != board.id or target.id == card.list_id:
        return
    source = await uow.lists.get(card.list_id)
    was_completed = card.is_completed
    card.position = next_position(await uow.cards.list_on_list(target.id))
    card.move(source, target)
    await uow.cards.update(card)
    data: dict[str, Any] = {
        "from": source.title if source else "",
        "to": target.title,
        "from_list_id": str(source.id) if source else None,
        "to_list_id": str(target.id),
        "automated": True,
    }
    if card.is_completed != was_completed:
        data["completed"] = card.is_completed
        if card.is_completed:
            await timers.stop_all(uow, card)
    await history.record(uow, card, board, actor_id, ActivityKind.MOVED, **data)


async def _edit(
    uow: IBoardUnitOfWork, card: Card, board: Board, actor_id: UserID, rule: Automation
) -> None:
    old = card.fields
    labels = await uow.labels.list_by_board(board.id)
    addressed: dict[UserID, NotificationKind] = {}
    match rule.action:
        case AutomatedAction.ASSIGN:
            person = UserID(uuid.UUID(rule.value))
            if not await access.right_on(uow, board, person):
                return
            new = replace(old, assigned_to_id=person)
            addressed = {person: NotificationKind.ASSIGNED}
        case AutomatedAction.ADD_LABEL:
            label_id = LabelID(uuid.UUID(rule.value))
            if label_id not in {label.id for label in labels}:
                return
            new = replace(old, label_ids=old.label_ids | {label_id})
        case AutomatedAction.SET_PRIORITY:
            new = replace(old, priority=CardPriority(str(rule.value)))
        case _:
            new = replace(old, is_completed=True)
    changed = card.edit(new)
    if not changed:
        return
    await uow.cards.update(card)
    if "is_completed" in changed:
        await timers.stop_all(uow, card)
    await history.record(
        uow,
        card,
        board,
        actor_id,
        ActivityKind.EDITED,
        changes=describe_changes(old, new, changed, labels),
        automated=True,
        addressed=addressed,
    )
