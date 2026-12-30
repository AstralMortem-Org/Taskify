from shared.application.handlers import CommandHandler
from users.application.exceptions import UserNotFound
from users.application.ports.uow import IUserUnitOfWork
from users.domain.entities import User
from users.domain.ids import UserID
from workspaces.application.commands import AcceptInvitationCommand
from workspaces.application.exceptions import (
    InvitationClosed,
    InvitationForAnotherEmail,
    InvitationNotFound,
)
from workspaces.application.ports.uow import IWorkspaceUnitOfWork
from workspaces.application.queries import WorkspaceResultDTO
from workspaces.domain.entities import Invitation


class AcceptInvitationCommandHandler(
    CommandHandler[AcceptInvitationCommand, WorkspaceResultDTO]
):
    def __init__(self, uow: IWorkspaceUnitOfWork, users_uow: IUserUnitOfWork):
        self._uow = uow
        self._users_uow = users_uow

    async def handle(self, cmd: AcceptInvitationCommand) -> WorkspaceResultDTO:
        user = await self._get_user(cmd.user_id)
        async with self._uow:
            invitation = await self._uow.invitations.get_by_token_hash_locked(
                Invitation.hash_token(cmd.token)
            )
            if invitation is None:
                raise InvitationNotFound()
            if not invitation.is_open:
                raise InvitationClosed()
            if invitation.email != user.email:
                raise InvitationForAnotherEmail({"email": invitation.email.value})
            workspace = await self._uow.workspaces.get_locked(invitation.workspace_id)
            assert workspace is not None  # its invitations go with it
            if user.id not in workspace.roles:  # never lowers a role
                workspace.set_role(user.id, invitation.role)
                await self._uow.workspaces.update(workspace)
            invitation.accept()
            await self._uow.invitations.update(invitation)
            await self._uow.commit()
        return WorkspaceResultDTO.from_entity(workspace, user.id)

    async def _get_user(self, user_id: UserID) -> User:
        async with self._users_uow:
            user = await self._users_uow.users.get(user_id)
        if user is None:
            raise UserNotFound({"user_id": str(user_id)})
        return user
