"""Pure pagination helpers.

These functions are total: any input returns a sensible value (or raises a
`DomainError` for clearly invalid input). They are the single source of truth
for slicing, used by the application layer and the API layer alike.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, TypeVar

from youtube_trending.domain.errors import InvalidPageError

if TYPE_CHECKING:
    from collections.abc import Sequence

T = TypeVar("T")

DEFAULT_PAGE_SIZE_MAX: int = 50


def page_count(total_items: int, page_size: int) -> int:
    """Return the number of pages required to cover `total_items` at `page_size`.

    - If `total_items` is 0, returns 0.
    - If `page_size` is 0, returns 0 (caller should validate, but be defensive).
    - Otherwise: `ceil(total_items / page_size)`.
    """
    if total_items <= 0 or page_size <= 0:
        return 0
    return (total_items + page_size - 1) // page_size


def paginate[T](
    items: Sequence[T],
    page: int,
    page_size: int,
    *,
    page_size_max: int = DEFAULT_PAGE_SIZE_MAX,
) -> list[T]:
    """Return the slice of `items` corresponding to the given page.

    - `page` is 1-based. The first page is 1.
    - `page_size` is the number of items per page.
    - Returns an empty list when `page` is past the last page (caller decides
      whether to treat that as 404 or empty).
    - Raises `InvalidPageError` if `page < 1` or `page_size` is not in
      `[1, page_size_max]`.

    Examples
    --------
    >>> paginate([1, 2, 3, 4, 5], page=1, page_size=2)
    [1, 2]
    >>> paginate([1, 2, 3, 4, 5], page=3, page_size=2)
    [5]
    >>> paginate([1, 2, 3, 4, 5], page=4, page_size=2)
    []
    """
    if page < 1 or page_size < 1 or page_size > page_size_max:
        raise InvalidPageError(page=page, page_size=page_size, page_size_max=page_size_max)

    start = (page - 1) * page_size
    if start >= len(items):
        return []
    end = start + page_size
    return list(items[start:end])


def normalize_page(
    requested_page: int,
    total_items: int,
    page_size: int,
    *,
    default: int = 1,
) -> int:
    """Clamp a requested page to the valid range.

    - If `requested_page` is < 1, returns `default`.
    - If `requested_page` is past the last page, returns the last page.
    - If `total_items` is 0, returns 1 (so the UI can still render the empty state).
    """
    if requested_page < 1:
        return default
    last_page = page_count(total_items, page_size)
    if last_page == 0:
        return 1
    return min(requested_page, last_page)


__all__ = [
    "DEFAULT_PAGE_SIZE_MAX",
    "normalize_page",
    "page_count",
    "paginate",
]
