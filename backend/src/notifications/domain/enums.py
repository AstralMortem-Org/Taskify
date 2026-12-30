from enum import StrEnum


class NotificationKind(StrEnum):
    MENTIONED = "mentioned"
    ASSIGNED = "assigned"
    COMMENTED = "commented"
    EDITED = "edited"
    MOVED = "moved"
    ATTACHED = "attached"
    DELETED = "deleted"
    DUE = "due"
