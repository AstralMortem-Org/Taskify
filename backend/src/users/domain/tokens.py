from dataclasses import dataclass
from datetime import datetime

from users.domain.enums import TokenType, UserRole
from users.domain.ids import UserID


@dataclass(slots=True, frozen=True)
class TokenPayload:
    user_id: UserID
    role: UserRole
    token_type: TokenType
    issued_at: datetime
    expires_at: datetime
