from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError

from shared.application.exceptions import Conflict
from shared.infrastructure.db.uow import SAUnitOfWork


class _FailingSession:
    def __init__(self) -> None:
        self.rollbacks = 0

    async def commit(self) -> None:
        raise IntegrityError("INSERT", {}, Exception("duplicate key"))

    async def flush(self) -> None:
        raise IntegrityError("INSERT", {}, Exception("duplicate key"))

    async def rollback(self) -> None:
        self.rollbacks += 1

    async def close(self) -> None:
        pass


@pytest.mark.parametrize("op", ["commit", "flush"])
async def test_integrity_error_rolls_back_and_raises_conflict(op: str):
    session: Any = _FailingSession()

    with pytest.raises(Conflict):
        async with SAUnitOfWork(factory=None, ext_session=session) as uow:  # type: ignore[arg-type]
            await getattr(uow, op)()

    assert session.rollbacks >= 1
