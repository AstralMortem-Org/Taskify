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


class CardField(StrEnum):
    """What a card on the board shows besides its title; a board can hide any."""

    LABELS = "labels"
    EPIC = "epic"
    DUE_DATE = "due_date"
    PROGRESS = "progress"  # of its checklist and the cards inside
    COMMENTS = "comments"
    ATTACHMENTS = "attachments"
    TYPE = "type"
    KEY = "key"
    PRIORITY = "priority"
    ESTIMATE = "estimate"
    ASSIGNEE = "assignee"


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
    PULL_REQUEST = "pull_request"
    COMMENTED = "commented"
    ATTACHED = "attached"
    DETACHED = "detached"
    LOGGED = "logged"


class DueFilter(StrEnum):
    OVERDUE = "overdue"
    WEEK = "week"  # within seven days
    NONE = "none"


class DevLinkKind(StrEnum):
    PULL_REQUEST = "pull_request"
    COMMIT = "commit"


class PullRequestState(StrEnum):
    OPEN = "open"
    MERGED = "merged"
    CLOSED = "closed"


class Trigger(StrEnum):
    CARD_CREATED = "card_created"
    CARD_MOVED = "card_moved"  # to one list
    CARD_COMPLETED = "card_completed"
    PULL_REQUEST_OPENED = "pull_request_opened"
    PULL_REQUEST_MERGED = "pull_request_merged"


class AutomatedAction(StrEnum):
    MOVE = "move"
    ASSIGN = "assign"
    ADD_LABEL = "add_label"
    SET_PRIORITY = "set_priority"
    COMPLETE = "complete"


class ImportSource(StrEnum):
    TRELLO = "trello"  # JSON
    JIRA = "jira"  # CSV
