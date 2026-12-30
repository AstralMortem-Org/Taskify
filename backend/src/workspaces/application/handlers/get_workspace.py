from shared.application.handlers import QueryHandler
from users.application.ports.uow import IUserUnitOfWork
from users.application.queries import UserSummaryResultDTO
from workspaces.application import access
from workspaces.application.ports.uow import IWorkspaceUnitOfWork
from workspaces.application.queries import (
    GetWorkspaceQuery,
    InvitationResultDTO,
    WorkspaceDetailResultDTO,
    WorkspaceMemberResultDTO,
    WorkspaceResultDTO,
)
from workspaces.domain.enums import WorkspaceRole


class GetWorkspaceQueryHandler(
    QueryHandler[GetWorkspaceQuery, WorkspaceDetailResultDTO]
):
    def __init__(self, uow: IWorkspaceUnitOfWork, users_uow: IUserUnitOfWork):
        self._uow = uow
        self._users_uow = users_uow

    async def handle(self, query: GetWorkspaceQuery) -> WorkspaceDetailResultDTO:
        async with self._uow:
            workspace = await access.get_workspace(
                self._uow, query.workspace_id, query.user_id
            )
            is_admin = workspace.roles[query.user_id] is WorkspaceRole.ADMIN
            invitations = (
                await self._uow.invitations.list_open(workspace.id) if is_admin else []
            )
        async with self._users_uow:
            users = await self._users_uow.users.list_by_ids(workspace.roles)
        return WorkspaceDetailResultDTO(
            workspace=WorkspaceResultDTO.from_entity(workspace, query.user_id),
            members=[
                WorkspaceMemberResultDTO(
                    person=UserSummaryResultDTO.from_entity(user),
                    role=workspace.roles[user.id],
                )
                for user in sorted(users, key=lambda user: user.username)
            ],
            invitations=[InvitationResultDTO.from_entity(item) for item in invitations],
        )
