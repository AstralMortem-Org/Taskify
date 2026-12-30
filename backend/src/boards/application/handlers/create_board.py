from boards.application.commands import CreateBoardCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import BoardResultDTO
from boards.domain.entities import Board
from shared.application.handlers import CommandHandler


class CreateBoardCommandHandler(CommandHandler[CreateBoardCommand, BoardResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: CreateBoardCommand) -> BoardResultDTO:
        board = Board.create(
            owner_id=cmd.user_id,
            title=cmd.title,
            key=cmd.key,
            description=cmd.description,
            background=cmd.background,
        )
        async with self._uow:
            await self._uow.boards.add(board)
            await self._uow.commit()
        return BoardResultDTO.from_entity(board)
