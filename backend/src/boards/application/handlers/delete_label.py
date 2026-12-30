from boards.application import access
from boards.application.commands import DeleteLabelCommand
from boards.application.ports.uow import IBoardUnitOfWork
from shared.application.handlers import CommandHandler


class DeleteLabelCommandHandler(CommandHandler[DeleteLabelCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteLabelCommand) -> None:
        async with self._uow:
            label, board = await access.get_label(self._uow, cmd.label_id, cmd.user_id)
            await access.require_manager(self._uow, board, cmd.user_id)
            await self._uow.labels.delete(label)
            await self._uow.commit()
