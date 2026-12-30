from shared.application.handlers import CommandHandler
from workspaces.application.commands import CreateWorkspaceCommand
from workspaces.application.ports.uow import IWorkspaceUnitOfWork
from workspaces.application.queries import WorkspaceResultDTO
from workspaces.domain.entities import Workspace


class CreateWorkspaceCommandHandler(
    CommandHandler[CreateWorkspaceCommand, WorkspaceResultDTO]
):
    def __init__(self, uow: IWorkspaceUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: CreateWorkspaceCommand) -> WorkspaceResultDTO:
        workspace = Workspace.create(name=cmd.name, admin_id=cmd.user_id)
        async with self._uow:
            await self._uow.workspaces.add(workspace)
            await self._uow.commit()
        return WorkspaceResultDTO.from_entity(workspace, cmd.user_id)
