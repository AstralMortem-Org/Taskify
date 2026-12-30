from boards.application import access
from boards.application.commands import DisconnectGitHubCommand
from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.enums import BoardRight
from shared.application.handlers import CommandHandler


class DisconnectGitHubCommandHandler(CommandHandler[DisconnectGitHubCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DisconnectGitHubCommand) -> None:
        async with self._uow:
            board = await access.get_board(
                self._uow, cmd.board_id, cmd.user_id, BoardRight.MANAGE
            )
            connection = await self._uow.github.get_by_board(board.id)
            if connection:
                await self._uow.github.delete(connection)
                await self._uow.commit()
