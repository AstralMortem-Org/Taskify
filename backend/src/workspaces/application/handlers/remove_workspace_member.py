from shared.application.handlers import CommandHandler
from workspaces.application import access
from workspaces.application.commands import RemoveWorkspaceMemberCommand
from workspaces.application.ports.uow import IWorkspaceUnitOfWork


class RemoveWorkspaceMemberCommandHandler(
    CommandHandler[RemoveWorkspaceMemberCommand, None]
):
    def __init__(self, uow: IWorkspaceUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: RemoveWorkspaceMemberCommand) -> None:
        async with self._uow:
            workspace = await access.get_workspace(
                self._uow, cmd.workspace_id, cmd.user_id
            )
            if cmd.member_id != cmd.user_id:  # anybody may leave
                access.require_admin(workspace, cmd.user_id)
            workspace.remove(cmd.member_id)
            await self._uow.workspaces.update(workspace)
            await self._uow.commit()
