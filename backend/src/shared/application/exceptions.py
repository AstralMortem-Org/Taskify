from enum import StrEnum, auto
from typing import Any


class ApplicationErrorCode(StrEnum):
    APPLICATION_ERROR = auto()
    NOT_FOUND = auto()
    FORBIDDEN = auto()
    CONFLICT = auto()
    UNAUTHORIZED = auto()
    SERVICE_UNAVAILABLE = auto()


class ApplicationError(Exception):
    code: StrEnum = ApplicationErrorCode.APPLICATION_ERROR
    extra: dict[str, Any] = {}  # noqa: RUF012

    def __init__(
        self, extra: dict[str, Any] | None = None, msg: str | None = None
    ) -> None:
        self.extra = dict(self.__class__.extra)
        if extra is not None:
            self.extra.update(extra)
        if msg is not None:
            self.extra["extra_msg"] = msg


class NotFound(ApplicationError):
    code: StrEnum = ApplicationErrorCode.NOT_FOUND


class Forbidden(ApplicationError):
    code: StrEnum = ApplicationErrorCode.FORBIDDEN


class Conflict(ApplicationError):
    code: StrEnum = ApplicationErrorCode.CONFLICT


class Unauthorized(ApplicationError):
    code: StrEnum = ApplicationErrorCode.UNAUTHORIZED


class ServiceUnavailable(ApplicationError):
    code: StrEnum = ApplicationErrorCode.SERVICE_UNAVAILABLE
