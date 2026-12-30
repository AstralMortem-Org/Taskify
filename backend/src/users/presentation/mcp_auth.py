import uuid

from fastmcp.server.auth import AccessToken, TokenVerifier
from fastmcp.server.dependencies import get_access_token

from shared.application.exceptions import Unauthorized
from shared.infrastructure.celery.di import inject_fastapi
from users.application.commands import UseApiTokenCommand
from users.application.exceptions import InvalidToken
from users.domain.entities import API_TOKEN_PREFIX
from users.domain.enums import ApiTokenAccess
from users.domain.ids import UserID
from users.presentation.providers import UseApiTokenCommandHandlerDep

MCP_SCOPE = "mcp"
WRITE_SCOPE = "write"


@inject_fastapi
async def _get_handler(handler: UseApiTokenCommandHandlerDep):
    return handler


class ApiTokenVerifier(TokenVerifier):
    """Lets in the API tokens of users who have turned MCP on, and nothing else."""

    def __init__(self) -> None:
        super().__init__(required_scopes=[MCP_SCOPE])

    async def verify_token(self, token: str) -> AccessToken | None:
        if not token.startswith(API_TOKEN_PREFIX):
            return None
        try:
            use = await (await _get_handler()).handle(UseApiTokenCommand(token))
        except InvalidToken:
            return None
        scopes = [MCP_SCOPE] if use.mcp_enabled else []
        if use.access is ApiTokenAccess.FULL:
            scopes.append(WRITE_SCOPE)
        return AccessToken(token=token, client_id=str(use.user_id), scopes=scopes)


def current_user_id() -> UserID:
    token = get_access_token()
    if token is None:
        raise Unauthorized
    return UserID(uuid.UUID(token.client_id))
