from pwdlib.hashers.bcrypt import BcryptHasher

from users.domain.value_objects import HashedPassword
from users.infrastructure.hasher import PwdlibHasher

hasher = PwdlibHasher()


async def test_hash_round_trips_through_verify():
    hashed = await hasher.hash("s3cret")

    assert hashed.value != "s3cret"
    assert await hasher.verify("s3cret", hashed)
    assert not await hasher.verify("wrong", hashed)


async def test_bcrypt_hashes_still_verify():
    hashed = HashedPassword(BcryptHasher(rounds=4).hash("s3cret"))

    assert await hasher.verify("s3cret", hashed)


async def test_missing_hash_never_verifies():
    assert not await hasher.verify("s3cret", None)
