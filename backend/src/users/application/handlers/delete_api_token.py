from shared.application.handlers import CommandHandler
from users.application.commands import DeleteApiTokenCommand
from users.application.exceptions import ApiTokenNotFound
from users.application.ports.uow import IUserUnitOfWork


class DeleteApiTokenCommandHandler(CommandHandler[DeleteApiTokenCommand, None]):
    def __init__(self, uow: IUserUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteApiTokenCommand) -> None:
        async with self._uow:
            token = await self._uow.api_tokens.get(cmd.token_id)
            if token is None or token.user_id != cmd.user_id:
                raise ApiTokenNotFound({"token_id": str(cmd.token_id)})
            await self._uow.api_tokens.delete(token)
            await self._uow.commit()
