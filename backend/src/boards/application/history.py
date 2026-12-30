"""Writes down what happened to a card and tells the people it concerns."""

from collections.abc import Mapping
from typing import Any

from boards.application import access
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.entities import Activity, Board, Card, CardLink
from boards.domain.enums import ActivityKind
from notifications.domain.entities import Notification
from notifications.domain.enums import NotificationKind
from users.domain.ids import UserID

_WATCHED = {
    ActivityKind.EDITED: NotificationKind.EDITED,
    ActivityKind.MOVED: NotificationKind.MOVED,
    ActivityKind.COMMENTED: NotificationKind.COMMENTED,
    ActivityKind.ATTACHED: NotificationKind.ATTACHED,
    ActivityKind.DELETED: NotificationKind.DELETED,
    ActivityKind.ARCHIVED: NotificationKind.ARCHIVED,
    ActivityKind.RESTORED: NotificationKind.RESTORED,
}
_EXCERPT = 200
_FIELD_NAMES = {
    "assigned_to_id": "assignee",
    "due_date": "due date",
    "start_date": "start date",
    "label_ids": "labels",
    "parent_id": "parent",
}


async def record(
    uow: IBoardUnitOfWork,
    card: Card,
    board: Board,
    actor_id: UserID,
    kind: ActivityKind,
    *,
    addressed: Mapping[UserID, NotificationKind] | None = None,
    excerpt: str = "",
    **data: Any,
) -> None:
    """``addressed`` are told in their own words, and watch the card from now on."""
    activity = Activity.record(card, actor_id, kind, **data)
    await uow.activities.add(activity)
    await uow.webhooks.enqueue(board.id, _payload(activity, card, board))
    addressed = addressed or {}
    await uow.watchers.add(card.id, addressed)
    if kind not in _WATCHED:
        return
    told = {
        **dict.fromkeys(await uow.watchers.list_by_card(card.id), _WATCHED[kind]),
        **addressed,
    }
    told.pop(actor_id, None)
    texts = {
        reason: _text(reason, card, board, excerpt, data)
        for reason in set(told.values())
    }
    await notify(uow, card, board, actor_id, told, texts)


def _payload(activity: Activity, card: Card, board: Board) -> dict[str, Any]:
    return {
        "id": str(activity.id),
        "event": activity.kind,
        "created_at": activity.created_at.isoformat(),
        "actor_id": str(activity.actor_id),
        "board": {"id": str(board.id), "key": board.key, "title": board.title},
        "card": {
            "id": str(card.id),
            "key": f"{board.key}-{card.number}",
            "title": card.title,
            "is_completed": card.is_completed,
        },
        "data": activity.data,
    }


async def record_deletion(
    uow: IBoardUnitOfWork, card: Card, board: Board, actor_id: UserID
) -> None:
    """With what reports need to know of a card that no longer exists."""
    await record(
        uow,
        card,
        board,
        actor_id,
        ActivityKind.DELETED,
        sprint_id=str(card.sprint_id) if card.sprint_id else None,
        estimate=card.estimate,
        completed=card.is_completed,
        archived=card.archived_at is not None,
    )


async def record_link(
    uow: IBoardUnitOfWork,
    link: CardLink,
    source: Card,
    target: Card,
    board: Board,
    actor_id: UserID,
    kind: ActivityKind,
) -> None:
    """Both cards remember it."""
    for card, other in ((source, target), (target, source)):
        await record(
            uow,
            card,
            board,
            actor_id,
            kind,
            link=link.kind,
            is_source=card is source,
            other=card_name(other, board),
        )


async def notify(
    uow: IBoardUnitOfWork,
    card: Card,
    board: Board,
    actor_id: UserID | None,
    told: Mapping[UserID, NotificationKind],
    texts: Mapping[NotificationKind, str],
) -> None:
    if not told:
        return
    # Somebody who watches a card may have lost access to its board.
    people = await access.list_people(uow, board)
    notifications = [
        Notification.create(
            user_id=user_id,
            kind=kind,
            actor_id=actor_id,
            subject_id=card.id.value,
            text=texts[kind],
            link=f"/boards/{board.id}?card={card.number}",
        )
        for user_id, kind in told.items()
        if user_id in people
    ]
    await uow.notifier.add(notifications)
    uow.announce(*(user_topic(item.user_id) for item in notifications))


def user_topic(user_id: UserID) -> str:
    return f"user:{user_id}"


def card_name(card: Card, board: Board) -> str:
    return f"{board.key}-{card.number} {card.title}"


def _text(
    kind: NotificationKind, card: Card, board: Board, excerpt: str, data: dict[str, Any]
) -> str:
    name = card_name(card, board)
    if len(excerpt) > _EXCERPT:
        excerpt = f"{excerpt[:_EXCERPT]}…"
    match kind:
        case NotificationKind.MENTIONED:
            return f"mentioned you in {name}: {excerpt}"
        case NotificationKind.COMMENTED:
            return f"commented on {name}: {excerpt}"
        case NotificationKind.ASSIGNED:
            return f"assigned {name} to you"
        case NotificationKind.MOVED:
            return f"moved {name} from {data['from']} to {data['to']}"
        case NotificationKind.ATTACHED:
            return f"attached {data['filename']} to {name}"
        case (
            NotificationKind.DELETED
            | NotificationKind.ARCHIVED
            | NotificationKind.RESTORED
        ):
            return f"{kind} {name}"
    fields = [change["field"] for change in data["changes"]]
    if fields == ["is_completed"]:
        return f"{'completed' if card.is_completed else 'reopened'} {name}"
    names = [
        _FIELD_NAMES.get(field, field) for field in fields if field != "is_completed"
    ]
    return f"changed the {', '.join(names)} of {name}"
