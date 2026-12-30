from typing import Protocol

from boards.domain.repository import (
    IBoardRepository,
    ICardRepository,
    IListRepository,
)
from shared.application.ports.uow import IUnitOfWork


class IBoardUnitOfWork(IUnitOfWork, Protocol):
    @property
    def boards(self) -> IBoardRepository: ...
    @property
    def lists(self) -> IListRepository: ...
    @property
    def cards(self) -> ICardRepository: ...
