from enum import StrEnum, auto

from shared.application.exceptions import (
    ApplicationError,
    Conflict,
    Forbidden,
    NotFound,
)


class WorkspaceErrorCode(StrEnum):
    WORKSPACE_NOT_FOUND = auto()
    WORKSPACE_ADMIN_REQUIRED = auto()
    WORKSPACE_NOT_EMPTY = auto()
    INVITATION_NOT_FOUND = auto()
    INVITATION_CLOSED = auto()
    INVITATION_FOR_ANOTHER_EMAIL = auto()


class WorkspaceNotFound(NotFound):
    code: StrEnum = WorkspaceErrorCode.WORKSPACE_NOT_FOUND


class WorkspaceAdminRequired(Forbidden):
    code: StrEnum = WorkspaceErrorCode.WORKSPACE_ADMIN_REQUIRED


class WorkspaceNotEmpty(Conflict):
    """It still has boards."""

    code: StrEnum = WorkspaceErrorCode.WORKSPACE_NOT_EMPTY


class InvitationNotFound(NotFound):
    code: StrEnum = WorkspaceErrorCode.INVITATION_NOT_FOUND


class InvitationClosed(ApplicationError):
    """Already used, or too old."""

    code: StrEnum = WorkspaceErrorCode.INVITATION_CLOSED


class InvitationForAnotherEmail(Forbidden):
    code: StrEnum = WorkspaceErrorCode.INVITATION_FOR_ANOTHER_EMAIL
