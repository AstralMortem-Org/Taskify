from boards.application import access
from boards.application.commands import EditLabelCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import LabelResultDTO
from shared.application.handlers import CommandHandler


class EditLabelCommandHandler(CommandHandler[EditLabelCommand, LabelResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: EditLabelCommand) -> LabelResultDTO:
        async with self._uow:
            label, _ = await access.get_label(self._uow, cmd.label_id, cmd.user_id)
            label.edit(name=cmd.name, color=cmd.color)
            await self._uow.labels.update(label)
            await self._uow.commit()
        return LabelResultDTO.from_entity(label)
