from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from shared.application.exceptions import Forbidden, Unauthorized
from users.application.commands import UseApiTokenCommand
from users.application.exceptions import InvalidToken
from users.domain.entities import API_TOKEN_PREFIX
from users.domain.enums import TokenType, UserRole
from users.domain.ids import UserID
from users.domain.tokens import TokenPayload
from users.presentation.providers import (
    RefreshTokenDenylistDep,
    TokensDep,
    UseApiTokenCommandHandlerDep,
)

_bearer = HTTPBearer(auto_error=False)
CredentialsDep = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]


async def get_token_payload(
    credentials: CredentialsDep,
    tokens: TokensDep,
    denylist: RefreshTokenDenylistDep,
) -> TokenPayload:
    if credentials is None:
        raise Unauthorized(msg="Not authenticated")
    payload = tokens.decode(credentials.credentials)
    if payload.token_type is not TokenType.ACCESS:
        raise InvalidToken(
            {"token_type": payload.token_type.value}, msg="Access token required"
        )
    # Honour "log out everywhere": an access token minted before the user's logout
    # cutoff is rejected even though it hasn't expired yet. One Redis read per
    # authenticated request.
    if await denylist.is_user_revoked(payload.user_id, payload.issued_at):
        raise InvalidToken(msg="Token was issued before the user logged out")
    return payload


TokenPayloadDep = Annotated[TokenPayload, Depends(get_token_payload)]


async def get_session_user_id(payload: TokenPayloadDep) -> UserID:
    return payload.user_id


# For what an API token must not do: change the account or make more tokens.
SessionUIDDep = Annotated[UserID, Depends(get_session_user_id)]


async def get_current_user_id(
    credentials: CredentialsDep,
    tokens: TokensDep,
    denylist: RefreshTokenDenylistDep,
    use_api_token: UseApiTokenCommandHandlerDep,
) -> UserID:
    if credentials and credentials.credentials.startswith(API_TOKEN_PREFIX):
        return await use_api_token.handle(UseApiTokenCommand(credentials.credentials))
    return (await get_token_payload(credentials, tokens, denylist)).user_id


UIDDep = Annotated[UserID, Depends(get_current_user_id)]


async def get_current_role(payload: TokenPayloadDep) -> UserRole:
    return payload.role


RoleDep = Annotated[UserRole, Depends(get_current_role)]


def require_roles(
    *roles: UserRole,
) -> Callable[[TokenPayload], Awaitable[TokenPayload]]:
    async def guard(payload: TokenPayloadDep) -> TokenPayload:
        if payload.role not in roles:
            raise Forbidden(
                {"required_roles": [role.value for role in roles]},
                msg="Insufficient role",
            )
        return payload

    return guard


AdminDep = Annotated[TokenPayload, Depends(require_roles(UserRole.ADMIN))]
