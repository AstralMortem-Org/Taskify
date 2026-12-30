from enum import StrEnum

from fastapi import status

from workspaces.application.exceptions import WorkspaceErrorCode
from workspaces.domain.exceptions import WorkspaceDomainErrorCode

ERROR_STATUS: dict[StrEnum, int] = {
    WorkspaceErrorCode.WORKSPACE_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    WorkspaceErrorCode.WORKSPACE_ADMIN_REQUIRED: status.HTTP_403_FORBIDDEN,
    WorkspaceErrorCode.WORKSPACE_NOT_EMPTY: status.HTTP_409_CONFLICT,
    WorkspaceErrorCode.INVITATION_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    WorkspaceErrorCode.INVITATION_CLOSED: status.HTTP_410_GONE,
    WorkspaceErrorCode.INVITATION_FOR_ANOTHER_EMAIL: status.HTTP_403_FORBIDDEN,
    WorkspaceDomainErrorCode.LAST_WORKSPACE_ADMIN: status.HTTP_409_CONFLICT,
}
