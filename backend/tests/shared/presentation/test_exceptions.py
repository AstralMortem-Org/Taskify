import gc
from enum import StrEnum

import pytest
from fastapi import FastAPI

from boards.presentation.errors import ERROR_STATUS as BOARDS_ERROR_STATUS
from shared.application.exceptions import ApplicationError
from shared.presentation.http.exceptions import register_exception_handlers
from users.presentation.errors import ERROR_STATUS as USERS_ERROR_STATUS
from workspaces.presentation.errors import ERROR_STATUS as WORKSPACES_ERROR_STATUS

SHIPPED = (USERS_ERROR_STATUS, WORKSPACES_ERROR_STATUS, BOARDS_ERROR_STATUS)


class _Code(StrEnum):
    PROBE = "probe_code"


def test_boot_fails_when_an_error_code_is_unmapped():
    class _ProbeError(ApplicationError):
        code: StrEnum = _Code.PROBE

    try:
        with pytest.raises(RuntimeError, match="probe_code"):
            register_exception_handlers(FastAPI(), *SHIPPED)

        register_exception_handlers(FastAPI(), *SHIPPED, {_Code.PROBE: 418})
    finally:
        del _ProbeError
        gc.collect()  # drop the probe from ApplicationError.__subclasses__()


def test_all_shipped_codes_are_mapped():
    register_exception_handlers(FastAPI(), *SHIPPED)
