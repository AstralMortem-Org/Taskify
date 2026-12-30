from notifications.application.commands import MarkReadCommand
from notifications.application.ports.uow import INotificationUnitOfWork
from shared.application.handlers import CommandHandler


class MarkReadCommandHandler(CommandHandler[MarkReadCommand, None]):
    def __init__(self, uow: INotificationUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: MarkReadCommand) -> None:
        async with self._uow:
            await self._uow.notifications.mark_read(cmd.user_id, cmd.ids)
            await self._uow.commit()
