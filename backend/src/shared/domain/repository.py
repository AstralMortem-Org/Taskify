from typing import Protocol, TypeVar

from shared.domain.entities import Entity
from shared.domain.value_objects import DefaultVO

_T = TypeVar("_T", bound=Entity)
_ID_contra = TypeVar("_ID_contra", bound=DefaultVO, contravariant=True)


class IRepository(Protocol[_T, _ID_contra]):
    async def get(self, id: _ID_contra) -> _T | None: ...
    async def add(self, entity: _T) -> None: ...
    async def update(self, entity: _T) -> _T: ...
    async def delete(self, entity: _T) -> None: ...
