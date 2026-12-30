from shared.application.handlers import CommandHandler
from users.application.commands import UseApiTokenCommand
from users.application.exceptions import InvalidToken
from users.application.ports.uow import IUserUnitOfWork
from users.domain.entities import ApiToken
from users.domain.ids import UserID


class UseApiTokenCommandHandler(CommandHandler[UseApiTokenCommand, UserID]):
    def __init__(self, uow: IUserUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: UseApiTokenCommand) -> UserID:
        async with self._uow:
            user_id = await self._uow.api_tokens.use(ApiToken.hash_token(cmd.token))
            await self._uow.commit()
        if user_id is None:
            raise InvalidToken(msg="Unknown or revoked API token")
        return user_id
