from typing import Protocol

from users.domain.ids import UserID
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.ids import WorkspaceID


class IWorkspaceRoles(Protocol):
    """What other modules need to know about a workspace to decide who may do what."""

    async def get(
        self, workspace_id: WorkspaceID, user_id: UserID
    ) -> WorkspaceRole | None: ...
    async def list_members(
        self, workspace_id: WorkspaceID
    ) -> dict[UserID, WorkspaceRole]: ...
    async def list_for_user(
        self, user_id: UserID
    ) -> dict[WorkspaceID, WorkspaceRole]: ...
