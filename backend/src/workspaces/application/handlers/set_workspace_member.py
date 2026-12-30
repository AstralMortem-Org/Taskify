from shared.application.handlers import CommandHandler
from users.application.exceptions import UserNotFound
from users.application.ports.uow import IUserUnitOfWork
from workspaces.application import access
from workspaces.application.commands import SetWorkspaceMemberCommand
from workspaces.application.ports.uow import IWorkspaceUnitOfWork


class SetWorkspaceMemberCommandHandler(CommandHandler[SetWorkspaceMemberCommand, None]):
    def __init__(self, uow: IWorkspaceUnitOfWork, users_uow: IUserUnitOfWork):
        self._uow = uow
        self._users_uow = users_uow

    async def handle(self, cmd: SetWorkspaceMemberCommand) -> None:
        async with self._users_uow:
            if await self._users_uow.users.get(cmd.member_id) is None:
                raise UserNotFound({"user_id": str(cmd.member_id)})
        async with self._uow:
            workspace = await access.get_workspace(
                self._uow, cmd.workspace_id, cmd.user_id
            )
            access.require_admin(workspace, cmd.user_id)
            workspace.set_role(cmd.member_id, cmd.role)
            await self._uow.workspaces.update(workspace)
            await self._uow.commit()
