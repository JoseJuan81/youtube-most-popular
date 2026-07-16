"""Unit tests for domain/pagination.py.

Covers page_count, paginate (including InvalidPageError branches),
and normalize_page.
"""

from __future__ import annotations

import pytest

from youtube_trending.domain.errors import InvalidPageError
from youtube_trending.domain.pagination import (
    DEFAULT_PAGE_SIZE_MAX,
    normalize_page,
    page_count,
    paginate,
)

# ── page_count ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "items,size,expected",
    [
        (0, 25, 0),
        (1, 25, 1),
        (24, 25, 1),
        (25, 25, 1),
        (26, 25, 2),
        (100, 25, 4),
        (101, 25, 5),
        (10, 3, 4),
        (9, 3, 3),
    ],
)
def test_page_count(items: int, size: int, expected: int) -> None:
    assert page_count(items, size) == expected


def test_page_count_zero_size_returns_zero() -> None:
    # Defensive: even if size is 0, do not raise
    assert page_count(100, 0) == 0


def test_page_count_negative_items_returns_zero() -> None:
    assert page_count(-1, 25) == 0


# ── paginate — happy paths ─────────────────────────────────────────────────


def test_paginate_first_page() -> None:
    items = list(range(1, 11))  # [1..10]
    assert paginate(items, page=1, page_size=3) == [1, 2, 3]


def test_paginate_middle_page() -> None:
    items = list(range(1, 11))
    assert paginate(items, page=2, page_size=3) == [4, 5, 6]


def test_paginate_last_partial_page() -> None:
    items = list(range(1, 11))
    assert paginate(items, page=4, page_size=3) == [10]


def test_paginate_page_past_end_returns_empty() -> None:
    items = list(range(1, 11))
    assert paginate(items, page=5, page_size=3) == []


def test_paginate_empty_items() -> None:
    assert paginate([], page=1, page_size=10) == []


def test_paginate_full_page_at_boundary() -> None:
    items = list(range(1, 7))  # 6 items
    assert paginate(items, page=2, page_size=3) == [4, 5, 6]


# ── paginate — InvalidPageError branches ──────────────────────────────────


@pytest.mark.parametrize("page", [0, -1, -100])
def test_paginate_page_lt_1_raises(page: int) -> None:
    with pytest.raises(InvalidPageError) as exc_info:
        paginate([1, 2, 3], page=page, page_size=10)
    assert exc_info.value.details["page"] == page


@pytest.mark.parametrize("size", [0, -1, -10])
def test_paginate_size_lt_1_raises(size: int) -> None:
    with pytest.raises(InvalidPageError) as exc_info:
        paginate([1, 2, 3], page=1, page_size=size)
    assert exc_info.value.details["page_size"] == size


def test_paginate_size_gt_max_raises() -> None:
    with pytest.raises(InvalidPageError) as exc_info:
        paginate([1, 2, 3], page=1, page_size=DEFAULT_PAGE_SIZE_MAX + 1)
    assert exc_info.value.details["page_size_max"] == DEFAULT_PAGE_SIZE_MAX


def test_paginate_custom_max() -> None:
    with pytest.raises(InvalidPageError):
        paginate([1, 2], page=1, page_size=5, page_size_max=4)


def test_paginate_at_max_size_succeeds() -> None:
    assert paginate([1, 2, 3], page=1, page_size=DEFAULT_PAGE_SIZE_MAX) == [1, 2, 3]


# ── normalize_page ─────────────────────────────────────────────────────────


def test_normalize_zero_or_negative_returns_default() -> None:
    assert normalize_page(0, 100, 25) == 1
    assert normalize_page(-5, 100, 25) == 1
    assert normalize_page(0, 100, 25, default=3) == 3


def test_normalize_past_end_returns_last_page() -> None:
    assert normalize_page(999, 100, 25) == 4  # 100 items / 25 per page = 4 pages


def test_normalize_empty_returns_one() -> None:
    assert normalize_page(5, 0, 25) == 1


def test_normalize_within_range_passes_through() -> None:
    assert normalize_page(2, 100, 25) == 2


def test_normalize_exact_last_page() -> None:
    assert normalize_page(4, 100, 25) == 4
