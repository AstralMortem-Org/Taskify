from boards.application import access
from boards.application.commands import EditBoardCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import BoardResultDTO
from shared.application.handlers import CommandHandler


class EditBoardCommandHandler(CommandHandler[EditBoardCommand, BoardResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: EditBoardCommand) -> BoardResultDTO:
        async with self._uow:
            board = await access.get_board(self._uow, cmd.board_id, cmd.user_id)
            board.edit(
                title=cmd.title,
                key=cmd.key,
                description=cmd.description,
                background=cmd.background,
            )
            await self._uow.boards.update(board)
            await self._uow.commit()
        return BoardResultDTO.from_entity(board)
