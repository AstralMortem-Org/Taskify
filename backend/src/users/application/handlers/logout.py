from datetime import datetime

from shared.application.handlers import CommandHandler
from shared.domain import clock
from users.application.commands import LogoutCommand
from users.application.exceptions import InvalidToken
from users.application.ports.token_denylist import IRefreshTokenDenylist
from users.application.ports.tokens import ITokens
from users.domain.enums import TokenType


class LogoutCommandHandler(CommandHandler[LogoutCommand, None]):
    def __init__(
        self,
        tokens: ITokens,
        denylist: IRefreshTokenDenylist,
        refresh_token_lifetime: int,
    ):
        self._tokens = tokens
        self._denylist = denylist
        self._refresh_token_lifetime = refresh_token_lifetime

    async def handle(self, cmd: LogoutCommand) -> None:
        # Logout is idempotent and non-leaky: an undecodable, expired, or
        # non-refresh token is simply nothing to revoke — never an error.
        try:
            payload = self._tokens.decode(cmd.refresh_token)
        except InvalidToken:
            return
        if payload.token_type is not TokenType.REFRESH:
            return

        now = clock.now()
        await self._revoke_presented_token(cmd.refresh_token, payload.expires_at, now)
        # Revoke every token issued before now: all of the user's older sessions,
        # not just the presented one. New logins (issued after) are unaffected.
        await self._denylist.revoke_user_tokens_before(
            payload.user_id, cutoff=now, ttl_seconds=self._refresh_token_lifetime
        )

    async def _revoke_presented_token(
        self, token: str, expires_at: datetime, now: datetime
    ) -> None:
        ttl_seconds = int((expires_at - now).total_seconds())
        if ttl_seconds > 0:
            await self._denylist.revoke(token, ttl_seconds)
