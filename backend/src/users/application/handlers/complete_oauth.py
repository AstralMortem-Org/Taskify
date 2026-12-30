import secrets

from shared.application.handlers import CommandHandler
from users.application.commands import AuthTokensResultDTO, CompleteOAuthCommand
from users.application.exceptions import EmailNotVerified, InvalidCredentials
from users.application.ports.hasher import IHasher
from users.application.ports.oauth import IOAuthClient
from users.application.ports.tokens import ITokens
from users.application.ports.uow import IUserUnitOfWork
from users.domain.entities import User
from users.domain.value_objects import OAuthIdentity


class CompleteOAuthCommandHandler(
    CommandHandler[CompleteOAuthCommand, AuthTokensResultDTO]
):
    def __init__(
        self,
        uow: IUserUnitOfWork,
        hasher: IHasher,
        tokens: ITokens,
        client: IOAuthClient,
    ):
        self._uow = uow
        self._hasher = hasher
        self._tokens = tokens
        self._client = client

    async def handle(self, cmd: CompleteOAuthCommand) -> AuthTokensResultDTO:
        self._tokens.verify_oauth_state(cmd.state)
        identity = await self._client.fetch_identity(cmd.code)
        async with self._uow:
            user = await self._find_user(identity)
            if user is None:
                user = await self._create_user(identity)
            else:
                await self._link(user, identity)
            await self._uow.commit()
        return self._issue_tokens(user)

    async def _find_user(self, identity: OAuthIdentity) -> User | None:
        return await self._uow.users.get_by_oauth(
            identity.provider, identity.account_id
        ) or await self._uow.users.get_by_email(identity.email)

    async def _create_user(self, identity: OAuthIdentity) -> User:
        # Random password: the user can set a real one through password reset.
        password = await self._hasher.hash(secrets.token_urlsafe())
        user = User.create(email=identity.email, password=password)
        user.verify_email(identity.email)  # the provider has checked it
        user.link_oauth(identity)
        await self._uow.users.add(user)
        return user

    async def _link(self, user: User, identity: OAuthIdentity) -> None:
        if not user.is_active:
            raise InvalidCredentials()
        known = any(
            account.matches(identity.provider, identity.account_id)
            for account in user.oauth_accounts
        )
        if not known and not user.email_verified:
            # Anybody could have registered this address and still know the password.
            raise EmailNotVerified({"email": identity.email.value})
        user.link_oauth(identity)
        await self._uow.users.update(user)

    def _issue_tokens(self, user: User) -> AuthTokensResultDTO:
        return AuthTokensResultDTO(
            access_token=self._tokens.create_access_token(user.id, user.role),
            refresh_token=self._tokens.create_refresh_token(user.id, user.role),
        )
