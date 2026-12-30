"""Describes an edit of a card for its activity history."""

from collections.abc import Iterable
from typing import Any

from boards.domain.entities import Card, CardFields, Label


def describe_changes(
    old: CardFields,
    new: CardFields,
    changed: Iterable[str],
    labels: Iterable[Label],
    parents: Iterable[Card] = (),
) -> list[dict[str, Any]]:
    names = {label.id: label.name for label in labels}
    titles = {card.id: card.title for card in parents}

    def readable(field: str, value: Any) -> Any:
        match field:
            case "label_ids":
                # By name: the history must still read well once a label is gone.
                return sorted(names[id] for id in value if id in names)
            case "parent_id":
                return titles.get(value)
            case "assigned_to_id":
                return str(value) if value else None
            case "due_date" | "start_date":
                return value.isoformat() if value else None
        return value

    return [
        # A description may be long, so only the fact that it changed is kept.
        {"field": field}
        if field == "description"
        else {
            "field": field,
            "from": readable(field, getattr(old, field)),
            "to": readable(field, getattr(new, field)),
        }
        for field in changed
    ]
