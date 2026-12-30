from enum import StrEnum, auto
from typing import Any


class DomainErrorCode(StrEnum):
    DOMAIN_ERROR = auto()
    VALIDATION_ERROR = auto()
    INVALID_PAGE_PARAM = auto()
    CONFLICT = auto()
    UNPROCESSABLE_ENTITY = auto()


class DomainError(Exception):
    code: StrEnum = DomainErrorCode.DOMAIN_ERROR
    extra: dict[str, Any] = {}  # noqa: RUF012

    def __init__(
        self, extra: dict[str, Any] | None = None, msg: str | None = None
    ) -> None:
        self.extra = dict(self.__class__.extra)
        if extra is not None:
            self.extra.update(extra)
        if msg is not None:
            self.extra["extra_msg"] = msg


class ValidationError(DomainError):
    code: StrEnum = DomainErrorCode.VALIDATION_ERROR


class InvalidPageParam(ValidationError):
    code: StrEnum = DomainErrorCode.INVALID_PAGE_PARAM


class Conflict(DomainError):
    code: StrEnum = DomainErrorCode.CONFLICT


class UnprocessableEntity(DomainError):
    code: StrEnum = DomainErrorCode.UNPROCESSABLE_ENTITY
