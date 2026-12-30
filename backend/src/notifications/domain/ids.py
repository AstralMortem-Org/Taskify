from dataclasses import dataclass

from shared.domain.value_objects import UuidVO


@dataclass(slots=True, frozen=True)
class NotificationID(UuidVO):
    pass
