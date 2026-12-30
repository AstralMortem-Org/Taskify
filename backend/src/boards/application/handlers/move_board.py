from boards.application import access
from boards.application.commands import MoveBoardCommand
from boards.application.exceptions import CannotCreateBoardsHere
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import BoardResultDTO
from boards.domain.enums import BoardRight
from shared.application.handlers import CommandHandler
from workspaces.domain.enums import WorkspaceRole


class MoveBoardCommandHandler(CommandHandler[MoveBoardCommand, BoardResultDTO]):
    """Into another workspace. People added to the board itself stay on it."""

    def __init__(self, uow: IBoardUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: MoveBoardCommand) -> BoardResultDTO:
        async with self._uow:
            board = await access.get_board(
                self._uow, cmd.board_id, cmd.user_id, BoardRight.MANAGE
            )
            roles = await self._uow.workspace_roles.list_members(cmd.workspace_id)
            if roles.get(cmd.user_id) not in (
                WorkspaceRole.ADMIN,
                WorkspaceRole.MEMBER,
            ):
                raise CannotCreateBoardsHere({"workspace_id": str(cmd.workspace_id)})
            # An owner who is not there could not open the board any more.
            owner_id = board.owner_id if board.owner_id in roles else cmd.user_id
            board.move_to_workspace(cmd.workspace_id, owner_id)
            await self._uow.boards.update(board)
            await self._uow.commit()
        return BoardResultDTO.from_entity(board)
