"""`list_trending_videos` use case.

Orchestrates the domain rules:
- Validate region/language.
- Cache hit (fresh) → return cached snapshot.
- Cache miss (or stale) → fetch from the `VideoRepository`, store, return.
- Always sort by `view_count` descending before paginating.
"""

from __future__ import annotations

from youtube_trending.application.result import TrendingListResult
from youtube_trending.domain.models import (
    CachedVideos,
    Language,
    Region,
    parse_language,
    parse_region,
)
from youtube_trending.domain.pagination import paginate
from youtube_trending.domain.sorting import sort_by_views_desc
from youtube_trending.ports.cache import Cache
from youtube_trending.ports.clock import Clock
from youtube_trending.ports.logger import Logger
from youtube_trending.ports.video_repository import VideoRepository


class ListTrendingVideos:
    """Read-through cached list of trending videos, sorted by view_count desc."""

    def __init__(
        self,
        *,
        repo: VideoRepository,
        cache: Cache,
        clock: Clock,
        logger: Logger,
        cache_ttl_seconds: int,
        youtube_fetch_pages: int,
        youtube_region: str,
        youtube_language: str,
    ) -> None:
        self._repo = repo
        self._cache = cache
        self._clock = clock
        self._logger = logger
        self._cache_ttl_seconds = cache_ttl_seconds
        # Max videos the YouTube adapter will fetch per region/language.
        self._max_videos = youtube_fetch_pages * 50
        self._default_region = youtube_region
        self._default_language = youtube_language

    async def __call__(
        self,
        region: str | None,
        language: str | None,
        page: int,
        page_size: int,
    ) -> TrendingListResult:
        region_typed = self._resolve_region(region)
        language_typed = self._resolve_language(language)
        key = self._cache_key(region_typed, language_typed)

        cached = self._cache.get(key)
        if cached is not None and cached.is_fresh(self._clock.now()):
            self._logger.info(
                "videos.cache_hit",
                region=region_typed,
                language=language_typed,
                items=len(cached.videos),
            )
            entry = cached
        else:
            entry = await self._fetch_and_store(region_typed, language_typed, key)

        sorted_videos = sort_by_views_desc(entry.videos)
        sliced = paginate(sorted_videos, page=page, page_size=page_size)

        return TrendingListResult(
            videos=tuple(sliced),
            region=region_typed,
            language=language_typed,
            fetched_at=entry.fetched_at,
            cache_ttl_seconds=self._cache_ttl_seconds,
        )

    # ── helpers ─────────────────────────────────────────────────────────────

    async def _fetch_and_store(
        self,
        region: Region,
        language: Language,
        key: str,
    ) -> CachedVideos:
        self._logger.info(
            "videos.cache_miss",
            region=region,
            language=language,
            max_videos=self._max_videos,
        )
        fetched = await self._repo.fetch_trending(
            region=region,
            language=language,
            max_videos=self._max_videos,
        )
        entry = CachedVideos(
            videos=tuple(fetched),
            fetched_at=self._clock.now(),
            ttl_seconds=self._cache_ttl_seconds,
        )
        self._cache.set(key, entry)
        return entry

    def _resolve_region(self, region: str | None) -> Region:
        return parse_region(region) if region else parse_region(self._default_region)

    def _resolve_language(self, language: str | None) -> Language:
        return parse_language(language) if language else parse_language(self._default_language)

    @staticmethod
    def _cache_key(region: Region, language: Language) -> str:
        return f"trending:{region}:{language}"


__all__ = ["ListTrendingVideos"]
