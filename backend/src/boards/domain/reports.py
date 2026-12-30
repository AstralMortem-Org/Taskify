"""Reports, worked out from the activity of a board.

The cards are known as they are now, so the past is found by undoing what has happened
since: nothing has to be stored for a report beforehand.
"""

from collections.abc import Iterable, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

from boards.domain.entities import Activity, Card
from boards.domain.enums import ActivityKind


@dataclass(slots=True, frozen=True)
class Totals:
    cards: int = 0
    points: int = 0
    done_cards: int = 0
    done_points: int = 0


@dataclass(slots=True, frozen=True)
class _State:
    sprint_id: str | None
    estimate: int | None
    is_completed: bool
    is_there: bool  # neither archived nor gone


class History:
    """Goes back in time only: ask for later moments first."""

    def __init__(self, cards: Iterable[Card], activity: Sequence[Activity]):
        """``activity`` is ordered by time and reaches back to the earliest moment."""
        # By number, which also names cards that have been deleted.
        self._cards = {
            card.number: _State(
                sprint_id=str(card.sprint_id) if card.sprint_id else None,
                estimate=card.estimate,
                is_completed=card.is_completed,
                is_there=card.archived_at is None,
            )
            for card in cards
        }
        self._later = list(activity)

    def totals(self, sprint_id: object, at: datetime) -> Totals:
        while self._later and self._later[-1].created_at > at:
            self._undo(self._later.pop())
        inside = [
            card
            for card in self._cards.values()
            if card.is_there and card.sprint_id == str(sprint_id)
        ]
        done = [card for card in inside if card.is_completed]
        return Totals(
            cards=len(inside),
            points=sum(card.estimate or 0 for card in inside),
            done_cards=len(done),
            done_points=sum(card.estimate or 0 for card in done),
        )

    def _undo(self, item: Activity) -> None:
        data = item.data
        number = data["card_number"]
        if item.kind is ActivityKind.DELETED:
            self._cards[number] = _State(
                sprint_id=data.get("sprint_id"),
                estimate=data.get("estimate"),
                is_completed=data.get("completed", False),
                is_there=not data.get("archived", False),
            )
            return
        card = self._cards.get(number)
        if card is None:
            return
        before: dict[str, Any] = {}
        if "from_sprint_id" in data:
            before["sprint_id"] = data["from_sprint_id"]
        match item.kind:
            case ActivityKind.CREATED | ActivityKind.RESTORED:
                before["is_there"] = False
            case ActivityKind.ARCHIVED:
                before["is_there"] = True
            case ActivityKind.MOVED if "completed" in data:
                before["is_completed"] = not data["completed"]
            case ActivityKind.EDITED:
                for change in data["changes"]:
                    if change["field"] in ("estimate", "is_completed"):
                        before[change["field"]] = change["from"]
        self._cards[number] = replace(card, **before)


def completed_at(activity: Iterable[Activity]) -> datetime | None:
    """When a card was completed last."""
    moments = [item.created_at for item in activity if _completes(item)]
    return moments[-1] if moments else None


def started_at(
    activity: Iterable[Activity], in_progress: AbstractSet[str]
) -> datetime | None:
    """When a card first got to one of the lists where work is in progress."""
    for item in activity:
        key = {ActivityKind.CREATED: "list_id", ActivityKind.MOVED: "to_list_id"}
        if item.kind in key and item.data.get(key[item.kind]) in in_progress:
            return item.created_at
    return None


def _completes(item: Activity) -> bool:
    if item.kind is ActivityKind.EDITED:
        return any(
            change["field"] == "is_completed" and change["to"]
            for change in item.data["changes"]
        )
    return item.kind in (ActivityKind.CREATED, ActivityKind.MOVED) and bool(
        item.data.get("completed")
    )
