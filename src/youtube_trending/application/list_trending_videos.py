"""`list_trending_videos` use case.

Orchestrates the domain rules:
- Validate region/language.
- Cache hit (fresh) → return cached snapshot.
- Cache miss (or stale) → fetch from the `VideoRepository`, store, return.
- Sort + paginate according to the caller-supplied `sort_by` key.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Literal

from youtube_trending.application._search_videos_helpers import (
    validate_date_range as _validate_date_range,
)
from youtube_trending.application._video_enrichment import enrich_with_subscribers
from youtube_trending.application._video_filters import VideoFormat, apply_common_filters
from youtube_trending.application.result import TrendingListResult
from youtube_trending.domain.models import (
    CachedVideos,
    ChannelId,
    Language,
    Region,
    Video,
    parse_channel_id,
    parse_language,
    parse_region,
)
from youtube_trending.domain.pagination import paginate
from youtube_trending.domain.sorting import (
    sort_by_outlier_desc,
    sort_by_published_desc,
    sort_by_views_desc,
)
from youtube_trending.ports.cache import Cache
from youtube_trending.ports.clock import Clock
from youtube_trending.ports.logger import Logger
from youtube_trending.ports.video_repository import VideoRepository

if TYPE_CHECKING:
    from youtube_trending.application.get_channel_stats import GetChannelStats

# Sort keys accepted by the API. `outlier_desc` orders by views-per-subscriber
# (the replicability signal); the `_asc` keys are reserved for future
# "oldest first" views without changing the wire contract.
SortBy = Literal[
    "views_desc", "published_desc", "views_asc", "published_asc", "outlier_desc"
]
VideoDuration = Literal["any", "short", "medium", "long"]

_SHORT_MAX_SECONDS = 240
_MEDIUM_MAX_SECONDS = 1200

_SORTS = {
    "views_desc": sort_by_views_desc,
    "published_desc": sort_by_published_desc,
    "outlier_desc": sort_by_outlier_desc,
}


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
        youtube_language: str,
        get_channel_stats: GetChannelStats | None = None,
    ) -> None:
        self._repo = repo
        self._cache = cache
        self._clock = clock
        self._logger = logger
        self._cache_ttl_seconds = cache_ttl_seconds
        # Max videos the YouTube adapter will fetch per region/language.
        self._max_videos = youtube_fetch_pages * 50
        self._default_language = youtube_language
        # Reused to enrich each result with channel subscriber counts.
        # `None` disables enrichment (the outlier signal is simply absent).
        self._get_channel_stats = get_channel_stats

    async def __call__(
        self,
        region: str | None,
        language: str | None,
        page: int,
        page_size: int,
        sort_by: SortBy = "published_desc",
        channel_id: str | None = None,
        video_duration: VideoDuration = "any",
        published_after: datetime | None = None,
        published_before: datetime | None = None,
        video_category_id: int | None = None,
        view_count_min: int | None = None,
        view_count_max: int | None = None,
        video_format: VideoFormat = "any",
        subscriber_min: int | None = None,
        subscriber_max: int | None = None,
    ) -> TrendingListResult:
        region_typed = self._resolve_region(region)
        language_typed = self._resolve_language(language)
        channel_typed = self._resolve_channel(channel_id)
        _validate_date_range(published_after, published_before)
        key = self._cache_key(
            region_typed,
            language_typed,
            video_duration,
            published_after,
            published_before,
            video_category_id,
        )

        cached = self._cache.get(key)
        if isinstance(cached, CachedVideos) and cached.is_fresh(self._clock.now()):
            self._logger.info(
                "videos.cache_hit",
                region=region_typed,
                language=language_typed,
                items=len(cached.videos),
            )
            entry = cached
        else:
            entry = await self._fetch_and_store(
                region_typed, language_typed, key, video_category_id
            )

        # Enrich with channel subscriber counts (outlier signal), then apply
        # every filter BEFORE pagination so `total`/`total_pages` reflect the
        # filtered universe. Post-fetch filters are NOT part of the cache key —
        # they slice the shared region/language snapshot cheaply.
        enriched: list[Video] = list(entry.videos)
        if self._get_channel_stats is not None:
            enriched = await enrich_with_subscribers(
                entry.videos,
                get_channel_stats=self._get_channel_stats,
                logger=self._logger,
            )
        filtered = self._filter_by_channel(enriched, channel_typed)
        filtered = self._filter_by_duration(filtered, video_duration)
        filtered = self._filter_by_date(filtered, published_after, published_before)
        filtered = apply_common_filters(
            filtered,
            view_count_min=view_count_min,
            view_count_max=view_count_max,
            video_format=video_format,
            subscriber_min=subscriber_min,
            subscriber_max=subscriber_max,
        )
        sort_fn = _SORTS[sort_by]
        sorted_videos = sort_fn(filtered)
        sliced = paginate(sorted_videos, page=page, page_size=page_size)

        return TrendingListResult(
            videos=tuple(sliced),
            total=len(sorted_videos),
            region=region_typed,
            language=language_typed,
            fetched_at=entry.fetched_at,
            cache_ttl_seconds=self._cache_ttl_seconds,
        )

    # ── helpers ─────────────────────────────────────────────────────────────

    async def _fetch_and_store(
        self,
        region: Region | None,
        language: Language,
        key: str,
        video_category_id: int | None = None,
    ) -> CachedVideos:
        self._logger.info(
            "videos.cache_miss",
            region=region,
            language=language,
            max_videos=self._max_videos,
            video_category_id=video_category_id,
        )
        fetched = await self._repo.fetch_trending(
            region=region,
            language=language,
            max_videos=self._max_videos,
            video_category_id=video_category_id,
        )
        entry = CachedVideos(
            videos=tuple(fetched),
            fetched_at=self._clock.now(),
            ttl_seconds=self._cache_ttl_seconds,
        )
        self._cache.set(key, entry)
        return entry

    def _resolve_region(self, region: str | None) -> Region | None:
        """Resolve the caller's region string.

        - `None` or empty string → `None` (ask the source for global trending).
        - Valid ISO 3166-1 alpha-2 → parsed `Region`.
        - Anything else → `parse_region` raises `InvalidRegionError`.

        No fallback to `_default_region`: the caller's intent ("no region" vs
        "specific region") is preserved end-to-end.
        """
        if not region:
            return None
        return parse_region(region)

    def _resolve_language(self, language: str | None) -> Language:
        return parse_language(language) if language else parse_language(self._default_language)

    @staticmethod
    def _resolve_channel(channel_id: str | None) -> ChannelId | None:
        """Resolve the caller's channel id string.

        - `None` or empty → `None` (no filter applied).
        - Valid 24-char id starting with `UC` → parsed `ChannelId`.
        - Anything else → `parse_channel_id` raises `InvalidChannelError`.
        """
        if not channel_id:
            return None
        return parse_channel_id(channel_id)

    @staticmethod
    def _filter_by_channel(
        videos: list[Video],
        channel_id: ChannelId | None,
    ) -> list[Video]:
        if channel_id is None:
            return list(videos)
        return [v for v in videos if v.channel_id == channel_id]

    @staticmethod
    def _filter_by_language(
        videos: tuple[Video, ...],
        language: Language,
    ) -> list[Video]:
        """Drop videos whose `defaultAudioLanguage` clearly contradicts the
        requested language.

        YouTube's `videos.list?chart=mostPopular` does NOT honour
        `relevanceLanguage`, so the trending snapshot is effectively
        language-agnostic. To honour the language filter anyway, we drop
        videos whose `snippet.defaultAudioLanguage` is set and does NOT
        start with the requested BCP-47 prefix (so `es` matches `es`,
        `es-419`, `es-MX`, etc.). Videos with no `defaultAudioLanguage`
        are kept — uploader metadata is optional and we don't want to
        penalise older videos that lack the field.

        Trade-off: this is a "soft" filter. A region/language combination
        with very few tagged videos in the requested language will return a
        smaller set (possibly empty), which is the correct behaviour: an
        empty state is more honest than English videos labelled as Chinese.
        """
        prefix = str(language).lower()

        def matches(video: Video) -> bool:
            tag = video.default_audio_language
            if tag is None:
                return True
            return tag.lower().startswith(prefix)

        return [video for video in videos if matches(video)]

    @staticmethod
    def _filter_by_duration(
        videos: list[Video],
        duration: VideoDuration,
    ) -> list[Video]:
        if duration == "any":
            return videos

        def matches(video: Video) -> bool:
            seconds = video.duration_seconds
            if seconds is None:
                return False
            if duration == "short":
                return seconds < _SHORT_MAX_SECONDS
            if duration == "medium":
                return _SHORT_MAX_SECONDS <= seconds <= _MEDIUM_MAX_SECONDS
            return seconds > _MEDIUM_MAX_SECONDS

        return [video for video in videos if matches(video)]

    @staticmethod
    def _filter_by_date(
        videos: list[Video],
        published_after: datetime | None,
        published_before: datetime | None,
    ) -> list[Video]:
        return [
            video
            for video in videos
            if (published_after is None or video.published_at >= published_after)
            and (published_before is None or video.published_at <= published_before)
        ]

    @staticmethod
    def _cache_key(
        region: Region | None,
        language: Language,
        video_duration: VideoDuration = "any",
        published_after: datetime | None = None,
        published_before: datetime | None = None,
        video_category_id: int | None = None,
    ) -> str:
        # `None` (global) gets the literal sentinel `GLOBAL` so it can never
        # collide with a real ISO 3166-1 code (which is always uppercase letters).
        # `video_category_id` is a native fetch param, so it participates in the
        # key; view/format/subscriber filters are post-fetch and do not.
        region_part = region if region is not None else "GLOBAL"
        base = f"trending:{region_part}:{language}"
        suffixes = [
            *([f"dur={video_duration}"] if video_duration != "any" else []),
            *([f"after={published_after.isoformat()}"] if published_after else []),
            *([f"before={published_before.isoformat()}"] if published_before else []),
            *([f"cat={video_category_id}"] if video_category_id is not None else []),
        ]
        return base if not suffixes else f"{base}:{':'.join(suffixes)}"


__all__ = ["ListTrendingVideos", "VideoDuration"]
