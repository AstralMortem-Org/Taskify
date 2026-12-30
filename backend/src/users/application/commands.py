from dataclasses import dataclass
from datetime import timedelta

from shared.application.commands import Command, CommandResultDTO
from users.domain.enums import ApiTokenAccess, OAuthProvider
from users.domain.ids import ApiTokenID, OAuthAccountID, UserID
from users.domain.value_objects import Email


@dataclass(slots=True, frozen=True)
class RegisterCommand(Command):
    email: Email
    password: str
    username: str | None = None
    full_name: str | None = None


@dataclass(slots=True, frozen=True)
class LoginCommand(Command):
    login: str
    password: str


@dataclass(slots=True, frozen=True)
class RefreshTokensCommand(Command):
    refresh_token: str


@dataclass(slots=True, frozen=True)
class UpdateProfileCommand(Command):
    user_id: UserID
    email: Email | None = None
    username: str | None = None
    full_name: str | None = None
    email_notifications: bool | None = None
    mcp_enabled: bool | None = None


@dataclass(slots=True, frozen=True)
class ChangePasswordCommand(Command):
    user_id: UserID
    current_password: str
    new_password: str


@dataclass(slots=True, frozen=True)
class LogoutCommand(Command):
    refresh_token: str


@dataclass(slots=True, frozen=True)
class RequestPasswordResetCommand(Command):
    email: Email


@dataclass(slots=True, frozen=True)
class ConfirmPasswordResetCommand(Command):
    token: str
    new_password: str


@dataclass(slots=True, frozen=True)
class UploadAvatarCommand(Command):
    user_id: UserID
    data: bytes
    content_type: str


@dataclass(slots=True, frozen=True)
class CompleteOAuthCommand(Command):
    provider: OAuthProvider
    code: str
    state: str


@dataclass(slots=True, frozen=True)
class UnlinkOAuthCommand(Command):
    user_id: UserID
    account_id: OAuthAccountID


@dataclass(slots=True, frozen=True)
class AuthTokensResultDTO(CommandResultDTO):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


@dataclass(slots=True, frozen=True)
class RequestEmailVerificationCommand(Command):
    user_id: UserID


@dataclass(slots=True, frozen=True)
class ConfirmEmailCommand(Command):
    token: str


@dataclass(slots=True, frozen=True)
class CreateApiTokenCommand(Command):
    user_id: UserID
    name: str
    access: ApiTokenAccess = ApiTokenAccess.FULL
    lifetime: timedelta | None = None  # None: until deleted


@dataclass(slots=True, frozen=True)
class SwitchApiTokenCommand(Command):
    user_id: UserID
    token_id: ApiTokenID
    is_enabled: bool


@dataclass(slots=True, frozen=True)
class DeleteApiTokenCommand(Command):
    user_id: UserID
    token_id: ApiTokenID


@dataclass(slots=True, frozen=True)
class UseApiTokenCommand(Command):
    token: str
