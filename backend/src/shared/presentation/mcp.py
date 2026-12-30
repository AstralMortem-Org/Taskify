from collections.abc import Awaitable, Callable, Sequence
from functools import wraps
from typing import Any

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.auth import AuthProvider
from pydantic import ValidationError

from shared.application.exceptions import ApplicationError
from shared.domain.exceptions import DomainError


def with_readable_errors[**P, T](
    tool: Callable[P, Awaitable[T]],
) -> Callable[P, Awaitable[T]]:
    """Our own errors tell the assistant what to do differently; others stay hidden."""

    @wraps(tool)
    async def run(*args: P.args, **kwargs: P.kwargs) -> T:
        try:
            return await tool(*args, **kwargs)
        except (ApplicationError, DomainError) as error:
            text = error.code.value.replace("_", " ")
            raise ToolError(f"{text} {error.extra or ''}".strip()) from error
        except ValidationError as error:
            problems = [
                f"{'.'.join(map(str, item['loc']))}: {item['msg']}"
                for item in error.errors()
            ]
            raise ToolError("; ".join(problems)) from error

    return run


def create_mcp(
    *,
    name: str,
    instructions: str,
    auth: AuthProvider | None,
    registrations: Sequence[Callable[[FastMCP], None]],
) -> FastMCP:
    """Build the server from module parts. Module wiring lives in ``main.py``."""
    mcp: FastMCP[Any] = FastMCP(
        name, instructions=instructions, auth=auth, mask_error_details=True
    )
    for register in registrations:
        register(mcp)
    return mcp
