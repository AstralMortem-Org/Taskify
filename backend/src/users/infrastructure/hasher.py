import asyncio
from functools import cached_property

from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from pwdlib.hashers.bcrypt import BcryptHasher

from users.application.ports.hasher import IHasher
from users.domain.value_objects import HashedPassword


class PwdlibHasher(IHasher):
    """argon2 for new hashes; bcrypt ones still verify. Hashing is CPU-bound, so
    every call runs on the default executor. Build once per process."""

    def __init__(self) -> None:
        self._password_hash = PasswordHash((Argon2Hasher(), BcryptHasher()))

    @cached_property
    def _dummy_hash(self) -> str:
        return self._password_hash.hash("dummy-password-for-timing")

    async def hash(self, plain: str) -> HashedPassword:
        return HashedPassword(await asyncio.to_thread(self._password_hash.hash, plain))

    async def verify(self, plain: str, hashed: HashedPassword | None) -> bool:
        if hashed is None:
            await asyncio.to_thread(self._password_hash.verify, plain, self._dummy_hash)
            return False
        return await asyncio.to_thread(self._password_hash.verify, plain, hashed.value)
