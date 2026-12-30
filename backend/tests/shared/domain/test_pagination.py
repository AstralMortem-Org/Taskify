import pytest

from shared.domain.exceptions import InvalidPageParam
from shared.domain.pagination import (
    PAGINATION_DEFAULT_PAGE,
    PAGINATION_DEFAULT_PAGE_SIZE,
    Page,
    PageParams,
)


class TestPageParams:
    def test_defaults(self):
        params = PageParams()

        assert params.page == PAGINATION_DEFAULT_PAGE
        assert params.page_size == PAGINATION_DEFAULT_PAGE_SIZE

    def test_limit_is_page_size(self):
        assert PageParams(page=3, page_size=25).limit == 25

    @pytest.mark.parametrize(
        ("page", "page_size", "expected_offset"),
        [
            pytest.param(1, 20, 0, id="first-page"),
            pytest.param(2, 20, 20, id="second-page"),
            pytest.param(5, 10, 40, id="fifth-page"),
        ],
    )
    def test_offset(self, page, page_size, expected_offset):
        assert PageParams(page=page, page_size=page_size).offset == expected_offset

    @pytest.mark.parametrize(
        ("page", "page_size"),
        [
            pytest.param(0, 20, id="page-zero"),
            pytest.param(-1, 20, id="page-negative"),
            pytest.param(1, 0, id="size-zero"),
            pytest.param(1, -5, id="size-negative"),
        ],
    )
    def test_out_of_range_params_raise(self, page, page_size):
        with pytest.raises(InvalidPageParam):
            PageParams(page=page, page_size=page_size)


class TestPage:
    def test_create_copies_pagination_from_params(self):
        params = PageParams(page=2, page_size=10)

        page = Page.create(items=["a", "b"], total=42, params=params)

        assert page.items == ["a", "b"]
        assert page.total == 42
        assert page.page == 2
        assert page.page_size == 10

    @pytest.mark.parametrize(
        ("total", "page_size", "expected_pages"),
        [
            pytest.param(0, 10, 0, id="empty"),
            pytest.param(10, 10, 1, id="exact-fit"),
            pytest.param(11, 10, 2, id="one-over"),
            pytest.param(95, 10, 10, id="partial-last-page"),
        ],
    )
    def test_pages_rounds_up(self, total, page_size, expected_pages):
        page = Page(items=[], total=total, page=1, page_size=page_size)

        assert page.pages == expected_pages

    def test_pages_is_zero_for_non_positive_page_size(self):
        page = Page(items=[], total=10, page=1, page_size=0)

        assert page.pages == 0
