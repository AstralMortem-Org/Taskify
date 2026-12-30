from shared.application.handlers import CommandHandler
from workspaces.application import access
from workspaces.application.commands import DeleteWorkspaceCommand
from workspaces.application.ports.uow import IWorkspaceUnitOfWork


class DeleteWorkspaceCommandHandler(CommandHandler[DeleteWorkspaceCommand, None]):
    def __init__(self, uow: IWorkspaceUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: DeleteWorkspaceCommand) -> None:
        async with self._uow:
            workspace = await access.get_workspace(
                self._uow, cmd.workspace_id, cmd.user_id
            )
            access.require_admin(workspace, cmd.user_id)
            await self._uow.workspaces.delete(workspace)
            await self._uow.commit()
