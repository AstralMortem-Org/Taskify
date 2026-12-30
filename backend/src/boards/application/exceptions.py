from enum import StrEnum, auto

from shared.application.exceptions import (
    ApplicationError,
    Conflict,
    Forbidden,
    NotFound,
)


class BoardErrorCode(StrEnum):
    BOARD_NOT_FOUND = auto()
    LIST_NOT_FOUND = auto()
    CARD_NOT_FOUND = auto()
    BOARD_OWNER_REQUIRED = auto()
    BOARD_IS_READ_ONLY = auto()
    CANNOT_CREATE_BOARDS_HERE = auto()
    ASSIGNEE_NOT_ON_BOARD = auto()
    CARD_CHANGED = auto()
    CARD_ARCHIVED = auto()
    VIEW_NOT_FOUND = auto()
    INVALID_PARENT = auto()
    SPRINT_NOT_FOUND = auto()
    ANOTHER_SPRINT_ACTIVE = auto()
    WRONG_SPRINT_STATUS = auto()
    CARD_NOT_ON_BOARD = auto()
    LINK_NOT_FOUND = auto()
    LINK_EXISTS = auto()
    LINK_MAKES_CYCLE = auto()
    LABEL_NOT_FOUND = auto()
    LABEL_NOT_ON_BOARD = auto()
    CHECKLIST_ITEM_NOT_FOUND = auto()
    COMMENT_NOT_FOUND = auto()
    COMMENT_AUTHOR_REQUIRED = auto()
    ATTACHMENT_NOT_FOUND = auto()
    ATTACHMENT_TOO_LARGE = auto()


class BoardNotFound(NotFound):
    code: StrEnum = BoardErrorCode.BOARD_NOT_FOUND


class ListNotFound(NotFound):
    code: StrEnum = BoardErrorCode.LIST_NOT_FOUND


class CardNotFound(NotFound):
    code: StrEnum = BoardErrorCode.CARD_NOT_FOUND


class BoardOwnerRequired(Forbidden):
    code: StrEnum = BoardErrorCode.BOARD_OWNER_REQUIRED


class BoardIsReadOnly(Forbidden):
    code: StrEnum = BoardErrorCode.BOARD_IS_READ_ONLY


class CannotCreateBoardsHere(Forbidden):
    """Not in the workspace, or only as a viewer."""

    code: StrEnum = BoardErrorCode.CANNOT_CREATE_BOARDS_HERE


class AssigneeNotOnBoard(ApplicationError):
    code: StrEnum = BoardErrorCode.ASSIGNEE_NOT_ON_BOARD


class CardChanged(Conflict):
    code: StrEnum = BoardErrorCode.CARD_CHANGED


class LabelNotFound(NotFound):
    code: StrEnum = BoardErrorCode.LABEL_NOT_FOUND


class LabelNotOnBoard(ApplicationError):
    code: StrEnum = BoardErrorCode.LABEL_NOT_ON_BOARD


class ChecklistItemNotFound(NotFound):
    code: StrEnum = BoardErrorCode.CHECKLIST_ITEM_NOT_FOUND


class CommentNotFound(NotFound):
    code: StrEnum = BoardErrorCode.COMMENT_NOT_FOUND


class CommentAuthorRequired(Forbidden):
    code: StrEnum = BoardErrorCode.COMMENT_AUTHOR_REQUIRED


class AttachmentNotFound(NotFound):
    code: StrEnum = BoardErrorCode.ATTACHMENT_NOT_FOUND


class AttachmentTooLarge(ApplicationError):
    code: StrEnum = BoardErrorCode.ATTACHMENT_TOO_LARGE


class CardArchived(Conflict):
    """It has to be restored before it can be edited or moved."""

    code: StrEnum = BoardErrorCode.CARD_ARCHIVED


class ViewNotFound(NotFound):
    code: StrEnum = BoardErrorCode.VIEW_NOT_FOUND


class InvalidParent(ApplicationError):
    """An epic holds tasks, a task holds subtasks, all on one board."""

    code: StrEnum = BoardErrorCode.INVALID_PARENT


class SprintNotFound(NotFound):
    code: StrEnum = BoardErrorCode.SPRINT_NOT_FOUND


class AnotherSprintActive(Conflict):
    code: StrEnum = BoardErrorCode.ANOTHER_SPRINT_ACTIVE


class WrongSprintStatus(Conflict):
    """Only planned sprints start, only the active one completes; a completed one stays."""

    code: StrEnum = BoardErrorCode.WRONG_SPRINT_STATUS


class CardNotOnBoard(ApplicationError):
    code: StrEnum = BoardErrorCode.CARD_NOT_ON_BOARD


class LinkNotFound(NotFound):
    code: StrEnum = BoardErrorCode.LINK_NOT_FOUND


class LinkExists(Conflict):
    code: StrEnum = BoardErrorCode.LINK_EXISTS


class LinkMakesCycle(ApplicationError):
    code: StrEnum = BoardErrorCode.LINK_MAKES_CYCLE
