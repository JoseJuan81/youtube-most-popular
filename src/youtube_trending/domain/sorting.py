"""Pure sort helpers.

All functions are total: they accept any input and return a sensible value.
No side effects, no I/O, no allocation beyond the returned list.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from youtube_trending.domain.models import Video


def sort_by_views_desc(videos: Sequence[Video]) -> list[Video]:
    """Return a new list of videos sorted by `view_count` descending.

    - Stable: videos with the same `view_count` preserve their relative order.
    - Pure: does not mutate the input sequence.
    - Empty input returns an empty list.
    - Single-element input returns a one-element list.
    """
    return sorted(videos, key=lambda v: v.view_count, reverse=True)


def sort_by_views_asc(videos: Sequence[Video]) -> list[Video]:
    """Return a new list sorted by `view_count` ascending.

    Provided for completeness (the UI currently only shows descending, but
    tests and future "trending up" views may need ascending).
    """
    return sorted(videos, key=lambda v: v.view_count)


__all__ = ["sort_by_views_asc", "sort_by_views_desc"]
