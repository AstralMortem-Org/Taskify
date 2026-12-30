from boards.application import access
from boards.application.commands import MoveListCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.ordering import place
from shared.application.handlers import CommandHandler


class MoveListCommandHandler(CommandHandler[MoveListCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: MoveListCommand) -> None:
        async with self._uow:
            board_list, board = await access.get_list(
                self._uow, cmd.list_id, cmd.user_id
            )
            siblings = await self._uow.lists.list_by_board(board.id)
            await self._uow.lists.save_positions(
                place(siblings, board_list, cmd.position)
            )
            await self._uow.commit()
