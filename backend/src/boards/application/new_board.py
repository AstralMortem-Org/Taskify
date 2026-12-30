"""Starts a board; both creating and importing one do."""

from boards.application.exceptions import CannotCreateBoardsHere
from boards.application.ports.uow import IBoardUnitOfWork
from users.domain.ids import UserID
from workspaces.application.ports.uow import IWorkspaceUnitOfWork
from workspaces.domain.entities import Workspace
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.ids import WorkspaceID

FIRST_WORKSPACE_NAME = "My workspace"


async def require_place(
    uow: IBoardUnitOfWork, workspace_id: WorkspaceID, user_id: UserID
) -> None:
    role = await uow.workspace_roles.get(workspace_id, user_id)
    if role not in (WorkspaceRole.ADMIN, WorkspaceRole.MEMBER):
        raise CannotCreateBoardsHere({"workspace_id": str(workspace_id)})


async def default_workspace(uow: IWorkspaceUnitOfWork, user_id: UserID) -> WorkspaceID:
    async with uow:
        for workspace in await uow.workspaces.list_for_user(user_id):
            if workspace.roles[user_id] is not WorkspaceRole.VIEWER:
                return workspace.id
        workspace = Workspace.create(name=FIRST_WORKSPACE_NAME, admin_id=user_id)
        await uow.workspaces.add(workspace)
        await uow.commit()
        return workspace.id
