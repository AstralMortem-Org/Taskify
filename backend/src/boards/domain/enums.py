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
    EPIC = "epic"
    TASK = "task"
    STORY = "story"
    BUG = "bug"
    SUBTASK = "subtask"

    @property
    def level(self) -> int:
        """A parent is always one level above, so parents never form a cycle."""
        return {CardType.EPIC: 2, CardType.SUBTASK: 0}.get(self, 1)


class ListCategory(StrEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"  # cards that get here are completed


class SprintStatus(StrEnum):
    PLANNED = "planned"
    ACTIVE = "active"
    COMPLETED = "completed"


class LinkKind(StrEnum):
    """Read from the source to the target: the source blocks the target."""

    BLOCKS = "blocks"
    DUPLICATES = "duplicates"
    RELATES = "relates"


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
    PLANNED = "planned"
    LINKED = "linked"
    UNLINKED = "unlinked"
    COMMENTED = "commented"
    ATTACHED = "attached"
    DETACHED = "detached"


class DueFilter(StrEnum):
    OVERDUE = "overdue"
    WEEK = "week"  # within seven days
    NONE = "none"
