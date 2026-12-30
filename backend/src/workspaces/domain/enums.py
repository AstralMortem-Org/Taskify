from enum import StrEnum


class WorkspaceRole(StrEnum):
    # Manages the workspace and every board in it, private ones included.
    ADMIN = "admin"
    # Creates boards and works on those shared with the workspace.
    MEMBER = "member"
    # Reads what is shared with the workspace.
    VIEWER = "viewer"
