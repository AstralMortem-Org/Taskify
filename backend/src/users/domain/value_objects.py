import re
from dataclasses import dataclass

from shared.domain.value_objects import DefaultVO, ValueObject
from users.domain.enums import OAuthProvider

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass(slots=True, frozen=True)
class Email(DefaultVO[str]):
    def validate(self):
        normalized = self.value.strip().lower()
        if not _EMAIL_RE.match(normalized):
            raise ValueError({"email": self.value})
        object.__setattr__(self, "value", normalized)


@dataclass(slots=True, frozen=True)
class HashedPassword(DefaultVO[str]):
    """Already-hashed password digest; never a plaintext secret."""

    def validate(self):
        if not self.value:
            raise ValueError({"password": "empty"})


@dataclass(slots=True, frozen=True)
class OAuthIdentity(ValueObject):
    """What a provider vouches for after a completed sign-in."""

    provider: OAuthProvider
    account_id: str
    email: Email
    access_token: str
    refresh_token: str | None = None
    expires_at: int | None = None
