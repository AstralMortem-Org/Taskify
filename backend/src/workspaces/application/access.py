"""Loads workspaces on behalf of a user; strangers are told they do not exist."""

from users.domain.ids import UserID
from workspaces.application.exceptions import (
    WorkspaceAdminRequired,
    WorkspaceNotFound,
)
from workspaces.application.ports.uow import IWorkspaceUnitOfWork
from workspaces.domain.entities import Workspace
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.ids import WorkspaceID


async def get_workspace(
    uow: IWorkspaceUnitOfWork, workspace_id: WorkspaceID, user_id: UserID
) -> Workspace:
    """Locked: two admins demoting each other must not both succeed."""
    workspace = await uow.workspaces.get_locked(workspace_id)
    if workspace is None or user_id not in workspace.roles:
        raise WorkspaceNotFound({"workspace_id": str(workspace_id)})
    return workspace


def require_admin(workspace: Workspace, user_id: UserID) -> None:
    if workspace.roles[user_id] is not WorkspaceRole.ADMIN:
        raise WorkspaceAdminRequired({"workspace_id": str(workspace.id)})
