from collections.abc import Iterable
from datetime import timedelta

from sqlalchemy import delete, func, or_, select, update

from shared.domain import clock
from shared.infrastructure.db.repository import BaseSARepository
from users.domain.entities import ApiToken, OAuthAccount, User
from users.domain.enums import OAuthProvider, UserRole
from users.domain.ids import ApiTokenID, OAuthAccountID, UserID
from users.domain.repository import IApiTokenRepository, IUserRepository
from users.domain.value_objects import Email, HashedPassword, OAuthIdentity
from users.infrastructure.orm import ApiTokenORM, OAuthAccountORM, UserORM


class SAUserRepository(BaseSARepository[User, UserORM, UserID], IUserRepository):
    orm_model = UserORM

    def map_to_entity(self, model: UserORM) -> User:
        return User(
            id=UserID(model.id),
            email=Email(model.email),
            username=model.username,
            full_name=model.full_name,
            avatar=model.avatar,
            password=HashedPassword(model.hashed_password),
            role=UserRole(model.role),
            is_active=model.is_active,
            email_verified=model.email_verified,
            email_notifications=model.email_notifications,
            oauth_accounts=[self._oauth_to_entity(a) for a in model.oauth_accounts],
        )

    def map_to_model(self, entity: User) -> UserORM:
        model = UserORM(id=entity.id.value, oauth_accounts=[])
        self.update_model(model, entity)
        return model

    def update_model(self, model: UserORM, entity: User) -> None:
        model.email = entity.email.value
        model.username = entity.username
        model.full_name = entity.full_name
        model.avatar = entity.avatar
        model.hashed_password = entity.password.value
        model.role = entity.role.value
        model.is_active = entity.is_active
        model.email_verified = entity.email_verified
        model.email_notifications = entity.email_notifications

        existing = {account.id: account for account in model.oauth_accounts}
        model.oauth_accounts = [
            self._update_oauth_model(
                existing.get(account.id.value) or OAuthAccountORM(id=account.id.value),
                account.identity,
            )
            for account in entity.oauth_accounts
        ]

    @staticmethod
    def _oauth_to_entity(model: OAuthAccountORM) -> OAuthAccount:
        return OAuthAccount(
            id=OAuthAccountID(model.id),
            identity=OAuthIdentity(
                provider=OAuthProvider(model.oauth_name),
                account_id=model.account_id,
                email=Email(model.account_email),
                access_token=model.access_token,
                refresh_token=model.refresh_token,
                expires_at=model.expires_at,
            ),
        )

    @staticmethod
    def _update_oauth_model(
        model: OAuthAccountORM, identity: OAuthIdentity
    ) -> OAuthAccountORM:
        model.oauth_name = identity.provider.value
        model.account_id = identity.account_id
        model.account_email = identity.email.value
        model.access_token = identity.access_token
        model.refresh_token = identity.refresh_token
        model.expires_at = identity.expires_at
        return model

    async def get_by_email(self, email: Email) -> User | None:
        return await self._first(UserORM.email == email.value)

    async def get_by_username(self, username: str) -> User | None:
        return await self._first(UserORM.username == username)

    async def get_by_login(self, login: str) -> User | None:
        return await self._first(
            UserORM.email == login.strip().lower()
        ) or await self._first(UserORM.username == login.strip())

    async def get_by_oauth(
        self, provider: OAuthProvider, account_id: str
    ) -> User | None:
        return await self._first(
            UserORM.oauth_accounts.any(
                (OAuthAccountORM.oauth_name == provider.value)
                & (OAuthAccountORM.account_id == account_id)
            )
        )

    async def list_by_ids(self, ids: Iterable[UserID]) -> list[User]:
        rows = await self._session.scalars(
            select(UserORM).where(UserORM.id.in_([id.value for id in ids]))
        )
        return [self.map_to_entity(row) for row in rows]

    async def search(self, text: str, *, exclude: UserID, limit: int) -> list[User]:
        rows = await self._session.scalars(
            select(UserORM)
            .where(
                or_(
                    UserORM.email.icontains(text, autoescape=True),
                    UserORM.username.icontains(text, autoescape=True),
                ),
                UserORM.id != exclude.value,
                UserORM.is_active,
            )
            .order_by(func.length(UserORM.email), UserORM.email)
            .limit(limit)
        )
        return [self.map_to_entity(row) for row in rows]

    async def _first(self, condition) -> User | None:
        model = await self._session.scalar(select(UserORM).where(condition).limit(1))
        return self.map_to_entity(model) if model is not None else None


class SAApiTokenRepository(
    BaseSARepository[ApiToken, ApiTokenORM, ApiTokenID], IApiTokenRepository
):
    orm_model = ApiTokenORM

    def map_to_entity(self, model: ApiTokenORM) -> ApiToken:
        return ApiToken(
            id=ApiTokenID(model.id),
            user_id=UserID(model.user_id),
            name=model.name,
            token_hash=model.token_hash,
            created_at=model.created_at,
            last_used_at=model.last_used_at,
        )

    def map_to_model(self, entity: ApiToken) -> ApiTokenORM:
        return ApiTokenORM(
            id=entity.id.value,
            user_id=entity.user_id.value,
            name=entity.name,
            token_hash=entity.token_hash,
            created_at=entity.created_at,
        )

    async def use(self, token_hash: str) -> UserID | None:
        row = (
            await self._session.execute(
                select(ApiTokenORM.id, ApiTokenORM.user_id, ApiTokenORM.last_used_at)
                .join(UserORM, UserORM.id == ApiTokenORM.user_id)
                .where(ApiTokenORM.token_hash == token_hash, UserORM.is_active)
            )
        ).first()
        if row is None:
            return None
        now = clock.now()
        # Not a write per request: the minute is close enough.
        if not row.last_used_at or now - row.last_used_at > timedelta(minutes=1):
            await self._session.execute(
                update(ApiTokenORM)
                .where(ApiTokenORM.id == row.id)
                .values(last_used_at=now)
            )
        return UserID(row.user_id)

    async def list_by_user(self, user_id: UserID) -> list[ApiToken]:
        rows = await self._session.scalars(
            select(ApiTokenORM)
            .where(ApiTokenORM.user_id == user_id.value)
            .order_by(ApiTokenORM.created_at)
        )
        return [self.map_to_entity(row) for row in rows]

    async def delete_by_user(self, user_id: UserID) -> None:
        await self._session.execute(
            delete(ApiTokenORM).where(ApiTokenORM.user_id == user_id.value)
        )
