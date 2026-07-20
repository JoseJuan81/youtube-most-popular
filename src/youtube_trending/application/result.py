"""Result types returned by the use cases.

Kept as plain dataclasses (not Pydantic) so the application layer does not
depend on Pydantic. The API layer maps these to Pydantic schemas.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime

    from youtube_trending.domain.models import Channel, Video


@dataclass(frozen=True, slots=True)
class TrendingListResult:
    """Result of a list-trending-videos use case."""

    videos: tuple[Video, ...]
    # Total items in the universe after sorting/filtering but before pagination.
    # Lets the API layer compute `total_pages` without re-deriving the universe.
    total: int
    # `None` means "global" trending (no region filter applied).
    region: str | None
    language: str
    fetched_at: datetime
    cache_ttl_seconds: int
    source: str = "youtube_data_api_v3"


@dataclass(frozen=True, slots=True)
class CacheRefreshResult:
    """Result of a cache-refresh use case."""

    items_refreshed: int
    fetched_at: datetime
    # `None` means global trending (no region filter applied).
    region: str | None
    language: str


@dataclass(frozen=True, slots=True)
class ChannelListResult:
    """Result of a search-channels use case.

    Mirrors `TrendingListResult` but for channels. Carries the search query
    as `query` so the API layer can echo it back in the response metadata.
    """

    channels: tuple[Channel, ...]
    total: int
    region: str | None
    language: str
    fetched_at: datetime
    cache_ttl_seconds: int
    query: str
    source: str = "youtube_data_api_v3"


__all__ = ["CacheRefreshResult", "ChannelListResult", "TrendingListResult"]
