from boards.application import access
from boards.application.commands import EditListCommand
from boards.application.ports.uow import IBoardUnitOfWork
from shared.application.handlers import CommandHandler


class EditListCommandHandler(CommandHandler[EditListCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: EditListCommand) -> None:
        async with self._uow:
            board_list, _ = await access.get_list(self._uow, cmd.list_id, cmd.user_id)
            board_list.edit(
                title=cmd.title, category=cmd.category, card_limit=cmd.card_limit
            )
            await self._uow.lists.update(board_list)
            await self._uow.commit()
