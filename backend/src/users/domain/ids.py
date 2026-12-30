from dataclasses import dataclass

from shared.domain.value_objects import UuidVO


@dataclass(slots=True, frozen=True)
class UserID(UuidVO):
    pass


@dataclass(slots=True, frozen=True)
class OAuthAccountID(UuidVO):
    pass


@dataclass(slots=True, frozen=True)
class ApiTokenID(UuidVO):
    pass
