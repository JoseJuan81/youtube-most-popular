"""Cache port.

A simple in-memory or remote key-value store for cached snapshots. The
cache itself is intentionally dumb about freshness — it stores and
retrieves whatever the application puts in. Freshness is decided by the
application via `CachedVideos.is_fresh()` / `CachedChannels.is_fresh()`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from youtube_trending.domain.channel_stats import CachedChannelStats
    from youtube_trending.domain.models import (
        CachedChannels,
        CachedVideos,
    )
    from youtube_trending.domain.niche import CachedNicheScore

    # The cache stores video / channel / niche snapshots, distinguished by
    # their key prefix (`trending:`, `search:`, `channels_search:`,
    # `channel_stats:`, `niche_score:`).
    CacheValue = (
        CachedVideos | CachedChannels | CachedChannelStats | CachedNicheScore
    )


class Cache(Protocol):
    """Key-value store for cached snapshots.

    Stores `CachedVideos` / `CachedChannels` (which carry their own
    `fetched_at` and `ttl_seconds` metadata). The cache itself does not
    enforce TTL on `get` — it just returns whatever was stored, or None
    if the key is missing. The application is responsible for calling
    `is_fresh()` to decide whether the entry is usable.
    """

    def get(self, key: str) -> CacheValue | None:
        """Return the entry for `key`, or None if absent."""
        ...

    def set(self, key: str, value: CacheValue) -> None:
        """Store `value` under `key`, overwriting any existing entry."""
        ...

    def invalidate(self, key: str) -> None:
        """Remove the entry for `key` if present. No-op if absent."""
        ...

    def clear(self) -> None:
        """Remove all entries."""
        ...


__all__ = ["Cache"]
