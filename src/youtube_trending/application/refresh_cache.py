"""`refresh_cache` use case.

Force-fetches trending videos for a region/language and overwrites the cache
entry. Used by `POST /api/v1/cache/refresh`.
"""

from __future__ import annotations

from youtube_trending.application.result import CacheRefreshResult
from youtube_trending.domain.models import (
    CachedVideos,
    Region,
    parse_language,
    parse_region,
)
from youtube_trending.ports.cache import Cache
from youtube_trending.ports.clock import Clock
from youtube_trending.ports.logger import Logger
from youtube_trending.ports.video_repository import VideoRepository


class RefreshCache:
    """Invalidate and re-fetch the trending cache for a region/language."""

    def __init__(
        self,
        *,
        repo: VideoRepository,
        cache: Cache,
        clock: Clock,
        logger: Logger,
        cache_ttl_seconds: int,
        youtube_fetch_pages: int,
        youtube_language: str,
    ) -> None:
        self._repo = repo
        self._cache = cache
        self._clock = clock
        self._logger = logger
        self._cache_ttl_seconds = cache_ttl_seconds
        self._max_videos = youtube_fetch_pages * 50
        self._default_language = youtube_language

    async def __call__(
        self,
        region: str | None,
        language: str | None,
    ) -> CacheRefreshResult:
        region_typed: Region | None = (
            None if not region else parse_region(region)
        )
        language_typed = (
            parse_language(language) if language else parse_language(self._default_language)
        )

        self._logger.info(
            "cache.refresh.start",
            region=region_typed,
            language=language_typed,
            max_videos=self._max_videos,
        )

        fetched = await self._repo.fetch_trending(
            region=region_typed,
            language=language_typed,
            max_videos=self._max_videos,
        )
        fetched_at = self._clock.now()
        # Match the list use case's cache key scheme so both share the same bucket.
        region_part = region_typed if region_typed is not None else "GLOBAL"
        self._cache.set(
            f"trending:{region_part}:{language_typed}",
            CachedVideos(
                videos=tuple(fetched),
                fetched_at=fetched_at,
                ttl_seconds=self._cache_ttl_seconds,
            ),
        )

        self._logger.info(
            "cache.refresh.done",
            region=region_typed,
            language=language_typed,
            items=len(fetched),
        )

        return CacheRefreshResult(
            items_refreshed=len(fetched),
            fetched_at=fetched_at,
            region=region_typed,
            language=language_typed,
        )


__all__ = ["RefreshCache"]
