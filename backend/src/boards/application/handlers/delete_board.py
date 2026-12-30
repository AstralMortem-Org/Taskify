from boards.application import access
from boards.application.commands import DeleteBoardCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.stored_files import delete_files, delete_keys
from shared.application.handlers import CommandHandler
from shared.application.ports.storage import IStorage


class DeleteBoardCommandHandler(CommandHandler[DeleteBoardCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork, storage: IStorage | None):
        self._uow = uow
        self._storage = storage

    async def handle(self, cmd: DeleteBoardCommand) -> None:
        async with self._uow:
            board = await access.get_board(self._uow, cmd.board_id, cmd.user_id)
            await access.require_manager(self._uow, board, cmd.user_id)
            files = await self._uow.attachments.list_by_board(board.id)
            await self._uow.boards.delete(board)
            await self._uow.commit()
        await delete_files(self._storage, files)
        if board.background_image:
            await delete_keys(self._storage, [board.background_image])
