from boards.application import access
from boards.application.commands import DeleteBoardCommand
from boards.application.ports.uow import IBoardUnitOfWork
from shared.application.handlers import CommandHandler


class DeleteBoardCommandHandler(CommandHandler[DeleteBoardCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteBoardCommand) -> None:
        async with self._uow:
            board = await access.get_board(self._uow, cmd.board_id, cmd.user_id)
            access.require_owner(board, cmd.user_id)
            await self._uow.boards.delete(board)
            await self._uow.commit()
