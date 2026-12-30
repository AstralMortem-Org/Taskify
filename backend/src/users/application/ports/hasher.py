from typing import Protocol

from users.domain.value_objects import HashedPassword


class IHasher(Protocol):
    async def hash(self, plain: str) -> HashedPassword: ...

    async def verify(self, plain: str, hashed: HashedPassword | None) -> bool:
        """``hashed=None`` costs the same as a real check and returns False, so
        unknown accounts can't be told apart by response time."""
        ...
