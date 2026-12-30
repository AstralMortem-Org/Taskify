from abc import ABC
from dataclasses import dataclass
from typing import Generic, TypeVar

from shared.domain.value_objects import DefaultVO

_ID = TypeVar("_ID", bound=DefaultVO)


@dataclass(slots=True)
class Entity(ABC):
    pass


@dataclass(slots=True)
class IDEntity(Entity, Generic[_ID]):
    id: _ID

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, value: object, /) -> bool:
        if not isinstance(value, IDEntity):
            return NotImplemented
        return self.id == value.id
