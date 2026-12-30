from shared.application.handlers import CommandHandler
from users.application.commands import AuthTokensResultDTO, RefreshTokensCommand
from users.application.exceptions import InvalidToken
from users.application.ports.token_denylist import IRefreshTokenDenylist
from users.application.ports.tokens import ITokens
from users.application.ports.uow import IUserUnitOfWork
from users.domain.entities import User
from users.domain.enums import TokenType
from users.domain.ids import UserID
from users.domain.tokens import TokenPayload


class RefreshTokensCommandHandler(
    CommandHandler[RefreshTokensCommand, AuthTokensResultDTO]
):
    def __init__(
        self, uow: IUserUnitOfWork, tokens: ITokens, denylist: IRefreshTokenDenylist
    ):
        self._uow = uow
        self._tokens = tokens
        self._denylist = denylist

    async def handle(self, cmd: RefreshTokensCommand) -> AuthTokensResultDTO:
        token = await self._verify_token(cmd.refresh_token)
        async with self._uow:
            user = await self._get_user(token.user_id)
            return self._issue_tokens(user)

    async def _verify_token(self, refresh_token: str) -> TokenPayload:
        payload = self._tokens.decode(refresh_token)
        if payload.token_type is not TokenType.REFRESH:
            raise InvalidToken(
                {"token_type": payload.token_type.value}, msg="Refresh token required"
            )
        if await self._denylist.is_revoked(refresh_token):
            raise InvalidToken(msg="Token has been revoked")
        if await self._denylist.is_user_revoked(payload.user_id, payload.issued_at):
            raise InvalidToken(msg="Token was issued before the user logged out")
        return payload

    async def _get_user(self, uid: UserID) -> User:
        user = await self._uow.users.get(uid)
        if user is None or not user.is_active:
            raise InvalidToken(msg="User is inactive or no longer exists")
        return user

    def _issue_tokens(self, user: User) -> AuthTokensResultDTO:
        return AuthTokensResultDTO(
            access_token=self._tokens.create_access_token(user.id, user.role),
            refresh_token=self._tokens.create_refresh_token(user.id, user.role),
        )
