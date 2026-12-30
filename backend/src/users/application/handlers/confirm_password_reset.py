from shared.application.handlers import CommandHandler
from shared.domain import clock
from users.application.commands import ConfirmPasswordResetCommand
from users.application.exceptions import InvalidToken
from users.application.ports.hasher import IHasher
from users.application.ports.token_denylist import IRefreshTokenDenylist
from users.application.ports.tokens import ITokens
from users.application.ports.uow import IUserUnitOfWork
from users.domain.entities import User
from users.domain.enums import TokenType
from users.domain.ids import UserID
from users.domain.tokens import TokenPayload


class ConfirmPasswordResetCommandHandler(
    CommandHandler[ConfirmPasswordResetCommand, None]
):
    def __init__(
        self,
        uow: IUserUnitOfWork,
        tokens: ITokens,
        hasher: IHasher,
        denylist: IRefreshTokenDenylist,
        refresh_token_lifetime: int,
    ):
        self._uow = uow
        self._tokens = tokens
        self._hasher = hasher
        self._denylist = denylist
        self._refresh_token_lifetime = refresh_token_lifetime

    async def handle(self, cmd: ConfirmPasswordResetCommand) -> None:
        payload = self._verify_token(cmd.token)
        async with self._uow:
            user = await self._get_user(payload.user_id)
            user.change_password(await self._hasher.hash(cmd.new_password))
            await self._uow.users.update(user)
            # Whoever got into the account may have left a way back in.
            await self._uow.api_tokens.delete_by_user(user.id)
            await self._uow.commit()
        # Whoever else is signed in may be the reason for the reset.
        await self._denylist.revoke_user_tokens_before(
            user.id, cutoff=clock.now(), ttl_seconds=self._refresh_token_lifetime
        )

    def _verify_token(self, token: str) -> TokenPayload:
        payload = self._tokens.decode(token)
        if payload.token_type is not TokenType.PASSWORD_RESET:
            raise InvalidToken(
                {"token_type": payload.token_type.value},
                msg="Password reset token required",
            )
        return payload

    async def _get_user(self, uid: UserID) -> User:
        user = await self._uow.users.get(uid)
        if user is None or not user.is_active:
            raise InvalidToken(msg="User is inactive or no longer exists")
        return user
