from enum import IntEnum, StrEnum


class BoardRole(StrEnum):
    """Of people added to one board, inside its workspace or not."""

    EDITOR = "editor"
    VIEWER = "viewer"


class BoardRight(IntEnum):
    """Each one includes those before it."""

    NONE = 0
    VIEW = 1
    EDIT = 2
    MANAGE = 3


class CardType(StrEnum):
    TASK = "task"
    STORY = "story"
    BUG = "bug"


class CardPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class ActivityKind(StrEnum):
    CREATED = "created"
    EDITED = "edited"
    MOVED = "moved"
    DELETED = "deleted"
    ARCHIVED = "archived"
    RESTORED = "restored"
    COMMENTED = "commented"
    ATTACHED = "attached"
    DETACHED = "detached"


class DueFilter(StrEnum):
    OVERDUE = "overdue"
    WEEK = "week"  # within seven days
    NONE = "none"
