from shared.application.handlers import CommandHandler
from workspaces.application import access
from workspaces.application.commands import RevokeInvitationCommand
from workspaces.application.exceptions import (
    InvitationNotFound,
    WorkspaceNotFound,
)
from workspaces.application.ports.uow import IWorkspaceUnitOfWork


class RevokeInvitationCommandHandler(CommandHandler[RevokeInvitationCommand, None]):
    def __init__(self, uow: IWorkspaceUnitOfWork):
        self._uow = uow

    async def handle(self, cmd: RevokeInvitationCommand) -> None:
        async with self._uow:
            invitation = await self._uow.invitations.get(cmd.invitation_id)
            missing = InvitationNotFound({"invitation_id": str(cmd.invitation_id)})
            if invitation is None:
                raise missing
            try:
                workspace = await access.get_workspace(
                    self._uow, invitation.workspace_id, cmd.user_id
                )
            except WorkspaceNotFound:
                raise missing from None
            access.require_admin(workspace, cmd.user_id)
            await self._uow.invitations.delete(invitation)
            await self._uow.commit()
