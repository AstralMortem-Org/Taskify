from datetime import datetime
from typing import Protocol

from users.domain.ids import UserID


class IRefreshTokenDenylist(Protocol):
    """Refresh-token revocation — logout writes here, refresh checks it.

    Two granularities: a single token (``revoke``/``is_revoked``) and every token
    a user holds, via a cutoff (``revoke_user_tokens_before``/``is_user_revoked``)
    so a logout can invalidate older sessions as well as the presented token.
    """

    async def revoke(self, token: str, ttl_seconds: int) -> None: ...
    async def is_revoked(self, token: str) -> bool: ...
    async def revoke_user_tokens_before(
        self, user_id: UserID, cutoff: datetime, ttl_seconds: int
    ) -> None: ...
    async def is_user_revoked(self, user_id: UserID, issued_at: datetime) -> bool: ...
