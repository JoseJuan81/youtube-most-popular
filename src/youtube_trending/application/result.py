"""Result types returned by the use cases.

Kept as plain dataclasses (not Pydantic) so the application layer does not
depend on Pydantic. The API layer maps these to Pydantic schemas.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime

    from youtube_trending.domain.models import Video


@dataclass(frozen=True, slots=True)
class TrendingListResult:
    """Result of a list-trending-videos use case."""

    videos: tuple[Video, ...]
    region: str
    language: str
    fetched_at: datetime
    cache_ttl_seconds: int
    source: str = "youtube_data_api_v3"


@dataclass(frozen=True, slots=True)
class CacheRefreshResult:
    """Result of a cache-refresh use case."""

    items_refreshed: int
    fetched_at: datetime
    region: str
    language: str


__all__ = ["CacheRefreshResult", "TrendingListResult"]
