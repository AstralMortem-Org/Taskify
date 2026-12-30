"""Workspace test data. ``USER_ID`` is a member, and ``ADMIN_ID`` runs the workspace."""

import uuid

from tests.factories import users as u
from users.domain.ids import UserID
from workspaces.domain.entities import Workspace
from workspaces.domain.enums import WorkspaceRole
from workspaces.domain.ids import WorkspaceID

WORKSPACE_ID = WorkspaceID(uuid.UUID("00000000-0000-0000-0000-0000000000e1"))
ADMIN_ID = UserID(uuid.UUID("00000000-0000-0000-0000-000000000009"))


def make_workspace(
    *,
    id: WorkspaceID = WORKSPACE_ID,
    name: str = "Acme",
    roles: dict[UserID, WorkspaceRole] | None = None,
) -> Workspace:
    default = {ADMIN_ID: WorkspaceRole.ADMIN, u.USER_ID: WorkspaceRole.MEMBER}
    return Workspace(id=id, name=name, roles=dict(roles or default))
