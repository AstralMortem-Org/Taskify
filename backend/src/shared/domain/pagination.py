from dataclasses import dataclass
from typing import Generic, TypeVar

from shared.domain.exceptions import InvalidPageParam

PAGINATION_DEFAULT_PAGE = 1
PAGINATION_DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


@dataclass(slots=True, frozen=True)
class PageParams:
    page: int = PAGINATION_DEFAULT_PAGE
    page_size: int = PAGINATION_DEFAULT_PAGE_SIZE

    def __post_init__(self):
        if self.page < 1:
            raise InvalidPageParam({"page": self.page})
        if self.page_size < 1:
            raise InvalidPageParam({"page_size": self.page_size})

    @property
    def limit(self) -> int:
        return self.page_size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


_T = TypeVar("_T")


@dataclass(slots=True, frozen=True)
class Page(Generic[_T]):
    items: list[_T]
    total: int
    page: int
    page_size: int

    @classmethod
    def create(cls, items: list[_T], total: int, params: PageParams) -> Page[_T]:
        return cls(
            items=items, total=total, page=params.page, page_size=params.page_size
        )

    @property
    def pages(self) -> int:
        if self.page_size <= 0:
            return 0
        return (self.total + self.page_size - 1) // self.page_size
