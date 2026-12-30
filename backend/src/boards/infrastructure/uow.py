from typing import Self

from boards.application.ports.uow import IBoardUnitOfWork
from boards.domain.repository import (
    IBoardRepository,
    ICardRepository,
    IListRepository,
)
from boards.infrastructure.repository import (
    SABoardRepository,
    SACardRepository,
    SAListRepository,
)
from shared.infrastructure.db.uow import SAUnitOfWork


class SABoardUnitOfWork(SAUnitOfWork, IBoardUnitOfWork):
    _boards: IBoardRepository | None = None
    _lists: IListRepository | None = None
    _cards: ICardRepository | None = None

    async def __aenter__(self) -> Self:
        self._boards = self._lists = self._cards = None
        return await super().__aenter__()

    @property
    def boards(self) -> IBoardRepository:
        if self._boards is None:
            self._boards = SABoardRepository(self.session)
        return self._boards

    @property
    def lists(self) -> IListRepository:
        if self._lists is None:
            self._lists = SAListRepository(self.session)
        return self._lists

    @property
    def cards(self) -> ICardRepository:
        if self._cards is None:
            self._cards = SACardRepository(self.session)
        return self._cards
