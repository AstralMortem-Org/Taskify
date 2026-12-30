"""User test data — the single source of truth.

Every test that needs a :class:`User` builds it through :func:`make_user`;
never inline a field list. Override only the field under test:

    user = make_user(is_active=False)

The default password digest is produced with the fake hasher's scheme
(:func:`tests.fakes.fake_digest`) so a seeded user always verifies against
:data:`PASSWORD` in login tests.
"""

import uuid

from tests.fakes.hasher import fake_digest
from users.domain.entities import User
from users.domain.enums import OAuthProvider, UserRole
from users.domain.ids import UserID
from users.domain.value_objects import Email, HashedPassword, OAuthIdentity

# -- canonical fixtures ---------------------------------------------------
USER_ID = UserID(uuid.UUID("00000000-0000-0000-0000-000000000001"))
OTHER_USER_ID = UserID(uuid.UUID("00000000-0000-0000-0000-000000000002"))
EMAIL = "user@example.com"
PASSWORD = "correct horse battery staple"
USERNAME = "ada"
FULL_NAME = "Ada Lovelace"


def make_user(
    *,
    id: UserID | None = None,
    email: str = EMAIL,
    username: str = USERNAME,
    full_name: str | None = FULL_NAME,
    avatar: str | None = None,
    password: str = PASSWORD,
    hashed_password: HashedPassword | None = None,
    role: UserRole = UserRole.USER,
    is_active: bool = True,
    email_verified: bool = True,
) -> User:
    """Build a fully-hashed :class:`User`.

    Pass ``password`` (plaintext) to get a digest the fake hasher accepts, or
    ``hashed_password`` to control the stored digest directly.
    """
    return User(
        id=id if id is not None else USER_ID,
        email=Email(email),
        username=username,
        full_name=full_name,
        avatar=avatar,
        password=hashed_password
        if hashed_password is not None
        else fake_digest(password),
        role=role,
        is_active=is_active,
        email_verified=email_verified,
    )


def make_oauth_identity(
    *, account_id: str = "gh-1", email: str = EMAIL, access_token: str = "gh-token"
) -> OAuthIdentity:
    return OAuthIdentity(
        provider=OAuthProvider.GITHUB,
        account_id=account_id,
        email=Email(email),
        access_token=access_token,
    )
