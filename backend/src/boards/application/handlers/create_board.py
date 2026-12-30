from boards.application.commands import CreateBoardCommand
from boards.application.new_board import default_workspace, require_place
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import BoardResultDTO
from boards.domain.entities import Board
from shared.application.handlers import CommandHandler
from workspaces.application.ports.uow import IWorkspaceUnitOfWork


class CreateBoardCommandHandler(CommandHandler[CreateBoardCommand, BoardResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork, workspaces_uow: IWorkspaceUnitOfWork):
        self._uow = uow
        self._workspaces_uow = workspaces_uow

    async def handle(self, cmd: CreateBoardCommand) -> BoardResultDTO:
        workspace_id = cmd.workspace_id or await default_workspace(
            self._workspaces_uow, cmd.user_id
        )
        async with self._uow:
            await require_place(self._uow, workspace_id, cmd.user_id)
            board = Board.create(
                workspace_id=workspace_id,
                owner_id=cmd.user_id,
                title=cmd.title,
                key=cmd.key,
                description=cmd.description,
                background=cmd.background,
                is_shared=cmd.is_shared,
            )
            await self._uow.boards.add(board)
            await self._uow.commit()
        return BoardResultDTO.from_entity(board)
