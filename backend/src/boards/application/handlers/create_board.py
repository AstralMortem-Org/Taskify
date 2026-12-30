from boards.application.commands import CreateBoardCommand
from boards.application.exceptions import CannotCreateBoardsHere
from boards.application.ports.uow import IBoardUnitOfWork
from boards.application.queries import BoardResultDTO
from boards.domain.entities import Board
from shared.application.handlers import CommandHandler
from users.domain.ids import UserID
from workspaces.application.ports.uow import IWorkspaceUnitOfWork
from workspaces.domain.entities import Workspace
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.ids import WorkspaceID

FIRST_WORKSPACE_NAME = "My workspace"


class CreateBoardCommandHandler(CommandHandler[CreateBoardCommand, BoardResultDTO]):
    def __init__(self, uow: IBoardUnitOfWork, workspaces_uow: IWorkspaceUnitOfWork):
        self._uow = uow
        self._workspaces_uow = workspaces_uow

    async def handle(self, cmd: CreateBoardCommand) -> BoardResultDTO:
        workspace_id = cmd.workspace_id or await self._default_workspace(cmd.user_id)
        async with self._uow:
            role = await self._uow.workspace_roles.get(workspace_id, cmd.user_id)
            if role not in (WorkspaceRole.ADMIN, WorkspaceRole.MEMBER):
                raise CannotCreateBoardsHere({"workspace_id": str(workspace_id)})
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

    async def _default_workspace(self, user_id: UserID) -> WorkspaceID:
        async with self._workspaces_uow:
            for workspace in await self._workspaces_uow.workspaces.list_for_user(
                user_id
            ):
                if workspace.roles[user_id] is not WorkspaceRole.VIEWER:
                    return workspace.id
            workspace = Workspace.create(name=FIRST_WORKSPACE_NAME, admin_id=user_id)
            await self._workspaces_uow.workspaces.add(workspace)
            await self._workspaces_uow.commit()
            return workspace.id
