from typing import Protocol

from shared.domain.repository import IRepository
from users.domain.ids import UserID
from users.domain.value_objects import Email
from workspaces.domain.entities import Invitation, Workspace
from workspaces.domain.ids import InvitationID, WorkspaceID


class IWorkspaceRepository(IRepository[Workspace, WorkspaceID], Protocol):
    async def get_locked(self, id: WorkspaceID) -> Workspace | None:
        """Like get(), but makes other get_locked() callers wait for the commit."""
        ...

    async def list_for_user(self, user_id: UserID) -> list[Workspace]:
        """Oldest first."""
        ...


class IInvitationRepository(IRepository[Invitation, InvitationID], Protocol):
    async def get_by_token_hash_locked(self, token_hash: str) -> Invitation | None: ...
    async def list_open(self, workspace_id: WorkspaceID) -> list[Invitation]: ...
    async def delete_open_for(self, workspace_id: WorkspaceID, email: Email) -> None:
        """So that inviting somebody again replaces the earlier invitation."""
        ...
