from shared.application.handlers import CommandHandler
from users.application.commands import UseApiTokenCommand
from users.application.exceptions import InvalidToken
from users.application.ports.uow import IUserUnitOfWork
from users.application.queries import ApiTokenUseResultDTO
from users.domain.entities import ApiToken


class UseApiTokenCommandHandler(
    CommandHandler[UseApiTokenCommand, ApiTokenUseResultDTO]
):
    def __init__(self, uow: IUserUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: UseApiTokenCommand) -> ApiTokenUseResultDTO:
        async with self._uow:
            token = await self._uow.api_tokens.get_by_hash(
                ApiToken.hash_token(cmd.token)
            )
            user = await self._uow.users.get(token.user_id) if token else None
            if not token or not user or not user.is_active or not token.use():
                raise InvalidToken(msg="Unknown, disabled or expired API key")
            await self._uow.api_tokens.update(token)
            await self._uow.commit()
        return ApiTokenUseResultDTO(
            user_id=user.id, access=token.access, mcp_enabled=user.mcp_enabled
        )
