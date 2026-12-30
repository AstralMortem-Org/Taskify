from typing import Any, ClassVar, Generic, TypeVar

from sqlalchemy import Select, delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shared.domain.entities import Entity
from shared.domain.pagination import Page, PageParams
from shared.domain.repository import IRepository
from shared.domain.value_objects import DefaultVO
from shared.infrastructure.db.orm import BaseORM

_E = TypeVar("_E", bound=Entity)
_M = TypeVar("_M", bound=BaseORM)
_ID = TypeVar("_ID", bound=DefaultVO)


class BaseSARepository(IRepository[_E, _ID], Generic[_E, _M, _ID]):
    orm_model: type[_M]
    _pk_fields: ClassVar[tuple[str, ...]] = ("id",)
    _entity_pk_fields: ClassVar[tuple[str, ...]] = ("id",)
    _not_found_error: ClassVar[Exception] = Exception("Not found")

    def __init__(self, session: AsyncSession):
        self._session = session

    @property
    def select_stmt(self) -> Select[tuple[_M]]:
        return select(self.orm_model)

    def map_to_entity(self, model: _M) -> _E:
        raise NotImplementedError(
            f"Implement {self.__class__.__name__}.map_to_entity() method"
        )

    def map_to_model(self, entity: _E) -> _M:
        raise NotImplementedError(
            f"Implement {self.__class__.__name__}.map_to_model() method"
        )

    def update_model(self, model: _M, entity: _E):
        raise NotImplementedError(f"Implement {self.__class__.__name__}.update_model()")

    def _model_identity(self, model: _M) -> tuple[Any, ...]:
        return tuple(getattr(model, field) for field in self._pk_fields)

    def _identity_clauses(self, identity: tuple[Any, ...]) -> list[Any]:
        clauses: list[Any] = []
        for field, value in zip(self._pk_fields, identity):
            if not hasattr(self.orm_model, field):
                raise ValueError(
                    f"{self.orm_model.__name__} has no {field!r} primary-key column"
                )
            clauses.append(getattr(self.orm_model, field) == value)
        return clauses

    async def _get_by_identity(self, identity: tuple[Any, ...]) -> _M | None:
        stmt = self.select_stmt.where(*self._identity_clauses(identity)).limit(1)
        return await self._session.scalar(stmt)

    def _entity_identity(self, entity: _E) -> tuple[Any, ...]:
        identity: list[Any] = []
        for field in self._entity_pk_fields:
            if not hasattr(entity, field):
                raise ValueError(
                    f"Can not resolve primary key: entity has no {field!r} field"
                )
            identity.append(getattr(entity, field).value)
        return tuple(identity)

    async def get(self, id: _ID) -> _E | None:
        if len(self._pk_fields) != 1:
            raise ValueError("get() requires a single-column primary key")
        model = await self._get_by_identity((id.value,))
        return self.map_to_entity(model) if model is not None else None

    async def add(self, entity: _E) -> None:
        model = self.map_to_model(entity)
        self._session.add(model)

    async def update(self, entity: _E) -> _E:
        identity = self._entity_identity(entity)
        model = await self._get_by_identity(identity)
        if model is None:
            raise self._not_found_error

        self.update_model(model, entity)
        await self._session.flush()
        await self._session.refresh(model)
        return self.map_to_entity(model)

    async def delete(self, entity: _E):
        # Core DELETE: a model rebuilt by map_to_model() is transient, and the
        # session refuses to delete those. Children go through ON DELETE CASCADE.
        await self._session.execute(
            delete(self.orm_model).where(
                *self._identity_clauses(self._entity_identity(entity))
            )
        )

    async def paginate(self, stmt: Select[_M], params: PageParams) -> Page[_E]:
        count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
        total = await self._session.scalar(count_stmt) or 0

        window = stmt.limit(params.limit).offset(params.offset)
        rows = await self._session.scalars(window)
        items = [self.map_to_entity(m) for m in rows.all()]
        return Page.create(items, total, params)
