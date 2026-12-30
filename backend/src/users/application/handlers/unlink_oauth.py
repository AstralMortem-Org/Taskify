from shared.application.handlers import CommandHandler
from users.application.commands import UnlinkOAuthCommand
from users.application.exceptions import OAuthAccountNotFound
from users.application.ports.uow import IUserUnitOfWork


class UnlinkOAuthCommandHandler(CommandHandler[UnlinkOAuthCommand, None]):
    def __init__(self, uow: IUserUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: UnlinkOAuthCommand) -> None:
        async with self._uow:
            user = await self._uow.users.get(cmd.user_id)
            if user is None or not user.unlink_oauth(cmd.account_id):
                raise OAuthAccountNotFound({"account_id": str(cmd.account_id)})
            await self._uow.users.update(user)
            await self._uow.commit()
