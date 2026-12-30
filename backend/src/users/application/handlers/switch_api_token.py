from shared.application.handlers import CommandHandler
from users.application.commands import SwitchApiTokenCommand
from users.application.exceptions import ApiTokenNotFound
from users.application.ports.uow import IUserUnitOfWork
from users.application.queries import ApiTokenResultDTO


class SwitchApiTokenCommandHandler(
    CommandHandler[SwitchApiTokenCommand, ApiTokenResultDTO]
):
    def __init__(self, uow: IUserUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: SwitchApiTokenCommand) -> ApiTokenResultDTO:
        async with self._uow:
            token = await self._uow.api_tokens.get(cmd.token_id)
            if token is None or token.user_id != cmd.user_id:
                raise ApiTokenNotFound({"token_id": str(cmd.token_id)})
            token.is_enabled = cmd.is_enabled
            await self._uow.api_tokens.update(token)
            await self._uow.commit()
        return ApiTokenResultDTO.from_entity(token)
