from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from shared.application.commands import Command
from shared.application.queries import Query

_C = TypeVar("_C", bound=Command)
_CR = TypeVar("_CR")
_Q = TypeVar("_Q", bound=Query)
_QR = TypeVar("_QR")


class CommandHandler(ABC, Generic[_C, _CR]):
    @abstractmethod
    async def handle(self, cmd: _C) -> _CR:
        raise NotImplementedError


class QueryHandler(ABC, Generic[_Q, _QR]):
    @abstractmethod
    async def handle(self, query: _Q) -> _QR:
        raise NotImplementedError
