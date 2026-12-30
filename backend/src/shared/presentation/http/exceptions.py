from collections.abc import Iterator, Mapping
from enum import StrEnum

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from shared.application.exceptions import ApplicationError, ApplicationErrorCode
from shared.domain.exceptions import DomainError, DomainErrorCode

# Shared codes. Each module adds its own map (e.g. users/presentation/errors.py)
# through create_app(error_statuses=...). Codes are rendered by value, so keep
# them unique across modules.
ERROR_STATUS: dict[StrEnum, int] = {
    ApplicationErrorCode.APPLICATION_ERROR: status.HTTP_400_BAD_REQUEST,
    ApplicationErrorCode.NOT_FOUND: status.HTTP_404_NOT_FOUND,
    ApplicationErrorCode.FORBIDDEN: status.HTTP_403_FORBIDDEN,
    ApplicationErrorCode.CONFLICT: status.HTTP_409_CONFLICT,
    ApplicationErrorCode.UNAUTHORIZED: status.HTTP_401_UNAUTHORIZED,
    ApplicationErrorCode.SERVICE_UNAVAILABLE: status.HTTP_503_SERVICE_UNAVAILABLE,
    DomainErrorCode.DOMAIN_ERROR: status.HTTP_400_BAD_REQUEST,
    DomainErrorCode.VALIDATION_ERROR: status.HTTP_422_UNPROCESSABLE_CONTENT,
    DomainErrorCode.INVALID_PAGE_PARAM: status.HTTP_422_UNPROCESSABLE_CONTENT,
    DomainErrorCode.CONFLICT: status.HTTP_409_CONFLICT,
    DomainErrorCode.UNPROCESSABLE_ENTITY: status.HTTP_422_UNPROCESSABLE_CONTENT,
}


def _subclasses[E: Exception](cls: type[E]) -> Iterator[type[E]]:
    yield cls
    for sub in cls.__subclasses__():
        yield sub
        yield from _subclasses(sub)


def _check_complete(statuses: Mapping[StrEnum, int]) -> None:
    """Every code of every imported error class must map to an HTTP status,
    or the app refuses to boot."""
    enums = {type(exc.code) for exc in _subclasses(ApplicationError)}
    enums |= {type(exc.code) for exc in _subclasses(DomainError)}
    unmapped = {code for enum in enums for code in enum if code not in statuses}
    if unmapped:
        raise RuntimeError(f"Unmapped error codes: {unmapped}")


def _payload(code: str, extra: dict) -> dict:
    return {"error": {"code": code, "extra": extra}}


def register_exception_handlers(
    app: FastAPI, *module_statuses: Mapping[StrEnum, int]
) -> None:
    statuses: dict[StrEnum, int] = dict(ERROR_STATUS)
    for module_status in module_statuses:
        statuses.update(module_status)
    _check_complete(statuses)

    async def application_error_handler(
        request: Request, exc: ApplicationError
    ) -> JSONResponse:
        http_status = statuses[exc.code]
        headers = (
            {"WWW-Authenticate": "Bearer"}
            if http_status == status.HTTP_401_UNAUTHORIZED
            else None
        )
        return JSONResponse(
            status_code=http_status,
            content=_payload(exc.code.value, exc.extra),
            headers=headers,
        )

    async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=statuses[exc.code],
            content=_payload(exc.code.value, exc.extra),
        )

    app.add_exception_handler(ApplicationError, application_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(DomainError, domain_error_handler)  # type: ignore[arg-type]
