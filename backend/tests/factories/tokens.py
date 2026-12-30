"""Token payload builders — for exercising ``decode`` branches directly."""

from datetime import timedelta

from shared.domain import clock
from tests.factories import users as u
from users.domain.enums import TokenType, UserRole
from users.domain.ids import UserID
from users.domain.tokens import TokenPayload


def make_token_payload(
    *,
    user_id: UserID | None = None,
    role: UserRole = UserRole.USER,
    token_type: TokenType = TokenType.REFRESH,
    lifetime_seconds: int = 3600,
) -> TokenPayload:
    issued_at = clock.now()
    return TokenPayload(
        user_id=user_id if user_id is not None else u.USER_ID,
        role=role,
        token_type=token_type,
        issued_at=issued_at,
        expires_at=issued_at + timedelta(seconds=lifetime_seconds),
    )
