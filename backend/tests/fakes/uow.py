"""In-memory units of work and repositories.

Mirrors the transactional contract of ``SAUnitOfWork`` without a database:

* entering the context is counted (``entered``);
* ``commit``/``flush``/``rollback`` are counted, not executed;
* leaving the context with an exception triggers a ``rollback`` (matching
  ``SAUnitOfWork.__aexit__``).

Seed data through the repositories' public ``seed`` helper — never touch ``._rows``.
"""

from collections.abc import Iterable, Sequence
from types import TracebackType
from typing import Self

from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.entities import Board, BoardList, Card
from boards.domain.ids import BoardID, CardID, ListID
from boards.domain.repository import (
    IBoardRepository,
    ICardRepository,
    IListRepository,
)
from shared.application.ports.uow import IUnitOfWork
from users.application.ports.uow import IUserUnitOfWork
from users.domain.entities import User
from users.domain.enums import OAuthProvider
from users.domain.ids import UserID
from users.domain.repository import IUserRepository
from users.domain.value_objects import Email


class _FakeRepository[TEntity: (User, Board, BoardList, Card), TID]:
    def __init__(self) -> None:
        self._rows: dict[TID, TEntity] = {}

    def seed(self, *entities: TEntity) -> None:
        for entity in entities:
            self._rows[entity.id] = entity

    async def get(self, id: TID) -> TEntity | None:
        return self._rows.get(id)

    async def add(self, entity: TEntity) -> None:
        self._rows[entity.id] = entity

    async def update(self, entity: TEntity) -> TEntity:
        self._rows[entity.id] = entity
        return entity

    async def delete(self, entity: TEntity) -> None:
        self._rows.pop(entity.id, None)


class FakeUserRepository(_FakeRepository[User, UserID], IUserRepository):
    async def get_by_email(self, email: Email) -> User | None:
        return next((u for u in self._rows.values() if u.email == email), None)

    async def get_by_username(self, username: str) -> User | None:
        return next((u for u in self._rows.values() if u.username == username), None)

    async def get_by_login(self, login: str) -> User | None:
        by_email = (u for u in self._rows.values() if u.email.value == login.lower())
        return next(by_email, None) or await self.get_by_username(login)

    async def get_by_oauth(
        self, provider: OAuthProvider, account_id: str
    ) -> User | None:
        return next(
            (
                u
                for u in self._rows.values()
                if any(a.matches(provider, account_id) for a in u.oauth_accounts)
            ),
            None,
        )

    async def list_by_ids(self, ids: Iterable[UserID]) -> list[User]:
        return [self._rows[id] for id in ids if id in self._rows]

    async def search(self, text: str, *, exclude: UserID, limit: int) -> list[User]:
        found = [
            u
            for u in self._rows.values()
            if u.id != exclude and (text in u.email.value or text in u.username)
        ]
        return found[:limit]


class FakeBoardRepository(_FakeRepository[Board, BoardID], IBoardRepository):
    async def get_public(self, public_hash: str) -> Board | None:
        return next(
            (
                b
                for b in self._rows.values()
                if b.is_public and b.public_hash == public_hash
            ),
            None,
        )

    async def list_owned(self, user_id: UserID) -> list[Board]:
        return [b for b in self._rows.values() if b.owner_id == user_id]

    async def list_joined(self, user_id: UserID) -> list[Board]:
        return [b for b in self._rows.values() if user_id in b.member_ids]


class FakeListRepository(_FakeRepository[BoardList, ListID], IListRepository):
    async def list_by_board(self, board_id: BoardID) -> list[BoardList]:
        rows = [item for item in self._rows.values() if item.board_id == board_id]
        return sorted(rows, key=lambda item: item.position)

    async def save_positions(self, lists: Sequence[BoardList]) -> None:
        self.seed(*lists)


class FakeCardRepository(_FakeRepository[Card, CardID], ICardRepository):
    def __init__(self, lists: FakeListRepository) -> None:
        super().__init__()
        self._lists = lists

    async def list_by_board(self, board_id: BoardID) -> list[Card]:
        return [
            card
            for item in await self._lists.list_by_board(board_id)
            for card in await self.list_by_list(item.id)
        ]

    async def list_by_list(self, list_id: ListID) -> list[Card]:
        rows = [card for card in self._rows.values() if card.list_id == list_id]
        return sorted(rows, key=lambda card: card.position)

    async def save_positions(self, cards: Sequence[Card]) -> None:
        self.seed(*cards)


class _FakeTransaction(IUnitOfWork):
    def __init__(self) -> None:
        self.entered = 0
        self.commits = 0
        self.flushes = 0
        self.rollbacks = 0

    async def __aenter__(self) -> Self:
        self.entered += 1
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            await self.rollback()

    async def commit(self) -> None:
        self.commits += 1

    async def flush(self) -> None:
        self.flushes += 1

    async def rollback(self) -> None:
        self.rollbacks += 1


class FakeUnitOfWork(_FakeTransaction, IUserUnitOfWork):
    def __init__(self) -> None:
        super().__init__()
        self._users = FakeUserRepository()

    @property
    def users(self) -> FakeUserRepository:
        return self._users


class FakeBoardUnitOfWork(_FakeTransaction, IBoardUnitOfWork):
    def __init__(self) -> None:
        super().__init__()
        self._boards = FakeBoardRepository()
        self._lists = FakeListRepository()
        self._cards = FakeCardRepository(self._lists)

    @property
    def boards(self) -> FakeBoardRepository:
        return self._boards

    @property
    def lists(self) -> FakeListRepository:
        return self._lists

    @property
    def cards(self) -> FakeCardRepository:
        return self._cards
