from enum import StrEnum, auto

from shared.domain.exceptions import DomainError


class WorkspaceDomainErrorCode(StrEnum):
    LAST_WORKSPACE_ADMIN = auto()


class LastWorkspaceAdmin(DomainError):
    """Without an admin nobody could manage the workspace again."""

    code: StrEnum = WorkspaceDomainErrorCode.LAST_WORKSPACE_ADMIN
