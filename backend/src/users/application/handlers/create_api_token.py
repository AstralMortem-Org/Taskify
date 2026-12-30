from shared.application.handlers import CommandHandler
from users.application.commands import CreateApiTokenCommand
from users.application.ports.uow import IUserUnitOfWork
from users.application.queries import ApiTokenResultDTO
from users.domain.entities import ApiToken


class CreateApiTokenCommandHandler(
    CommandHandler[CreateApiTokenCommand, ApiTokenResultDTO]
):
    def __init__(self, uow: IUserUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: CreateApiTokenCommand) -> ApiTokenResultDTO:
        async with self._uow:
            issued, token = ApiToken.issue(
                user_id=cmd.user_id,
                name=cmd.name,
                access=cmd.access,
                lifetime=cmd.lifetime,
            )
            await self._uow.api_tokens.add(issued)
            await self._uow.commit()
        return ApiTokenResultDTO.from_entity(issued, token)
