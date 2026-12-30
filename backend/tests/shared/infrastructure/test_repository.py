from typing import Any

from users.domain.ids import UserID
from users.infrastructure.repository import SAUserRepository


class _Session:
    def __init__(self) -> None:
        self.statements: list[Any] = []

    async def scalar(self, stmt: Any) -> None:
        self.statements.append(stmt)


async def test_get_by_id_filters_on_the_primary_key():
    session = _Session()
    uid = UserID()

    assert await SAUserRepository(session).get(uid) is None  # type: ignore[arg-type]

    (stmt,) = session.statements
    assert stmt.compile().params["id_1"] == uid.value
