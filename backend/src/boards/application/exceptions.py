from enum import StrEnum, auto

from shared.application.exceptions import ApplicationError, Forbidden, NotFound


class BoardErrorCode(StrEnum):
    BOARD_NOT_FOUND = auto()
    LIST_NOT_FOUND = auto()
    CARD_NOT_FOUND = auto()
    BOARD_OWNER_REQUIRED = auto()
    ASSIGNEE_NOT_ON_BOARD = auto()


class BoardNotFound(NotFound):
    code: StrEnum = BoardErrorCode.BOARD_NOT_FOUND


class ListNotFound(NotFound):
    code: StrEnum = BoardErrorCode.LIST_NOT_FOUND


class CardNotFound(NotFound):
    code: StrEnum = BoardErrorCode.CARD_NOT_FOUND


class BoardOwnerRequired(Forbidden):
    code: StrEnum = BoardErrorCode.BOARD_OWNER_REQUIRED


class AssigneeNotOnBoard(ApplicationError):
    code: StrEnum = BoardErrorCode.ASSIGNEE_NOT_ON_BOARD
