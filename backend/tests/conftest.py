"""Shared fixtures: one fresh fake per test, wired for handler construction.

Handlers take their dependencies as constructor args typed against the port
Protocols, so a test just grabs the fakes it needs and injects them:

    async def test_login_ok(uow, hasher, tokens):
        uow.users.seed(f.make_user())
        handler = LoginCommandHandler(uow, hasher, tokens)
        ...
"""

import pytest

from tests.fakes import (
    FakeBoardUnitOfWork,
    FakeCacheClient,
    FakeEmailSender,
    FakeHasher,
    FakeHealthProbe,
    FakeOAuthClient,
    FakeRefreshTokenDenylist,
    FakeStorage,
    FakeTokens,
    FakeUnitOfWork,
)


@pytest.fixture
def uow() -> FakeUnitOfWork:
    return FakeUnitOfWork()


@pytest.fixture
def boards_uow() -> FakeBoardUnitOfWork:
    return FakeBoardUnitOfWork()


@pytest.fixture
def oauth_client() -> FakeOAuthClient:
    return FakeOAuthClient()


@pytest.fixture
def hasher() -> FakeHasher:
    return FakeHasher()


@pytest.fixture
def tokens() -> FakeTokens:
    return FakeTokens()


@pytest.fixture
def cache() -> FakeCacheClient:
    return FakeCacheClient()


@pytest.fixture
def storage() -> FakeStorage:
    return FakeStorage()


@pytest.fixture
def health_probe() -> FakeHealthProbe:
    return FakeHealthProbe()


@pytest.fixture
def email_sender() -> FakeEmailSender:
    return FakeEmailSender()


@pytest.fixture
def denylist() -> FakeRefreshTokenDenylist:
    return FakeRefreshTokenDenylist()
