from dataclasses import dataclass

from shared.domain.value_objects import UuidVO


@dataclass(slots=True, frozen=True)
class BoardID(UuidVO):
    pass


@dataclass(slots=True, frozen=True)
class ListID(UuidVO):
    pass


@dataclass(slots=True, frozen=True)
class CardID(UuidVO):
    pass


@dataclass(slots=True, frozen=True)
class ViewID(UuidVO):
    pass


@dataclass(slots=True, frozen=True)
class LabelID(UuidVO):
    pass


@dataclass(slots=True, frozen=True)
class ChecklistItemID(UuidVO):
    pass


@dataclass(slots=True, frozen=True)
class CommentID(UuidVO):
    pass


@dataclass(slots=True, frozen=True)
class AttachmentID(UuidVO):
    pass


@dataclass(slots=True, frozen=True)
class ActivityID(UuidVO):
    pass


@dataclass(slots=True, frozen=True)
class SprintID(UuidVO):
    pass


@dataclass(slots=True, frozen=True)
class LinkID(UuidVO):
    pass
