from shared.application.handlers import CommandHandler
from shared.application.ports.email import IEmailSender
from workspaces.application import access
from workspaces.application.commands import InviteCommand
from workspaces.application.ports.uow import IWorkspaceUnitOfWork
from workspaces.application.queries import InvitationResultDTO
from workspaces.domain.entities import Invitation


class InviteCommandHandler(CommandHandler[InviteCommand, InvitationResultDTO]):
    def __init__(
        self,
        uow: IWorkspaceUnitOfWork,
        email_sender: IEmailSender,
        frontend_url: str,
    ):
        self._uow = uow
        self._email = email_sender
        self._frontend_url = frontend_url

    async def handle(self, cmd: InviteCommand) -> InvitationResultDTO:
        async with self._uow:
            workspace = await access.get_workspace(
                self._uow, cmd.workspace_id, cmd.user_id
            )
            access.require_admin(workspace, cmd.user_id)
            invitation, token = Invitation.create(
                workspace_id=workspace.id, email=cmd.email, role=cmd.role
            )
            await self._uow.invitations.delete_open_for(workspace.id, cmd.email)
            await self._uow.invitations.add(invitation)
            await self._uow.commit()
        await self._email.send(
            to=cmd.email.value,
            subject=f"Join {workspace.name} on Taskify",
            body=(
                f"You are invited to the workspace {workspace.name} on Taskify.\n\n"
                f"Accept within 7 days: {self._frontend_url}/invite?token={token}\n\n"
                "Sign up or log in with this email address."
            ),
        )
        return InvitationResultDTO.from_entity(invitation)
