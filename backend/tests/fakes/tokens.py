"""In-memory :class:`ITokens` implementation.

Tokens are opaque, deterministic strings that round-trip through an internal
registry instead of real JWTs. ``decode`` mirrors ``JWTTokens.decode`` by
raising :class:`InvalidToken` on an unknown/garbage token. Use
:meth:`FakeTokens.register` to plant an arbitrary payload (e.g. an expired or
malformed token) for a decode-path test.
"""

import uuid
from datetime import timedelta

from shared.domain import clock
from users.application.exceptions import InvalidToken
from users.application.ports.tokens import ITokens
from users.domain.enums import TokenType, UserRole
from users.domain.ids import UserID
from users.domain.tokens import TokenPayload
from users.domain.value_objects import Email


class FakeTokens(ITokens):
    def __init__(self) -> None:
        self._issued: dict[str, TokenPayload] = {}
        self._counter = 0

    def create_access_token(self, user_id: UserID, role: UserRole) -> str:
        return self._mint(user_id, role, TokenType.ACCESS)

    def create_refresh_token(self, user_id: UserID, role: UserRole) -> str:
        return self._mint(user_id, role, TokenType.REFRESH)

    def create_password_reset_token(self, user_id: UserID, role: UserRole) -> str:
        return self._mint(user_id, role, TokenType.PASSWORD_RESET)

    def create_email_verification_token(self, user_id: UserID, email: Email) -> str:
        return f"verify.{user_id.value}.{email.value}"

    def read_email_verification_token(self, token: str) -> tuple[UserID, Email]:
        kind, _, rest = token.partition(".")
        user_id, _, email = rest.partition(".")
        if kind != "verify":
            raise InvalidToken({"reason": "wrong type"})
        return UserID(uuid.UUID(user_id)), Email(email)

    def create_oauth_state(self) -> str:
        return "valid-state"

    def verify_oauth_state(self, state: str) -> None:
        if state != "valid-state":
            raise InvalidToken({"reason": "bad state"})

    def decode(self, token: str) -> TokenPayload:
        payload = self._issued.get(token)
        if payload is None:
            raise InvalidToken({"reason": "unknown token"})
        return payload

    # -- test helpers ----------------------------------------------------
    def register(self, token: str, payload: TokenPayload) -> str:
        """Plant a payload so ``decode(token)`` returns it."""
        self._issued[token] = payload
        return token

    def _mint(self, user_id: UserID, role: UserRole, token_type: TokenType) -> str:
        self._counter += 1
        token = f"{token_type.value}.{user_id.value}.{self._counter}"
        issued_at = clock.now()
        self._issued[token] = TokenPayload(
            user_id=user_id,
            role=role,
            token_type=token_type,
            issued_at=issued_at,
            expires_at=issued_at + timedelta(hours=1),
        )
        return token
