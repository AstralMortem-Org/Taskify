from collections.abc import Sequence
from typing import Protocol

from boards.domain.entities import Board, BoardList, Card
from boards.domain.ids import BoardID, CardID, ListID
from shared.domain.repository import IRepository
from users.domain.ids import UserID


class IBoardRepository(IRepository[Board, BoardID], Protocol):
    async def get_public(self, public_hash: str) -> Board | None: ...
    async def list_owned(self, user_id: UserID) -> list[Board]: ...
    async def list_joined(self, user_id: UserID) -> list[Board]: ...


class IListRepository(IRepository[BoardList, ListID], Protocol):
    """Lists come back ordered by position."""

    async def list_by_board(self, board_id: BoardID) -> list[BoardList]: ...
    async def save_positions(self, lists: Sequence[BoardList]) -> None: ...


class ICardRepository(IRepository[Card, CardID], Protocol):
    """Cards come back ordered by position."""

    async def list_by_board(self, board_id: BoardID) -> list[Card]: ...
    async def list_by_list(self, list_id: ListID) -> list[Card]: ...
    async def save_positions(self, cards: Sequence[Card]) -> None:
        """Persists both the position and the list of every card."""
        ...
