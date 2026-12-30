from boards.application import access
from boards.application.commands import EditChecklistItemCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import ChecklistItemResultDTO
from shared.application.handlers import CommandHandler


class EditChecklistItemCommandHandler(
    CommandHandler[EditChecklistItemCommand, ChecklistItemResultDTO]
):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: EditChecklistItemCommand) -> ChecklistItemResultDTO:
        async with self._uow:
            item = await access.get_checklist_item(self._uow, cmd.item_id, cmd.user_id)
            item.edit(title=cmd.title, is_done=cmd.is_done)
            await self._uow.checklist.update(item)
            await self._uow.commit()
        return ChecklistItemResultDTO.from_entity(item)
