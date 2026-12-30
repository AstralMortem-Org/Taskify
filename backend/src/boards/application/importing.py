"""Reads boards exported from other tools. Knows nothing of our database."""

import csv
import io
import json
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any

from boards.application.exceptions import ImportTooLarge, ImportUnreadable
from boards.domain.enums import CardPriority, CardType, ImportSource, ListCategory

MOST_CARDS = 5000
csv.field_size_limit(10 * 1024 * 1024)  # descriptions are longer than the default


@dataclass(slots=True)
class ImportedCard:
    title: str
    list_index: int
    description: str = ""
    type: CardType = CardType.TASK
    priority: CardPriority = CardPriority.MEDIUM
    labels: set[str] = field(default_factory=set)
    start_date: date | None = None
    due_date: datetime | None = None
    estimate: int | None = None
    is_completed: bool = False
    is_archived: bool = False
    parent_index: int | None = None
    checklist: list[tuple[str, bool]] = field(default_factory=list)
    comments: list[str] = field(default_factory=list)


@dataclass(slots=True)
class ImportedBoard:
    title: str
    lists: list[tuple[str, ListCategory]] = field(default_factory=list)
    labels: dict[str, str | None] = field(default_factory=dict)  # name to color
    cards: list[ImportedCard] = field(default_factory=list)


def read(source: ImportSource, data: bytes) -> ImportedBoard:
    try:
        text = data.decode("utf-8-sig").replace("\0", "")
        board = (
            _read_trello(text) if source is ImportSource.TRELLO else _read_jira(text)
        )
    except (
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        csv.Error,
        RecursionError,
    ) as error:
        raise ImportUnreadable() from error
    if len(board.cards) > MOST_CARDS:
        raise ImportTooLarge({"most_cards": MOST_CARDS})
    if not board.lists:
        raise ImportUnreadable()
    return board


_TRELLO_COLORS = {
    "green": "#15803d",
    "yellow": "#a16207",
    "orange": "#c2410c",
    "red": "#b91c1c",
    "purple": "#7e22ce",
    "blue": "#1d4ed8",
    "sky": "#0369a1",
    "lime": "#4d7c0f",
    "pink": "#be185d",
    "black": "#3f3f46",
}
_DONE = {"done", "complete", "completed", "closed", "finished", "resolved"}
_IN_PROGRESS = {"in progress", "doing", "review", "in review", "testing", "in testing"}


def _category(title: str) -> ListCategory:
    name = title.strip().lower()
    if name in _DONE:
        return ListCategory.DONE
    return ListCategory.IN_PROGRESS if name in _IN_PROGRESS else ListCategory.TODO


def _title(text: Any, fallback: str) -> str:
    return str(text or "").strip()[:255] or fallback


def _read_trello(text: str) -> ImportedBoard:
    data = json.loads(text)
    board = ImportedBoard(title=_title(data.get("name"), "Imported board"))

    def ordered(items: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
        return sorted(items, key=lambda item: item.get("pos") or 0)

    list_indexes = {}
    for item in ordered(data["lists"]):
        if not item.get("closed"):
            list_indexes[item["id"]] = len(board.lists)
            title = _title(item["name"], "Untitled")
            board.lists.append((title, _category(title)))
    if not board.lists:
        board.lists.append(("Imported", ListCategory.TODO))

    label_names = {}
    for item in data.get("labels") or []:
        color = (item.get("color") or "").split("_")[0]
        label_names[item["id"]] = name = _title(item.get("name") or color, "Label")
        board.labels[name] = _TRELLO_COLORS.get(color)

    card_indexes: dict[str, int] = {}
    for item in ordered(data["cards"]):
        card_indexes[item["id"]] = len(board.cards)
        list_index = list_indexes.get(item["idList"])
        board.cards.append(
            ImportedCard(
                title=_title(item["name"], "Untitled"),
                description=str(item.get("desc") or ""),
                list_index=list_index or 0,
                # Cards of an archived list would otherwise come back to the board.
                is_archived=bool(item.get("closed")) or list_index is None,
                is_completed=bool(item.get("dueComplete")),
                due_date=_date_time(item.get("due")),
                start_date=_date(item.get("start")),
                labels={
                    label_names[id]
                    for id in item.get("idLabels") or []
                    if id in label_names
                },
            )
        )
    for checklist in ordered(data.get("checklists") or []):
        if checklist.get("idCard") in card_indexes:
            card = board.cards[card_indexes[checklist["idCard"]]]
            card.checklist += [
                (_title(item["name"], "Untitled"), item.get("state") == "complete")
                for item in ordered(checklist.get("checkItems") or [])
            ]
    for action in reversed(data.get("actions") or []):  # the newest comes first
        about = action.get("data") or {}
        index = card_indexes.get(str((about.get("card") or {}).get("id")))
        if action.get("type") == "commentCard" and index is not None:
            author = (action.get("memberCreator") or {}).get("fullName") or "Somebody"
            board.cards[index].comments.append(f"{author}: {about.get('text')}")
    return board


_JIRA_TYPES = {
    "epic": CardType.EPIC,
    "story": CardType.STORY,
    "bug": CardType.BUG,
    "sub-task": CardType.SUBTASK,
    "subtask": CardType.SUBTASK,
}
_JIRA_PRIORITIES = {
    "highest": CardPriority.URGENT,
    "blocker": CardPriority.URGENT,
    "critical": CardPriority.URGENT,
    "high": CardPriority.HIGH,
    "major": CardPriority.HIGH,
    "low": CardPriority.LOW,
    "minor": CardPriority.LOW,
    "lowest": CardPriority.LOW,
    "trivial": CardPriority.LOW,
}
_JIRA_CATEGORIES = {
    "to do": ListCategory.TODO,
    "in progress": ListCategory.IN_PROGRESS,
    "done": ListCategory.DONE,
}


def _read_jira(text: str) -> ImportedBoard:
    rows = csv.reader(io.StringIO(text, newline=""))
    # Some columns come several times: one for every label, one for every comment.
    columns: dict[str, list[int]] = {}
    for index, name in enumerate(next(rows, [])):
        columns.setdefault(name.strip().lower(), []).append(index)
    if "summary" not in columns or "status" not in columns:
        raise ValueError("not an export of issues")

    board = ImportedBoard(title="Imported from Jira")
    list_indexes: dict[str, int] = {}
    keys: dict[str, int] = {}
    parents: list[str] = []
    for row in rows:

        def values(*names: str, row: list[str] = row) -> list[str]:
            found = (row[i] for n in names for i in columns.get(n, ()) if i < len(row))
            return [value.strip() for value in found if value.strip()]

        def value(*names: str) -> str:
            return next(iter(values(*names)), "")

        if not any(row):
            continue
        status = _title(value("status"), "To do")
        category = _JIRA_CATEGORIES.get(value("status category").lower())
        if status not in list_indexes:
            list_indexes[status] = len(board.lists)
            board.lists.append((status, category or _category(status)))
        board.title = _title(value("project name"), board.title)
        labels = {_title(label, "Label") for label in values("labels")}
        board.labels |= dict.fromkeys(labels)
        for name in ("issue key", "issue id"):
            if value(name):
                keys[value(name)] = len(board.cards)
        parents.append(value("parent key", "parent", "parent id", "epic link"))
        points = value(
            "story points",
            "story point estimate",
            "custom field (story points)",
            "custom field (story point estimate)",
        )
        board.cards.append(
            ImportedCard(
                title=_title(value("summary"), "Untitled"),
                description=value("description"),
                list_index=list_indexes[status],
                type=_JIRA_TYPES.get(value("issue type").lower(), CardType.TASK),
                priority=_JIRA_PRIORITIES.get(
                    value("priority").lower(), CardPriority.MEDIUM
                ),
                labels=labels,
                due_date=_date_time(value("due date", "due")),
                start_date=_date(value("start date", "custom field (start date)")),
                estimate=_points(points),
                is_completed=board.lists[list_indexes[status]][1] is ListCategory.DONE,
                comments=values("comment", "comments"),
            )
        )
    for card, parent in zip(board.cards, parents):
        found = keys.get(parent)
        if found is not None and board.cards[found].type.level == card.type.level + 1:
            card.parent_index = found
    return board


def _points(text: str) -> int | None:
    try:
        return min(999, max(0, round(float(text))))
    except ValueError, OverflowError:
        return None


_DATE_FORMATS = ("%d/%b/%y %I:%M %p", "%d/%b/%y", "%d/%b/%Y %I:%M %p", "%d/%b/%Y")


def _date_time(text: Any) -> datetime | None:
    """Without a zone, as due dates are kept. What cannot be read is left out."""
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(str(text))
    except ValueError:
        for format in _DATE_FORMATS:
            try:
                return datetime.strptime(str(text), format)  # noqa: DTZ007
            except ValueError:
                continue
        return None
    return parsed.astimezone(UTC).replace(tzinfo=None) if parsed.tzinfo else parsed


def _date(text: Any) -> date | None:
    parsed = _date_time(text)
    return parsed.date() if parsed else None
