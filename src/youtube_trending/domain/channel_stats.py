"""Channel-statistics domain types (Feature 1).

Pure value objects for a channel's full statistics plus its cache entry.
Split out of `models.py` to keep that module under the 300 LOC cap, the
same way `niche.py` was carved out. Only depends on `ChannelId` from the
base models, imported under `TYPE_CHECKING` to avoid a runtime cycle.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from youtube_trending.domain.models import ChannelId


@dataclass(frozen=True, slots=True)
class ChannelStats:
    """Full statistics for a single channel.

    Combines `snippet` (title, thumbnail, country) + `statistics`
    (subscriber / video / view counts) from YouTube's `channels.list`,
    plus two engagement ratios the niche-discovery UI surfaces.

    `subscriber_count` is `None` when the channel hides it. Other counts
    come from the API as strings and are coerced to `int`; the parser
    drops items with unparseable values, so the non-Optional fields are
    guaranteed populated in practice.
    """

    id: ChannelId
    title: str
    custom_url: str | None
    thumbnail_url: str
    subscriber_count: int | None
    video_count: int
    view_count: int
    hidden_subscriber_count: bool
    created_at: datetime
    country: str | None
    # view_count / max(video_count, 1); `None` when video_count == 0.
    avg_views_per_video: float | None
    # view_count / max(subscriber_count, 1); `None` when subs hidden.
    views_per_subscriber: float | None


@dataclass(frozen=True, slots=True)
class CachedChannelStats:
    """Cache entry for a batch of `ChannelStats` keyed by sorted id set."""

    stats: tuple[ChannelStats, ...]
    fetched_at: datetime
    ttl_seconds: int

    def is_fresh(self, now: datetime | None = None) -> bool:
        reference = now if now is not None else datetime.now(tz=UTC)
        elapsed = (reference - self.fetched_at).total_seconds()
        return elapsed < self.ttl_seconds


__all__ = ["CachedChannelStats", "ChannelStats"]
