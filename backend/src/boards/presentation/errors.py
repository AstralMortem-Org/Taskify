from enum import StrEnum

from fastapi import status

from boards.application.exceptions import BoardErrorCode

ERROR_STATUS: dict[StrEnum, int] = {
    BoardErrorCode.BOARD_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    BoardErrorCode.LIST_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    BoardErrorCode.CARD_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    BoardErrorCode.BOARD_OWNER_REQUIRED: status.HTTP_403_FORBIDDEN,
    BoardErrorCode.BOARD_IS_READ_ONLY: status.HTTP_403_FORBIDDEN,
    BoardErrorCode.CANNOT_CREATE_BOARDS_HERE: status.HTTP_403_FORBIDDEN,
    BoardErrorCode.ASSIGNEE_NOT_ON_BOARD: status.HTTP_422_UNPROCESSABLE_CONTENT,
    BoardErrorCode.CARD_CHANGED: status.HTTP_409_CONFLICT,
    BoardErrorCode.CARD_ARCHIVED: status.HTTP_409_CONFLICT,
    BoardErrorCode.INVALID_PARENT: status.HTTP_422_UNPROCESSABLE_CONTENT,
    BoardErrorCode.SPRINT_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    BoardErrorCode.ANOTHER_SPRINT_ACTIVE: status.HTTP_409_CONFLICT,
    BoardErrorCode.WRONG_SPRINT_STATUS: status.HTTP_409_CONFLICT,
    BoardErrorCode.CARD_NOT_ON_BOARD: status.HTTP_422_UNPROCESSABLE_CONTENT,
    BoardErrorCode.LINK_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    BoardErrorCode.LINK_EXISTS: status.HTTP_409_CONFLICT,
    BoardErrorCode.LINK_MAKES_CYCLE: status.HTTP_422_UNPROCESSABLE_CONTENT,
    BoardErrorCode.VIEW_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    BoardErrorCode.LABEL_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    BoardErrorCode.LABEL_NOT_ON_BOARD: status.HTTP_422_UNPROCESSABLE_CONTENT,
    BoardErrorCode.CHECKLIST_ITEM_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    BoardErrorCode.COMMENT_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    BoardErrorCode.COMMENT_AUTHOR_REQUIRED: status.HTTP_403_FORBIDDEN,
    BoardErrorCode.ATTACHMENT_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    BoardErrorCode.ATTACHMENT_TOO_LARGE: status.HTTP_413_CONTENT_TOO_LARGE,
}
