from boards.application import access
from boards.application.commands import SetBoardVisibilityCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import BoardResultDTO
from shared.application.handlers import CommandHandler


class SetBoardVisibilityCommandHandler(
    CommandHandler[SetBoardVisibilityCommand, BoardResultDTO]
):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: SetBoardVisibilityCommand) -> BoardResultDTO:
        async with self._uow:
            board = await access.get_board(self._uow, cmd.board_id, cmd.user_id)
            await access.require_manager(self._uow, board, cmd.user_id)
            board.is_shared = cmd.is_shared
            if cmd.is_public:
                board.publish()
            else:
                board.unpublish()
            await self._uow.boards.update(board)
            await self._uow.commit()
        return BoardResultDTO.from_entity(board)
