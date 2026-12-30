from dataclasses import dataclass

from shared.application.commands import Command
from users.domain.ids import UserID
from users.domain.value_objects import Email
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.ids import InvitationID, WorkspaceID


@dataclass(slots=True, frozen=True)
class CreateWorkspaceCommand(Command):
    user_id: UserID
    name: str


@dataclass(slots=True, frozen=True)
class RenameWorkspaceCommand(Command):
    user_id: UserID
    workspace_id: WorkspaceID
    name: str


@dataclass(slots=True, frozen=True)
class SetTimeRulesCommand(Command):
    user_id: UserID
    workspace_id: WorkspaceID
    workday_minutes: int
    members_see_time: bool


@dataclass(slots=True, frozen=True)
class DeleteWorkspaceCommand(Command):
    user_id: UserID
    workspace_id: WorkspaceID


@dataclass(slots=True, frozen=True)
class SetWorkspaceMemberCommand(Command):
    user_id: UserID
    workspace_id: WorkspaceID
    member_id: UserID
    role: WorkspaceRole


@dataclass(slots=True, frozen=True)
class RemoveWorkspaceMemberCommand(Command):
    user_id: UserID
    workspace_id: WorkspaceID
    member_id: UserID


@dataclass(slots=True, frozen=True)
class InviteCommand(Command):
    user_id: UserID
    workspace_id: WorkspaceID
    email: Email
    role: WorkspaceRole


@dataclass(slots=True, frozen=True)
class RevokeInvitationCommand(Command):
    user_id: UserID
    invitation_id: InvitationID


@dataclass(slots=True, frozen=True)
class AcceptInvitationCommand(Command):
    user_id: UserID
    token: str
