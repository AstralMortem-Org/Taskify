"""In-memory implementations of the application ports (owned boundaries).

Import fakes from here; they are wired into fixtures in ``tests/conftest.py``.
``unittest.mock`` is reserved for un-owned boundaries (SQLAlchemy session,
httpx, boto3, redis, PyJWT) — everything the app defines a Protocol for gets a
hand-written fake so the tests exercise the real contract.
"""

from tests.fakes.cache import FakeCacheClient
from tests.fakes.email import FakeEmailSender, SentEmail
from tests.fakes.hasher import FakeHasher, fake_digest
from tests.fakes.health import FakeHealthProbe
from tests.fakes.oauth import FakeOAuthClient
from tests.fakes.storage import FakeStorage
from tests.fakes.token_denylist import FakeRefreshTokenDenylist
from tests.fakes.tokens import FakeTokens
from tests.fakes.uow import (
    FakeBoardUnitOfWork,
    FakeNotificationUnitOfWork,
    FakeUnitOfWork,
    FakeUserRepository,
    FakeWorkspaceUnitOfWork,
)

__all__ = [
    "FakeBoardUnitOfWork",
    "FakeCacheClient",
    "FakeEmailSender",
    "FakeHasher",
    "FakeHealthProbe",
    "FakeNotificationUnitOfWork",
    "FakeOAuthClient",
    "FakeRefreshTokenDenylist",
    "FakeStorage",
    "FakeTokens",
    "FakeUnitOfWork",
    "FakeUserRepository",
    "FakeWorkspaceUnitOfWork",
    "SentEmail",
    "fake_digest",
]
