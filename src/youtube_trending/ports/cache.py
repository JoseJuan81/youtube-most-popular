"""Cache port.

A simple in-memory or remote key-value store for `CachedVideos` entries.
The cache itself is intentionally dumb about freshness — it stores and
retrieves whatever the application puts in. Freshness is decided by the
application via `CachedVideos.is_fresh()`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from youtube_trending.domain.models import CachedVideos


class Cache(Protocol):
    """Key-value store for cached video snapshots.

    The cache stores `CachedVideos` (which already carry their own
    `fetched_at` and `ttl_seconds` metadata). The cache itself does not
    enforce TTL on `get` — it just returns whatever was stored, or None
    if the key is missing. The application is responsible for calling
    `CachedVideos.is_fresh()` to decide whether the entry is usable.
    """

    def get(self, key: str) -> CachedVideos | None:
        """Return the entry for `key`, or None if absent."""
        ...

    def set(self, key: str, value: CachedVideos) -> None:
        """Store `value` under `key`, overwriting any existing entry."""
        ...

    def invalidate(self, key: str) -> None:
        """Remove the entry for `key` if present. No-op if absent."""
        ...

    def clear(self) -> None:
        """Remove all entries."""
        ...


__all__ = ["Cache"]
