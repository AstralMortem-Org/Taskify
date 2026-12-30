from shared.application.handlers import CommandHandler
from users.application.commands import AuthTokensResultDTO, RegisterCommand
from users.application.exceptions import UserAlreadyExists
from users.application.ports.hasher import IHasher
from users.application.ports.tokens import ITokens
from users.application.ports.uow import IUserUnitOfWork
from users.domain.entities import User
from users.domain.value_objects import Email


class RegisterCommandHandler(CommandHandler[RegisterCommand, AuthTokensResultDTO]):
    def __init__(self, uow: IUserUnitOfWork, hasher: IHasher, tokens: ITokens):
        self._uow = uow
        self._hasher = hasher
        self._tokens = tokens

    async def handle(self, cmd: RegisterCommand) -> AuthTokensResultDTO:
        async with self._uow:
            await self._check_user_not_exist(cmd.email, cmd.username)

            user = await self._create_user(cmd)

            await self._uow.commit()

            return self._issue_tokens(user)

    async def _check_user_not_exist(self, email: Email, username: str | None):
        if await self._uow.users.get_by_email(email) is not None:
            raise UserAlreadyExists({"email": email.value})
        if username and await self._uow.users.get_by_username(username) is not None:
            raise UserAlreadyExists({"username": username})

    async def _create_user(self, cmd: RegisterCommand) -> User:
        user = User.create(
            email=cmd.email,
            password=await self._hasher.hash(cmd.password),
            username=cmd.username,
            full_name=cmd.full_name,
        )
        await self._uow.users.add(user)
        return user

    def _issue_tokens(self, user: User) -> AuthTokensResultDTO:
        return AuthTokensResultDTO(
            access_token=self._tokens.create_access_token(user.id, user.role),
            refresh_token=self._tokens.create_refresh_token(user.id, user.role),
        )
