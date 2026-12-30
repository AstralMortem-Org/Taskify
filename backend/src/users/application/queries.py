from dataclasses import dataclass
from datetime import datetime
from typing import Self

from shared.application.queries import Query, QueryResultDTO
from users.domain.entities import ApiToken, OAuthAccount, User
from users.domain.enums import ApiTokenAccess, OAuthProvider, UserRole
from users.domain.ids import ApiTokenID, OAuthAccountID, UserID


@dataclass(slots=True, frozen=True)
class GetCurrentUserQuery(Query):
    user_id: UserID


@dataclass(slots=True, frozen=True)
class SearchUsersQuery(Query):
    user_id: UserID
    text: str


@dataclass(slots=True, frozen=True)
class GetAvatarUrlQuery(Query):
    user_id: UserID


@dataclass(slots=True, frozen=True)
class GetOAuthUrlQuery(Query):
    provider: OAuthProvider


@dataclass(slots=True, frozen=True)
class OAuthUrlResultDTO(QueryResultDTO):
    authorization_url: str
    state: str


@dataclass(slots=True, frozen=True)
class OAuthAccountResultDTO(QueryResultDTO):
    id: OAuthAccountID
    provider: OAuthProvider
    account_id: str
    account_email: str

    @classmethod
    def from_entity(cls, account: OAuthAccount) -> OAuthAccountResultDTO:
        return cls(
            id=account.id,
            provider=account.identity.provider,
            account_id=account.identity.account_id,
            account_email=account.identity.email.value,
        )


@dataclass(slots=True, frozen=True)
class UserResultDTO(QueryResultDTO):
    id: UserID
    email: str
    username: str
    full_name: str | None
    avatar: str | None
    role: UserRole
    is_active: bool
    email_verified: bool
    email_notifications: bool
    mcp_enabled: bool
    oauth_accounts: list[OAuthAccountResultDTO]

    @classmethod
    def from_entity(cls, user: User) -> UserResultDTO:
        return cls(
            id=user.id,
            email=user.email.value,
            username=user.username,
            full_name=user.full_name,
            avatar=user.avatar,
            role=user.role,
            is_active=user.is_active,
            email_verified=user.email_verified,
            email_notifications=user.email_notifications,
            mcp_enabled=user.mcp_enabled,
            oauth_accounts=[
                OAuthAccountResultDTO.from_entity(a) for a in user.oauth_accounts
            ],
        )


@dataclass(slots=True, frozen=True)
class UserSummaryResultDTO(QueryResultDTO):
    """What other users may see."""

    id: UserID
    email: str
    username: str
    full_name: str | None
    avatar: str | None
    email_verified: bool

    @classmethod
    def from_entity(cls, user: User) -> UserSummaryResultDTO:
        return cls(
            id=user.id,
            email=user.email.value,
            username=user.username,
            full_name=user.full_name,
            avatar=user.avatar,
            email_verified=user.email_verified,
        )


@dataclass(slots=True, frozen=True)
class ListApiTokensQuery(Query):
    user_id: UserID


@dataclass(slots=True, frozen=True)
class ApiTokenResultDTO(QueryResultDTO):
    id: ApiTokenID
    name: str
    created_at: datetime
    access: ApiTokenAccess
    is_enabled: bool
    expires_at: datetime | None
    last_used_at: datetime | None
    token: str | None = None  # known only when it is made

    @classmethod
    def from_entity(cls, entity: ApiToken, token: str | None = None) -> Self:
        return cls(
            id=entity.id,
            name=entity.name,
            created_at=entity.created_at,
            access=entity.access,
            is_enabled=entity.is_enabled,
            expires_at=entity.expires_at,
            last_used_at=entity.last_used_at,
            token=token,
        )


@dataclass(slots=True, frozen=True)
class ApiTokenUseResultDTO(QueryResultDTO):
    user_id: UserID
    access: ApiTokenAccess
    mcp_enabled: bool  # by the user, for all their tokens
