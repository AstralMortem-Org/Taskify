from boards.application import access
from boards.application.commands import DeleteChecklistItemCommand
from boards.application.ports.uow import IBoardUnitOfWork
from shared.application.handlers import CommandHandler


class DeleteChecklistItemCommandHandler(
    CommandHandler[DeleteChecklistItemCommand, None]
):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteChecklistItemCommand) -> None:
        # Any member may: ticking off and tidying a checklist is ordinary editing.
        async with self._uow:
            item = await access.get_checklist_item(self._uow, cmd.item_id, cmd.user_id)
            await self._uow.checklist.delete(item)
            await self._uow.commit()
