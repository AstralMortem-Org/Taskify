from boards.application import access
from boards.application.commands import DeleteListCommand
from boards.application.ports.uow import IBoardUnitOfWork
from shared.application.handlers import CommandHandler


class DeleteListCommandHandler(CommandHandler[DeleteListCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteListCommand) -> None:
        async with self._uow:
            board_list, board = await access.get_list(
                self._uow, cmd.list_id, cmd.user_id
            )
            access.require_owner(board, cmd.user_id)
            await self._uow.lists.delete(board_list)
            await self._uow.commit()
