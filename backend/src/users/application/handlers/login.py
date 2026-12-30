from shared.application.handlers import CommandHandler
from users.application.commands import AuthTokensResultDTO, LoginCommand
from users.application.exceptions import InvalidCredentials
from users.application.ports.hasher import IHasher
from users.application.ports.tokens import ITokens
from users.application.ports.uow import IUserUnitOfWork
from users.domain.entities import User


class LoginCommandHandler(CommandHandler[LoginCommand, AuthTokensResultDTO]):
    def __init__(self, uow: IUserUnitOfWork, hasher: IHasher, tokens: ITokens):
        self._uow = uow
        self._hasher = hasher
        self._tokens = tokens

    async def handle(self, cmd: LoginCommand) -> AuthTokensResultDTO:
        async with self._uow:
            user = await self._get_user(cmd.login, cmd.password)
            await self._verify_user(user, cmd.password)
            return self._issue_tokens(user)

    async def _get_user(self, login: str, password: str) -> User:
        user = await self._uow.users.get_by_login(login)
        if user is None:
            await self._hasher.verify(password, None)  # same cost as a real check
            raise InvalidCredentials()
        return user

    async def _verify_user(self, user: User, password: str):
        # Always verify, so inactive accounts cost the same as active ones.
        valid = await self._hasher.verify(password, user.password)
        if not user.is_active or not valid:
            raise InvalidCredentials()

    def _issue_tokens(self, user: User) -> AuthTokensResultDTO:
        return AuthTokensResultDTO(
            access_token=self._tokens.create_access_token(user.id, user.role),
            refresh_token=self._tokens.create_refresh_token(user.id, user.role),
        )
