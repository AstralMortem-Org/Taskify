from enum import StrEnum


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
    COMMENTED = "commented"
    ATTACHED = "attached"
    DETACHED = "detached"
