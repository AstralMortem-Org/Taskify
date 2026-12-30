import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from shared.domain import clock
from shared.infrastructure.config import JWTConfig
from users.application.exceptions import ExpiredToken, InvalidToken
from users.application.ports.tokens import ITokens
from users.domain.enums import TokenType, UserRole
from users.domain.ids import UserID
from users.domain.tokens import TokenPayload
from users.domain.value_objects import Email


class JWTTokens(ITokens):
    def __init__(self, config: JWTConfig):
        self._config = config

    def create_access_token(self, user_id: UserID, role: UserRole) -> str:
        return self._encode(
            user_id, role, TokenType.ACCESS, self._config.access_token_lifetime
        )

    def create_refresh_token(self, user_id: UserID, role: UserRole) -> str:
        return self._encode(
            user_id, role, TokenType.REFRESH, self._config.refresh_token_lifetime
        )

    def create_password_reset_token(self, user_id: UserID, role: UserRole) -> str:
        return self._encode(
            user_id,
            role,
            TokenType.PASSWORD_RESET,
            self._config.password_reset_token_lifetime,
        )

    def create_email_verification_token(self, user_id: UserID, email: Email) -> str:
        return self._sign(
            {
                "sub": str(user_id.value),
                "email": email.value,
                "type": TokenType.EMAIL_VERIFICATION.value,
            },
            clock.now(),
            self._config.email_verification_token_lifetime,
        )

    def read_email_verification_token(self, token: str) -> tuple[UserID, Email]:
        claims = self._claims(token)
        if claims.get("type") != TokenType.EMAIL_VERIFICATION:
            raise InvalidToken(msg="Email verification token required")
        return UserID(uuid.UUID(claims["sub"])), Email(claims["email"])

    def create_oauth_state(self) -> str:
        return self._sign(
            {"type": TokenType.OAUTH_STATE.value},
            clock.now(),
            self._config.oauth_state_lifetime,
        )

    def verify_oauth_state(self, state: str) -> None:
        if self._claims(state).get("type") != TokenType.OAUTH_STATE:
            raise InvalidToken(msg="OAuth state required")

    def _encode(
        self, user_id: UserID, role: UserRole, token_type: TokenType, lifetime: int
    ) -> str:
        issued_at = clock.now()
        claims = {
            "sub": str(user_id.value),
            "role": role.value,
            "type": token_type.value,
            # Float, not whole seconds: the logout cutoff is sub-second, so a
            # login right after a logout must still be issued after it.
            "iat": issued_at.timestamp(),
        }
        return self._sign(claims, issued_at, lifetime)

    def _sign(self, claims: dict[str, Any], issued_at: datetime, lifetime: int) -> str:
        return jwt.encode(
            {**claims, "exp": issued_at + timedelta(seconds=lifetime)},
            self._config.secret_key.get_secret_value(),
            algorithm=self._config.algorithm,
        )

    def _claims(self, token: str) -> dict[str, Any]:
        try:
            return jwt.decode(
                token,
                self._config.secret_key.get_secret_value(),
                algorithms=[self._config.algorithm],
            )
        except jwt.ExpiredSignatureError:
            raise ExpiredToken()
        except jwt.PyJWTError as exc:
            raise InvalidToken({"reason": str(exc)})

    def decode(self, token: str) -> TokenPayload:
        claims = self._claims(token)
        try:
            return TokenPayload(
                user_id=UserID(uuid.UUID(claims["sub"])),
                role=UserRole(claims["role"]),
                token_type=TokenType(claims["type"]),
                issued_at=datetime.fromtimestamp(claims["iat"], tz=UTC),
                expires_at=datetime.fromtimestamp(claims["exp"], tz=UTC),
            )
        except (KeyError, ValueError) as exc:
            raise InvalidToken({"reason": str(exc)})
