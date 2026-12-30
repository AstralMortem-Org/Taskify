"""In-memory :class:`IHasher` implementation.

The digest scheme is intentionally trivial and reversible-by-convention so that
``verify(plain, hash(plain))`` is always ``True`` without real hashing.
Factories reuse :func:`fake_digest` when seeding users, so a user built by the
factories always verifies against its plaintext password (see
``tests.factories.users``).
"""

from users.application.ports.hasher import IHasher
from users.domain.value_objects import HashedPassword

_PREFIX = "fakehash::"


def fake_digest(plain: str) -> HashedPassword:
    """The single source of truth for how the fake hasher encodes a password."""
    return HashedPassword(f"{_PREFIX}{plain}")


class FakeHasher(IHasher):
    def __init__(self) -> None:
        self.hash_calls: list[str] = []
        self.verify_calls: list[tuple[str, HashedPassword | None]] = []

    async def hash(self, plain: str) -> HashedPassword:
        self.hash_calls.append(plain)
        return fake_digest(plain)

    async def verify(self, plain: str, hashed: HashedPassword | None) -> bool:
        self.verify_calls.append((plain, hashed))
        return hashed is not None and fake_digest(plain) == hashed
