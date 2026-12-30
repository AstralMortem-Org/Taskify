from enum import StrEnum

from fastapi import status

from boards.application.exceptions import BoardErrorCode

ERROR_STATUS: dict[StrEnum, int] = {
    BoardErrorCode.BOARD_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    BoardErrorCode.LIST_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    BoardErrorCode.CARD_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    BoardErrorCode.BOARD_OWNER_REQUIRED: status.HTTP_403_FORBIDDEN,
    BoardErrorCode.ASSIGNEE_NOT_ON_BOARD: status.HTTP_422_UNPROCESSABLE_CONTENT,
}
