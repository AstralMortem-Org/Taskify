from boards.application import access
from boards.application.commands import SetCardLookCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import BoardResultDTO
from shared.application.handlers import CommandHandler


class SetCardLookCommandHandler(CommandHandler[SetCardLookCommand, BoardResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: SetCardLookCommand) -> BoardResultDTO:
        async with self._uow:
            board = await access.get_board(self._uow, cmd.board_id, cmd.user_id)
            board.hidden_card_fields = cmd.hidden_fields
            await self._uow.boards.update(board)
            await self._uow.commit()
        return BoardResultDTO.from_entity(board)
