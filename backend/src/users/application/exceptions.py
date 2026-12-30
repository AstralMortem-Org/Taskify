from enum import StrEnum, auto

from shared.application.exceptions import (
    ApplicationError,
    Conflict,
    Forbidden,
    NotFound,
    ServiceUnavailable,
    Unauthorized,
)


class UserErrorCode(StrEnum):
    API_TOKEN_NOT_FOUND = auto()
    API_TOKEN_READ_ONLY = auto()
    INVALID_TOKEN = auto()
    EXPIRED_TOKEN = auto()
    INVALID_CREDENTIALS = auto()
    INCORRECT_PASSWORD = auto()
    USER_NOT_FOUND = auto()
    USER_ALREADY_EXISTS = auto()
    UNSUPPORTED_AVATAR = auto()
    AVATAR_NOT_FOUND = auto()
    EMAIL_NOT_VERIFIED = auto()
    OAUTH_FAILED = auto()
    OAUTH_NOT_CONFIGURED = auto()
    OAUTH_ACCOUNT_NOT_FOUND = auto()


class InvalidToken(Unauthorized):
    code: StrEnum = UserErrorCode.INVALID_TOKEN


class ExpiredToken(InvalidToken):
    code: StrEnum = UserErrorCode.EXPIRED_TOKEN


class InvalidCredentials(Unauthorized):
    code: StrEnum = UserErrorCode.INVALID_CREDENTIALS


class IncorrectPassword(ApplicationError):
    """A signed-in user mistyped their password: not a 401, the session is fine."""

    code: StrEnum = UserErrorCode.INCORRECT_PASSWORD


class UserNotFound(NotFound):
    code: StrEnum = UserErrorCode.USER_NOT_FOUND


class UserAlreadyExists(Conflict):
    code: StrEnum = UserErrorCode.USER_ALREADY_EXISTS


class UnsupportedAvatar(ApplicationError):
    code: StrEnum = UserErrorCode.UNSUPPORTED_AVATAR


class AvatarNotFound(NotFound):
    code: StrEnum = UserErrorCode.AVATAR_NOT_FOUND


class OAuthFailed(ApplicationError):
    code: StrEnum = UserErrorCode.OAUTH_FAILED


class OAuthNotConfigured(ServiceUnavailable):
    code: StrEnum = UserErrorCode.OAUTH_NOT_CONFIGURED


class OAuthAccountNotFound(NotFound):
    code: StrEnum = UserErrorCode.OAUTH_ACCOUNT_NOT_FOUND


class EmailNotVerified(Conflict):
    """An account uses this address, but nobody has shown that it is theirs."""

    code: StrEnum = UserErrorCode.EMAIL_NOT_VERIFIED


class ApiTokenNotFound(NotFound):
    code: StrEnum = UserErrorCode.API_TOKEN_NOT_FOUND


class ApiTokenReadOnly(Forbidden):
    code: StrEnum = UserErrorCode.API_TOKEN_READ_ONLY
