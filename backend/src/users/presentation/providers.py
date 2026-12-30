from functools import cache
from typing import Annotated

from fastapi import Depends

from shared.presentation.http.wiring import (
    ConfigDep,
    ContainerDep,
    EmailSenderDep,
    StorageDep,
)
from users.application.exceptions import OAuthNotConfigured
from users.application.handlers.change_password import (
    ChangePasswordCommandHandler,
)
from users.application.handlers.complete_oauth import CompleteOAuthCommandHandler
from users.application.handlers.confirm_email import ConfirmEmailCommandHandler
from users.application.handlers.confirm_password_reset import (
    ConfirmPasswordResetCommandHandler,
)
from users.application.handlers.create_api_token import CreateApiTokenCommandHandler
from users.application.handlers.delete_api_token import DeleteApiTokenCommandHandler
from users.application.handlers.get_avatar_url import GetAvatarUrlQueryHandler
from users.application.handlers.get_current_user import GetCurrentUserQueryHandler
from users.application.handlers.get_oauth_url import GetOAuthUrlQueryHandler
from users.application.handlers.list_api_tokens import ListApiTokensQueryHandler
from users.application.handlers.login import LoginCommandHandler
from users.application.handlers.logout import LogoutCommandHandler
from users.application.handlers.refresh import RefreshTokensCommandHandler
from users.application.handlers.register import RegisterCommandHandler
from users.application.handlers.request_email_verification import (
    RequestEmailVerificationCommandHandler,
)
from users.application.handlers.request_password_reset import (
    RequestPasswordResetCommandHandler,
)
from users.application.handlers.search_users import SearchUsersQueryHandler
from users.application.handlers.switch_api_token import SwitchApiTokenCommandHandler
from users.application.handlers.unlink_oauth import UnlinkOAuthCommandHandler
from users.application.handlers.update_profile import (
    UpdateProfileCommandHandler,
)
from users.application.handlers.upload_avatar import UploadAvatarCommandHandler
from users.application.handlers.use_api_token import UseApiTokenCommandHandler
from users.application.ports.hasher import IHasher
from users.application.ports.oauth import IOAuthClient
from users.application.ports.token_denylist import IRefreshTokenDenylist
from users.application.ports.tokens import ITokens
from users.application.ports.uow import IUserUnitOfWork
from users.domain.enums import OAuthProvider
from users.infrastructure.github_oauth import GitHubOAuthClient
from users.infrastructure.google_oauth import GoogleOAuthClient
from users.infrastructure.hasher import PwdlibHasher
from users.infrastructure.jwt_tokens import JWTTokens
from users.infrastructure.token_denylist import RedisRefreshTokenDenylist
from users.infrastructure.uow import SAUserUnitOfWork

# ============ ADAPTERS ======================================


async def get_uow(container: ContainerDep):
    return SAUserUnitOfWork(container.session_maker)


UOWDep = Annotated[IUserUnitOfWork, Depends(get_uow)]


async def get_tokens(container: ContainerDep):
    return JWTTokens(container.config.jwt)


TokensDep = Annotated[ITokens, Depends(get_tokens)]


@cache
def _hasher() -> PwdlibHasher:
    return PwdlibHasher()


async def get_hasher():
    return _hasher()


HasherDep = Annotated[IHasher, Depends(get_hasher)]


async def get_refresh_token_denylist(container: ContainerDep):
    return RedisRefreshTokenDenylist(
        container.redis_client, container.config.cache.redis_key_prefix
    )


RefreshTokenDenylistDep = Annotated[
    IRefreshTokenDenylist, Depends(get_refresh_token_denylist)
]


async def get_oauth_client(provider: OAuthProvider, config: ConfigDep):
    """``provider`` is the path parameter of the OAuth routes."""
    client_id, client = {
        OAuthProvider.GITHUB: (config.oauth.github_client_id, GitHubOAuthClient),
        OAuthProvider.GOOGLE: (config.oauth.google_client_id, GoogleOAuthClient),
    }[provider]
    if not client_id:
        raise OAuthNotConfigured({"provider": provider.value})
    return client(config.oauth)


OAuthClientDep = Annotated[IOAuthClient, Depends(get_oauth_client)]

# ============ HANDLERS ======================================


async def register_command_handler(uow: UOWDep, hasher: HasherDep, tokens: TokensDep):
    return RegisterCommandHandler(uow, hasher, tokens)


RegisterCommandHandlerDep = Annotated[
    RegisterCommandHandler, Depends(register_command_handler)
]


async def login_command_handler(uow: UOWDep, hasher: HasherDep, tokens: TokensDep):
    return LoginCommandHandler(uow, hasher, tokens)


LoginCommandHandlerDep = Annotated[LoginCommandHandler, Depends(login_command_handler)]


async def refresh_command_handler(
    uow: UOWDep, tokens: TokensDep, denylist: RefreshTokenDenylistDep
):
    return RefreshTokensCommandHandler(uow, tokens, denylist)


RefreshTokensCommandHandlerDep = Annotated[
    RefreshTokensCommandHandler, Depends(refresh_command_handler)
]


async def logout_command_handler(
    tokens: TokensDep, denylist: RefreshTokenDenylistDep, config: ConfigDep
):
    return LogoutCommandHandler(tokens, denylist, config.jwt.refresh_token_lifetime)


LogoutCommandHandlerDep = Annotated[
    LogoutCommandHandler, Depends(logout_command_handler)
]


async def request_password_reset_command_handler(
    uow: UOWDep, tokens: TokensDep, email_sender: EmailSenderDep, config: ConfigDep
):
    return RequestPasswordResetCommandHandler(
        uow, tokens, email_sender, config.app.frontend_url
    )


RequestPasswordResetCommandHandlerDep = Annotated[
    RequestPasswordResetCommandHandler,
    Depends(request_password_reset_command_handler),
]


async def confirm_password_reset_command_handler(
    uow: UOWDep,
    tokens: TokensDep,
    hasher: HasherDep,
    denylist: RefreshTokenDenylistDep,
    config: ConfigDep,
):
    return ConfirmPasswordResetCommandHandler(
        uow, tokens, hasher, denylist, config.jwt.refresh_token_lifetime
    )


ConfirmPasswordResetCommandHandlerDep = Annotated[
    ConfirmPasswordResetCommandHandler,
    Depends(confirm_password_reset_command_handler),
]


async def get_current_user_query_handler(uow: UOWDep):
    return GetCurrentUserQueryHandler(uow)


GetCurrentUserQueryHandlerDep = Annotated[
    GetCurrentUserQueryHandler, Depends(get_current_user_query_handler)
]


async def update_profile_command_handler(uow: UOWDep):
    return UpdateProfileCommandHandler(uow)


UpdateProfileCommandHandlerDep = Annotated[
    UpdateProfileCommandHandler, Depends(update_profile_command_handler)
]


async def change_password_command_handler(uow: UOWDep, hasher: HasherDep):
    return ChangePasswordCommandHandler(uow, hasher)


ChangePasswordCommandHandlerDep = Annotated[
    ChangePasswordCommandHandler, Depends(change_password_command_handler)
]


async def search_users_query_handler(uow: UOWDep):
    return SearchUsersQueryHandler(uow)


SearchUsersQueryHandlerDep = Annotated[
    SearchUsersQueryHandler, Depends(search_users_query_handler)
]


async def get_avatar_url_query_handler(uow: UOWDep, storage: StorageDep):
    return GetAvatarUrlQueryHandler(uow, storage)


GetAvatarUrlQueryHandlerDep = Annotated[
    GetAvatarUrlQueryHandler, Depends(get_avatar_url_query_handler)
]


async def upload_avatar_command_handler(uow: UOWDep, storage: StorageDep):
    return UploadAvatarCommandHandler(uow, storage)


UploadAvatarCommandHandlerDep = Annotated[
    UploadAvatarCommandHandler, Depends(upload_avatar_command_handler)
]


async def get_oauth_url_query_handler(tokens: TokensDep, client: OAuthClientDep):
    return GetOAuthUrlQueryHandler(tokens, client)


GetOAuthUrlQueryHandlerDep = Annotated[
    GetOAuthUrlQueryHandler, Depends(get_oauth_url_query_handler)
]


async def complete_oauth_command_handler(
    uow: UOWDep, hasher: HasherDep, tokens: TokensDep, client: OAuthClientDep
):
    return CompleteOAuthCommandHandler(uow, hasher, tokens, client)


CompleteOAuthCommandHandlerDep = Annotated[
    CompleteOAuthCommandHandler, Depends(complete_oauth_command_handler)
]


async def unlink_oauth_command_handler(uow: UOWDep):
    return UnlinkOAuthCommandHandler(uow)


UnlinkOAuthCommandHandlerDep = Annotated[
    UnlinkOAuthCommandHandler, Depends(unlink_oauth_command_handler)
]


async def request_email_verification_command_handler(
    uow: UOWDep, tokens: TokensDep, email_sender: EmailSenderDep, config: ConfigDep
):
    return RequestEmailVerificationCommandHandler(
        uow, tokens, email_sender, config.app.frontend_url
    )


RequestEmailVerificationCommandHandlerDep = Annotated[
    RequestEmailVerificationCommandHandler,
    Depends(request_email_verification_command_handler),
]


async def confirm_email_command_handler(uow: UOWDep, tokens: TokensDep):
    return ConfirmEmailCommandHandler(uow, tokens)


ConfirmEmailCommandHandlerDep = Annotated[
    ConfirmEmailCommandHandler, Depends(confirm_email_command_handler)
]


async def create_api_token_handler(uow: UOWDep):
    return CreateApiTokenCommandHandler(uow)


CreateApiTokenCommandHandlerDep = Annotated[
    CreateApiTokenCommandHandler, Depends(create_api_token_handler)
]


async def delete_api_token_handler(uow: UOWDep):
    return DeleteApiTokenCommandHandler(uow)


DeleteApiTokenCommandHandlerDep = Annotated[
    DeleteApiTokenCommandHandler, Depends(delete_api_token_handler)
]


async def use_api_token_handler(uow: UOWDep):
    return UseApiTokenCommandHandler(uow)


UseApiTokenCommandHandlerDep = Annotated[
    UseApiTokenCommandHandler, Depends(use_api_token_handler)
]


async def list_api_tokens_handler(uow: UOWDep):
    return ListApiTokensQueryHandler(uow)


ListApiTokensQueryHandlerDep = Annotated[
    ListApiTokensQueryHandler, Depends(list_api_tokens_handler)
]


async def switch_api_token_handler(uow: UOWDep):
    return SwitchApiTokenCommandHandler(uow)


SwitchApiTokenCommandHandlerDep = Annotated[
    SwitchApiTokenCommandHandler, Depends(switch_api_token_handler)
]
