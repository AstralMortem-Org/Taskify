from boards.application import access
from boards.application.commands import RemoveMemberCommand
from boards.application.ports.uow import IBoardUnitOfWork
from shared.application.handlers import CommandHandler


class RemoveMemberCommandHandler(CommandHandler[RemoveMemberCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: RemoveMemberCommand) -> None:
        async with self._uow:
            board = await access.get_board(self._uow, cmd.board_id, cmd.user_id)
            await access.require_manager(self._uow, board, cmd.user_id)
            board.remove_member(cmd.member_id)
            await self._uow.boards.update(board)
            await self._uow.commit()
