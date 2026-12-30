"""In-memory :class:`IRefreshTokenDenylist`. TTL is recorded but not expired."""

from datetime import datetime

from users.application.ports.token_denylist import IRefreshTokenDenylist
from users.domain.ids import UserID


class FakeRefreshTokenDenylist(IRefreshTokenDenylist):
    def __init__(self) -> None:
        self.revoked: dict[str, int] = {}
        self.user_cutoffs: dict[UserID, datetime] = {}

    async def revoke(self, token: str, ttl_seconds: int) -> None:
        self.revoked[token] = ttl_seconds

    async def is_revoked(self, token: str) -> bool:
        return token in self.revoked

    async def revoke_user_tokens_before(
        self, user_id: UserID, cutoff: datetime, ttl_seconds: int
    ) -> None:
        self.user_cutoffs[user_id] = cutoff

    async def is_user_revoked(self, user_id: UserID, issued_at: datetime) -> bool:
        cutoff = self.user_cutoffs.get(user_id)
        return cutoff is not None and issued_at < cutoff
