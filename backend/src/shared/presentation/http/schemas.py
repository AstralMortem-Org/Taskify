from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

from shared.domain.pagination import (
    MAX_PAGE_SIZE,
    PAGINATION_DEFAULT_PAGE,
    PAGINATION_DEFAULT_PAGE_SIZE,
    Page,
    PageParams,
)


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid")


_T = TypeVar("_T")


class PageResponse(Schema, Generic[_T]):
    items: list[_T]
    total: int
    page: int
    page_size: int
    pages: int

    @classmethod
    def from_page(cls, page: Page[_T]):
        return cls(
            items=page.items,
            total=page.total,
            page=page.page,
            page_size=page.page_size,
            pages=page.pages,
        )


class PageQueryParams(Schema):
    page: int = Field(default=PAGINATION_DEFAULT_PAGE, ge=1, description="page")
    page_size: int = Field(
        default=PAGINATION_DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
        description="Items per page",
    )

    def to_dto(self) -> PageParams:
        return PageParams(page=self.page, page_size=self.page_size)
