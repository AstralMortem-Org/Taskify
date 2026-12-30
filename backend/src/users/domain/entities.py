import hashlib
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from shared.domain import clock
from shared.domain.entities import IDEntity
from users.domain.enums import ApiTokenAccess, OAuthProvider, UserRole
from users.domain.ids import ApiTokenID, OAuthAccountID, UserID
from users.domain.value_objects import Email, HashedPassword, OAuthIdentity


@dataclass(slots=True, eq=False)  # keep IDEntity's id-based __eq__/__hash__
class OAuthAccount(IDEntity[OAuthAccountID]):
    identity: OAuthIdentity

    def matches(self, provider: OAuthProvider, account_id: str) -> bool:
        return (self.identity.provider, self.identity.account_id) == (
            provider,
            account_id,
        )


@dataclass(slots=True, eq=False)
class User(IDEntity[UserID]):
    email: Email
    username: str
    full_name: str | None
    avatar: str | None
    password: HashedPassword
    role: UserRole
    is_active: bool
    # Whether the user has shown that the address is theirs.
    email_verified: bool = False
    email_notifications: bool = True
    # Whether AI assistants may connect with the API keys of the user.
    mcp_enabled: bool = False
    oauth_accounts: list[OAuthAccount] = field(default_factory=list)

    @classmethod
    def create(
        cls,
        *,
        email: Email,
        password: HashedPassword,
        username: str | None = None,
        full_name: str | None = None,
        role: UserRole = UserRole.USER,
    ) -> User:
        return cls(
            id=UserID(),
            email=email,
            username=username or cls._default_username(email),
            full_name=full_name or None,
            avatar=None,
            password=password,
            role=role,
            is_active=True,
        )

    @staticmethod
    def _default_username(email: Email) -> str:
        return hashlib.sha256(email.value.encode()).hexdigest()[:20]

    def update_profile(
        self,
        *,
        email: Email | None = None,
        username: str | None = None,
        full_name: str | None = None,
        email_notifications: bool | None = None,
        mcp_enabled: bool | None = None,
    ) -> None:
        """``None`` leaves a field unchanged; an empty full name clears it."""
        if email is not None and email != self.email:
            self.email = email
            self.email_verified = False
        if username is not None:
            self.username = username
        if full_name is not None:
            self.full_name = full_name or None
        if email_notifications is not None:
            self.email_notifications = email_notifications
        if mcp_enabled is not None:
            self.mcp_enabled = mcp_enabled

    def verify_email(self, email: Email) -> bool:
        """False when the user has moved to another address in the meantime."""
        if email != self.email:
            return False
        self.email_verified = True
        return True

    def change_password(self, password: HashedPassword) -> None:
        self.password = password

    def change_avatar(self, key: str) -> None:
        self.avatar = key

    def link_oauth(self, identity: OAuthIdentity) -> None:
        """Links the account, or refreshes its tokens when already linked."""
        for account in self.oauth_accounts:
            if account.matches(identity.provider, identity.account_id):
                account.identity = identity
                return
        self.oauth_accounts.append(OAuthAccount(OAuthAccountID(), identity))

    def unlink_oauth(self, account_id: OAuthAccountID) -> bool:
        kept = [a for a in self.oauth_accounts if a.id != account_id]
        removed = len(kept) < len(self.oauth_accounts)
        self.oauth_accounts = kept
        return removed


API_TOKEN_PREFIX = "tsk_"  # tells them from session tokens, and helps leak scanners


@dataclass(slots=True, eq=False)
class ApiToken(IDEntity[ApiTokenID]):
    """Lets a script act as the user, except on the account itself."""

    user_id: UserID
    name: str
    token_hash: str
    created_at: datetime
    access: ApiTokenAccess = ApiTokenAccess.FULL
    is_enabled: bool = True
    expires_at: datetime | None = None
    last_used_at: datetime | None = None

    @classmethod
    def issue(
        cls,
        *,
        user_id: UserID,
        name: str,
        access: ApiTokenAccess = ApiTokenAccess.FULL,
        lifetime: timedelta | None = None,
    ) -> tuple[ApiToken, str]:
        """Returns the token too: only its hash is kept."""
        token = API_TOKEN_PREFIX + secrets.token_urlsafe(32)
        now = clock.now()
        issued = cls(
            id=ApiTokenID(),
            user_id=user_id,
            name=name,
            token_hash=cls.hash_token(token),
            created_at=now,
            access=access,
            expires_at=now + lifetime if lifetime else None,
        )
        return issued, token

    def use(self) -> bool:
        """False when it must not be let in."""
        now = clock.now()
        if not self.is_enabled or (self.expires_at and self.expires_at <= now):
            return False
        # Not a write per request: the minute is close enough.
        if not self.last_used_at or now - self.last_used_at > timedelta(minutes=1):
            self.last_used_at = now
        return True

    @staticmethod
    def hash_token(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()
