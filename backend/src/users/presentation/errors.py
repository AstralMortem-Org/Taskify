from enum import StrEnum

from fastapi import status

from users.application.exceptions import UserErrorCode

ERROR_STATUS: dict[StrEnum, int] = {
    UserErrorCode.API_TOKEN_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    UserErrorCode.API_TOKEN_READ_ONLY: status.HTTP_403_FORBIDDEN,
    UserErrorCode.INVALID_TOKEN: status.HTTP_401_UNAUTHORIZED,
    UserErrorCode.EXPIRED_TOKEN: status.HTTP_401_UNAUTHORIZED,
    UserErrorCode.INVALID_CREDENTIALS: status.HTTP_401_UNAUTHORIZED,
    UserErrorCode.INCORRECT_PASSWORD: status.HTTP_400_BAD_REQUEST,
    UserErrorCode.USER_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    UserErrorCode.USER_ALREADY_EXISTS: status.HTTP_409_CONFLICT,
    UserErrorCode.UNSUPPORTED_AVATAR: status.HTTP_422_UNPROCESSABLE_CONTENT,
    UserErrorCode.AVATAR_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    UserErrorCode.EMAIL_NOT_VERIFIED: status.HTTP_409_CONFLICT,
    UserErrorCode.OAUTH_FAILED: status.HTTP_400_BAD_REQUEST,
    UserErrorCode.OAUTH_NOT_CONFIGURED: status.HTTP_503_SERVICE_UNAVAILABLE,
    UserErrorCode.OAUTH_ACCOUNT_NOT_FOUND: status.HTTP_404_NOT_FOUND,
}
