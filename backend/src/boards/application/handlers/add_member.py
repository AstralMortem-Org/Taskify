from boards.application import access
from boards.application.commands import AddMemberCommand
from boards.application.ports.uow import IBoardUnitOfWork
from shared.application.handlers import CommandHandler
from users.application.exceptions import UserNotFound
from users.application.ports.uow import IUserUnitOfWork
from users.domain.ids import UserID


class AddMemberCommandHandler(CommandHandler[AddMemberCommand, None]):
    def __init__(self, uow: IBoardUnitOfWork, users_uow: IUserUnitOfWork):
        self._uow = uow
        self._users_uow = users_uow

    async def handle(self, cmd: AddMemberCommand) -> None:
        await self._check_user_exists(cmd.member_id)
        async with self._uow:
            board = await access.get_board(self._uow, cmd.board_id, cmd.user_id)
            await access.require_manager(self._uow, board, cmd.user_id)
            board.set_member(cmd.member_id, cmd.role)
            await self._uow.boards.update(board)
            await self._uow.commit()

    async def _check_user_exists(self, user_id: UserID) -> None:
        async with self._users_uow:
            if await self._users_uow.users.get(user_id) is None:
                raise UserNotFound({"user_id": str(user_id)})
