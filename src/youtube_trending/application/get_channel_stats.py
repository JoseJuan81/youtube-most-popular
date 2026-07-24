"""`get_channel_stats` use case.

Read-through cached batch of `ChannelStats` for a set of channel ids.

The cache key is built from the sorted id set (not the request order)
so a caller asking for `[A, B]` and `[B, A]` share a bucket — they want
the same data. The use case then re-sorts the result back into the
caller's requested order so the API can echo back what they asked for.
"""

from __future__ import annotations

from youtube_trending.domain.channel_stats import CachedChannelStats, ChannelStats
from youtube_trending.domain.models import (
    ChannelId,
    parse_channel_id,
)
from youtube_trending.ports.cache import Cache
from youtube_trending.ports.clock import Clock
from youtube_trending.ports.logger import Logger
from youtube_trending.ports.video_repository import VideoRepository

__all__ = ["GetChannelStats"]


class GetChannelStats:
    """Read-through cached batch of `ChannelStats` for channel ids."""

    def __init__(
        self,
        *,
        repo: VideoRepository,
        cache: Cache,
        clock: Clock,
        logger: Logger,
        cache_ttl_seconds: int,
    ) -> None:
        self._repo = repo
        self._cache = cache
        self._clock = clock
        self._logger = logger
        self._cache_ttl_seconds = cache_ttl_seconds

    async def __call__(
        self,
        ids: list[ChannelId],
    ) -> tuple[ChannelStats, ...]:
        """Return one `ChannelStats` per id, in the order requested.

        Empty input → empty output. Channels YouTube doesn't recognise
        are silently dropped (the caller can detect by `len < len(ids)`).
        """
        if not ids:
            return ()

        key = self._cache_key(ids)
        cached = self._cache.get(key)
        if cached is not None and isinstance(cached, CachedChannelStats) and cached.is_fresh(self._clock.now()):
            self._logger.info("channels.stats.cache_hit", n_ids=len(ids))
            entry = cached
        else:
            entry = await self._fetch_and_store(ids, key)

        # Re-order the cached batch by the caller's input order so the
        # response shape mirrors what they asked for.
        by_id = {str(s.id): s for s in entry.stats}
        return tuple(by_id[str(cid)] for cid in ids if str(cid) in by_id)

    async def _fetch_and_store(
        self,
        ids: list[ChannelId],
        key: str,
    ) -> CachedChannelStats:
        self._logger.info("channels.stats.cache_miss", n_ids=len(ids))
        fetched = await self._repo.fetch_channel_stats(ids=ids)
        entry = CachedChannelStats(
            stats=tuple(fetched),
            fetched_at=self._clock.now(),
            ttl_seconds=self._cache_ttl_seconds,
        )
        self._cache.set(key, entry)
        return entry

    @staticmethod
    def _cache_key(ids: list[ChannelId]) -> str:
        """`channel_stats:{csv of sorted ids}`.

        Sorted so `[A, B]` and `[B, A]` share a bucket. The ids are
        already validated by the route, so no defensive escaping is
        needed — channel ids are 24-char alphanumerics.
        """
        joined = ",".join(sorted(str(cid) for cid in ids))
        return f"channel_stats:{joined}"


def parse_channel_ids(raw_ids: list[str]) -> list[ChannelId]:
    """Validate the raw `?ids=a,b,c` form into typed `ChannelId`s.

    Lives at module scope (not on the use case) so the route can call it
    before constructing the use-case argument — a malformed id should
    produce a 400 INVALID_CHANNEL at the boundary, not later.
    """
    return [parse_channel_id(value) for value in raw_ids]
