from collections.abc import Iterable
from typing import Protocol

from shared.domain.repository import IRepository
from users.domain.entities import ApiToken, User
from users.domain.enums import OAuthProvider
from users.domain.ids import ApiTokenID, UserID
from users.domain.value_objects import Email


class IUserRepository(IRepository[User, UserID], Protocol):
    async def get_by_email(self, email: Email) -> User | None: ...
    async def get_by_username(self, username: str) -> User | None: ...
    async def get_by_login(self, login: str) -> User | None:
        """``login`` is an email or a username; an email match wins."""
        ...

    async def get_by_oauth(
        self, provider: OAuthProvider, account_id: str
    ) -> User | None: ...
    async def list_by_ids(self, ids: Iterable[UserID]) -> list[User]: ...
    async def search(self, text: str, *, exclude: UserID, limit: int) -> list[User]: ...


class IApiTokenRepository(IRepository[ApiToken, ApiTokenID], Protocol):
    async def use(self, token_hash: str) -> UserID | None:
        """Whose token it is, if that user is active. Notes when it was used."""
        ...

    async def list_by_user(self, user_id: UserID) -> list[ApiToken]: ...
    async def delete_by_user(self, user_id: UserID) -> None: ...
