from dataclasses import dataclass
from datetime import datetime

from shared.application.queries import Query, QueryResultDTO
from users.application.queries import UserSummaryResultDTO
from users.domain.ids import UserID
from workspaces.domain.entities import Invitation, Workspace
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.ids import InvitationID, WorkspaceID


@dataclass(slots=True, frozen=True)
class ListWorkspacesQuery(Query):
    user_id: UserID


@dataclass(slots=True, frozen=True)
class GetWorkspaceQuery(Query):
    user_id: UserID
    workspace_id: WorkspaceID


@dataclass(slots=True, frozen=True)
class WorkspaceResultDTO(QueryResultDTO):
    id: WorkspaceID
    name: str
    role: WorkspaceRole  # of the user who asked
    workday_minutes: int
    members_see_time: bool

    @classmethod
    def from_entity(cls, workspace: Workspace, user_id: UserID) -> WorkspaceResultDTO:
        return cls(
            id=workspace.id,
            name=workspace.name,
            role=workspace.roles[user_id],
            workday_minutes=workspace.workday_minutes,
            members_see_time=workspace.members_see_time,
        )


@dataclass(slots=True, frozen=True)
class WorkspaceMemberResultDTO(QueryResultDTO):
    person: UserSummaryResultDTO
    role: WorkspaceRole


@dataclass(slots=True, frozen=True)
class InvitationResultDTO(QueryResultDTO):
    id: InvitationID
    email: str
    role: WorkspaceRole
    expires_at: datetime

    @classmethod
    def from_entity(cls, invitation: Invitation) -> InvitationResultDTO:
        return cls(
            id=invitation.id,
            email=invitation.email.value,
            role=invitation.role,
            expires_at=invitation.expires_at,
        )


@dataclass(slots=True, frozen=True)
class WorkspaceDetailResultDTO(QueryResultDTO):
    workspace: WorkspaceResultDTO
    members: list[WorkspaceMemberResultDTO]
    invitations: list[InvitationResultDTO]  # admins only
