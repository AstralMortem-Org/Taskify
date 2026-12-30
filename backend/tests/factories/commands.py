"""Command/query input builders — one source of truth for handler inputs.

Defaults line up with ``tests.factories.users`` so a command built here targets
the canonically-seeded user.
"""

from tests.factories import users as u
from users.application.commands import (
    ChangePasswordCommand,
    ConfirmPasswordResetCommand,
    LoginCommand,
    LogoutCommand,
    RefreshTokensCommand,
    RegisterCommand,
    RequestPasswordResetCommand,
    UpdateProfileCommand,
)
from users.application.queries import GetCurrentUserQuery
from users.domain.ids import UserID
from users.domain.value_objects import Email


def make_register_command(
    *,
    email: str = "new@example.com",
    password: str = u.PASSWORD,
    username: str | None = "newcomer",
    full_name: str | None = u.FULL_NAME,
) -> RegisterCommand:
    return RegisterCommand(
        email=Email(email),
        password=password,
        username=username,
        full_name=full_name,
    )


def make_login_command(
    *, login: str = u.EMAIL, password: str = u.PASSWORD
) -> LoginCommand:
    return LoginCommand(login=login, password=password)


def make_refresh_command(
    *, refresh_token: str = "refresh-token"
) -> RefreshTokensCommand:
    return RefreshTokensCommand(refresh_token=refresh_token)


def make_current_user_query(*, user_id: UserID | None = None) -> GetCurrentUserQuery:
    return GetCurrentUserQuery(user_id=user_id if user_id is not None else u.USER_ID)


def make_update_profile_command(
    *,
    user_id: UserID | None = None,
    email: str | None = None,
    username: str | None = None,
    full_name: str | None = "Grace Hopper",
) -> UpdateProfileCommand:
    return UpdateProfileCommand(
        user_id=user_id if user_id is not None else u.USER_ID,
        email=Email(email) if email is not None else None,
        username=username,
        full_name=full_name,
    )


def make_change_password_command(
    *,
    user_id: UserID | None = None,
    current_password: str = u.PASSWORD,
    new_password: str = "new-" + u.PASSWORD,
) -> ChangePasswordCommand:
    return ChangePasswordCommand(
        user_id=user_id if user_id is not None else u.USER_ID,
        current_password=current_password,
        new_password=new_password,
    )


def make_logout_command(*, refresh_token: str = "refresh-token") -> LogoutCommand:
    return LogoutCommand(refresh_token=refresh_token)


def make_request_password_reset_command(
    *, email: str = u.EMAIL
) -> RequestPasswordResetCommand:
    return RequestPasswordResetCommand(email=Email(email))


def make_confirm_password_reset_command(
    *, token: str = "reset-token", new_password: str = "new-" + u.PASSWORD
) -> ConfirmPasswordResetCommand:
    return ConfirmPasswordResetCommand(token=token, new_password=new_password)
