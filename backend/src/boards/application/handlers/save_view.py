from boards.application import access
from boards.application.commands import SaveViewCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import ViewResultDTO
from boards.domain.entities import SavedView
from shared.application.handlers import CommandHandler


class SaveViewCommandHandler(CommandHandler[SaveViewCommand, ViewResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: SaveViewCommand) -> ViewResultDTO:
        async with self._uow:
            board = await access.get_board(self._uow, cmd.board_id, cmd.user_id)
            view = SavedView.create(board_id=board.id, name=cmd.name, filter=cmd.filter)
            await self._uow.views.add(view)
            await self._uow.commit()
        return ViewResultDTO.from_entity(view)
