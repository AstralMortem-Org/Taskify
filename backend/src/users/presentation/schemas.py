import uuid
from datetime import datetime, timedelta
from pathlib import PurePosixPath
from typing import Annotated

from pydantic import EmailStr, Field, SecretStr, StringConstraints

from shared.presentation.http.schemas import Schema
from users.application.commands import (
    AuthTokensResultDTO,
    ChangePasswordCommand,
    CompleteOAuthCommand,
    ConfirmEmailCommand,
    ConfirmPasswordResetCommand,
    CreateApiTokenCommand,
    LoginCommand,
    LogoutCommand,
    RefreshTokensCommand,
    RegisterCommand,
    RequestPasswordResetCommand,
    UpdateProfileCommand,
)
from users.application.queries import (
    ApiTokenResultDTO,
    OAuthAccountResultDTO,
    OAuthUrlResultDTO,
    UserResultDTO,
    UserSummaryResultDTO,
)
from users.domain.enums import ApiTokenAccess, OAuthProvider, UserRole
from users.domain.ids import UserID
from users.domain.value_objects import Email

Username = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
]
NewPassword = Annotated[SecretStr, Field(min_length=6, max_length=128)]


def avatar_url(user_id: UserID, key: str | None) -> str | None:
    """A stable path: GET /users/{id}/avatar redirects to a fresh storage link."""
    if key is None:
        return None
    return f"/api/v1/users/{user_id}/avatar?v={PurePosixPath(key).stem}"


class RegisterRequest(Schema):
    email: EmailStr
    password: NewPassword
    username: Username | None = None
    full_name: str | None = Field(default=None, max_length=255)

    def to_dto(self) -> RegisterCommand:
        return RegisterCommand(
            email=Email(self.email),
            password=self.password.get_secret_value(),
            username=self.username,
            full_name=self.full_name,
        )


class LoginRequest(Schema):
    login: str = Field(description="Email or username")
    password: SecretStr

    def to_dto(self) -> LoginCommand:
        return LoginCommand(login=self.login, password=self.password.get_secret_value())


class RefreshRequest(Schema):
    refresh_token: str

    def to_dto(self) -> RefreshTokensCommand:
        return RefreshTokensCommand(refresh_token=self.refresh_token)


class TokensResponse(Schema):
    access_token: str
    refresh_token: str
    token_type: str

    @classmethod
    def from_dto(cls, dto: AuthTokensResultDTO) -> TokensResponse:
        return cls(
            access_token=dto.access_token,
            refresh_token=dto.refresh_token,
            token_type=dto.token_type,
        )


class UpdateProfileRequest(Schema):
    # Omitted (null) fields are left unchanged; an empty full name clears it.
    email: EmailStr | None = None
    username: Username | None = None
    full_name: str | None = Field(default=None, max_length=255)
    email_notifications: bool | None = None
    mcp_enabled: bool | None = None

    def to_dto(self, user_id: UserID) -> UpdateProfileCommand:
        return UpdateProfileCommand(
            user_id=user_id,
            email=Email(self.email) if self.email is not None else None,
            username=self.username,
            full_name=self.full_name,
            email_notifications=self.email_notifications,
            mcp_enabled=self.mcp_enabled,
        )


class ChangePasswordRequest(Schema):
    current_password: SecretStr
    new_password: NewPassword

    def to_dto(self, user_id: UserID) -> ChangePasswordCommand:
        return ChangePasswordCommand(
            user_id=user_id,
            current_password=self.current_password.get_secret_value(),
            new_password=self.new_password.get_secret_value(),
        )


class LogoutRequest(Schema):
    refresh_token: str

    def to_dto(self) -> LogoutCommand:
        return LogoutCommand(refresh_token=self.refresh_token)


class RequestPasswordResetRequest(Schema):
    email: EmailStr

    def to_dto(self) -> RequestPasswordResetCommand:
        return RequestPasswordResetCommand(email=Email(self.email))


class ConfirmPasswordResetRequest(Schema):
    token: str
    new_password: NewPassword

    def to_dto(self) -> ConfirmPasswordResetCommand:
        return ConfirmPasswordResetCommand(
            token=self.token, new_password=self.new_password.get_secret_value()
        )


class OAuthUrlResponse(Schema):
    authorization_url: str
    state: str

    @classmethod
    def from_dto(cls, dto: OAuthUrlResultDTO) -> OAuthUrlResponse:
        return cls(authorization_url=dto.authorization_url, state=dto.state)


class OAuthCallbackRequest(Schema):
    code: str
    state: str

    def to_dto(self, provider: OAuthProvider) -> CompleteOAuthCommand:
        return CompleteOAuthCommand(provider=provider, code=self.code, state=self.state)


class OAuthAccountResponse(Schema):
    id: uuid.UUID
    provider: OAuthProvider
    account_id: str
    account_email: str

    @classmethod
    def from_dto(cls, dto: OAuthAccountResultDTO) -> OAuthAccountResponse:
        return cls(
            id=dto.id.value,
            provider=dto.provider,
            account_id=dto.account_id,
            account_email=dto.account_email,
        )


class UserResponse(Schema):
    id: uuid.UUID
    email: str
    username: str
    full_name: str | None
    avatar_url: str | None
    role: UserRole
    is_active: bool
    email_verified: bool
    email_notifications: bool
    mcp_enabled: bool
    oauth_accounts: list[OAuthAccountResponse]

    @classmethod
    def from_dto(cls, dto: UserResultDTO) -> UserResponse:
        return cls(
            id=dto.id.value,
            email=dto.email,
            username=dto.username,
            full_name=dto.full_name,
            avatar_url=avatar_url(dto.id, dto.avatar),
            role=dto.role,
            is_active=dto.is_active,
            email_verified=dto.email_verified,
            email_notifications=dto.email_notifications,
            mcp_enabled=dto.mcp_enabled,
            oauth_accounts=[
                OAuthAccountResponse.from_dto(a) for a in dto.oauth_accounts
            ],
        )


class UserSummaryResponse(Schema):
    id: uuid.UUID
    email: str
    username: str
    full_name: str | None
    avatar_url: str | None
    email_verified: bool

    @classmethod
    def from_dto(cls, dto: UserSummaryResultDTO) -> UserSummaryResponse:
        return cls(
            id=dto.id.value,
            email=dto.email,
            username=dto.username,
            full_name=dto.full_name,
            avatar_url=avatar_url(dto.id, dto.avatar),
            email_verified=dto.email_verified,
        )


class ConfirmEmailRequest(Schema):
    token: str

    def to_dto(self) -> ConfirmEmailCommand:
        return ConfirmEmailCommand(token=self.token)


class CreateApiTokenRequest(Schema):
    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
    ]
    access: ApiTokenAccess = ApiTokenAccess.FULL
    expires_in_days: Annotated[int, Field(ge=1, le=3650)] | None = None

    def to_dto(self, user_id: UserID) -> CreateApiTokenCommand:
        days = self.expires_in_days
        return CreateApiTokenCommand(
            user_id=user_id,
            name=self.name,
            access=self.access,
            lifetime=timedelta(days=days) if days else None,
        )


class SwitchApiTokenRequest(Schema):
    is_enabled: bool


class ApiTokenResponse(Schema):
    id: uuid.UUID
    name: str
    created_at: datetime
    access: ApiTokenAccess
    is_enabled: bool
    expires_at: datetime | None
    last_used_at: datetime | None

    @classmethod
    def from_dto(cls, dto: ApiTokenResultDTO) -> ApiTokenResponse:
        return cls(
            id=dto.id.value,
            name=dto.name,
            created_at=dto.created_at,
            access=dto.access,
            is_enabled=dto.is_enabled,
            expires_at=dto.expires_at,
            last_used_at=dto.last_used_at,
        )


class NewApiTokenResponse(ApiTokenResponse):
    token: str  # shown this once

    @classmethod
    def from_new(cls, dto: ApiTokenResultDTO) -> NewApiTokenResponse:
        return cls(**ApiTokenResponse.from_dto(dto).model_dump(), token=dto.token or "")
