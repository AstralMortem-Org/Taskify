from boards.application import access
from boards.application.commands import DeleteViewCommand
from boards.application.exceptions import BoardNotFound, ViewNotFound
from boards.application.ports.uow import IBoardUnitOfWork
from shared.application.handlers import CommandHandler


class DeleteViewCommandHandler(CommandHandler[DeleteViewCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteViewCommand) -> None:
        async with self._uow:
            view = await self._uow.views.get(cmd.view_id)
            missing = ViewNotFound({"view_id": str(cmd.view_id)})
            if view is None:
                raise missing
            try:
                await access.get_board(self._uow, view.board_id, cmd.user_id)
            except BoardNotFound:
                raise missing from None
            await self._uow.views.delete(view)
            await self._uow.commit()
