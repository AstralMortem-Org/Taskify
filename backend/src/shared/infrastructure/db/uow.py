from types import TracebackType
from typing import Self

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from shared.application.exceptions import Conflict
from shared.application.ports.uow import IUnitOfWork


class SAUnitOfWork(IUnitOfWork):
    def __init__(
        self,
        factory: async_sessionmaker[AsyncSession],
        ext_session: AsyncSession | None = None,
    ):
        self._factory = factory
        self._ext_session = ext_session
        self._session: AsyncSession | None = None

    async def __aenter__(self) -> Self:
        self._session = self._ext_session or self._factory()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ):
        try:
            if exc_type is not None:
                await self.rollback()
        finally:
            await self.session.close()

    @property
    def session(self) -> AsyncSession:
        if self._session is None:
            raise RuntimeError(
                "To use session you need run context manager: async with SAUnitOfWork() as uow:"
            )
        return self._session

    async def rollback(self):
        await self.session.rollback()

    # A constraint violation (e.g. a unique email lost in a race) must not look
    # like success: roll back and raise a mapped 409 instead.
    async def commit(self) -> None:
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise Conflict(msg="Integrity constraint violated") from exc

    async def flush(self) -> None:
        try:
            await self.session.flush()
        except IntegrityError as exc:
            await self.session.rollback()
            raise Conflict(msg="Integrity constraint violated") from exc
