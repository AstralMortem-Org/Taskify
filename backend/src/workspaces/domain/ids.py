from dataclasses import dataclass

from shared.domain.value_objects import UuidVO


@dataclass(slots=True, frozen=True)
class WorkspaceID(UuidVO):
    pass


@dataclass(slots=True, frozen=True)
class InvitationID(UuidVO):
    pass
