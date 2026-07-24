"""`search_videos` use case.

Mirror of `ListTrendingVideos` but driven by a keyword query instead of
YouTube's `chart=mostPopular`. Same cache-through + enrich + filter + sort +
paginate pipeline. Pure helpers live in `_search_videos_helpers.py`.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Literal

from youtube_trending.application._search_videos_helpers import (
    date_suffix as _date_suffix,
)
from youtube_trending.application._search_videos_helpers import (
    filter_by_channel as _filter_by_channel,
)
from youtube_trending.application._search_videos_helpers import (
    resolve_channel as _resolve_channel,
)
from youtube_trending.application._search_videos_helpers import (
    resolve_language as _resolve_language,
)
from youtube_trending.application._search_videos_helpers import (
    resolve_region as _resolve_region,
)
from youtube_trending.application._search_videos_helpers import (
    resolve_search_channel as _resolve_search_channel,
)
from youtube_trending.application._search_videos_helpers import (
    validate_date_range as _validate_date_range,
)
from youtube_trending.application._video_enrichment import enrich_with_subscribers
from youtube_trending.application._video_filters import VideoFormat, apply_common_filters
from youtube_trending.application.list_trending_videos import (
    _SORTS,
    VideoDuration,
)
from youtube_trending.application.result import TrendingListResult
from youtube_trending.domain.errors import InvalidQueryError
from youtube_trending.domain.models import (
    CachedVideos,
    ChannelId,
    Language,
    Region,
    Video,
)
from youtube_trending.domain.pagination import paginate
from youtube_trending.ports.cache import Cache
from youtube_trending.ports.clock import Clock
from youtube_trending.ports.logger import Logger
from youtube_trending.ports.video_repository import VideoRepository

if TYPE_CHECKING:
    from youtube_trending.application.get_channel_stats import GetChannelStats

# Re-use the trending sort vocabulary — same UI selector drives both endpoints.
SortBy = Literal[
    "views_desc", "published_desc", "views_asc", "published_asc", "outlier_desc"
]

# Map the sort key to YouTube's native `search.list` `order` so the fetched
# page is the right candidate pool: most-viewed and outlier both want the
# highest-view videos. Other sorts keep YouTube's default `relevance` order
# (unchanged behavior), so the default search snapshot is untouched.
_SEARCH_ORDER: dict[str, str] = {
    "views_desc": "viewCount",
    "outlier_desc": "viewCount",
}

# Maximum length of a normalized query. YouTube's own limit is ~100 chars;
# anything longer is truncated before the API call. Truncation is silent
# (no 400) because long queries are not user errors, just data hygiene.
_QUERY_MAX_LEN: int = 100

__all__ = ["SearchVideos", "VideoDuration"]


def normalize_query(raw: str) -> str:
    """Lowercase + strip + collapse internal whitespace + truncate.

    Pure function; exported via the module's `__all__` for testability.
    Empty / whitespace-only input is rejected by `SearchVideos.__call__`
    rather than this helper, so this function can stay total over strings.
    """
    return " ".join(raw.lower().split())[:_QUERY_MAX_LEN]


class SearchVideos:
    """Read-through cached list of search results for a keyword query."""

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
        # Search.list is single-page (no pagination in the adapter); we cap
        # the fetch at one YouTube page. youtube_fetch_pages is read so the
        # signature matches ListTrendingVideos and the composition root can
        # build both use cases uniformly.
        self._max_videos = youtube_fetch_pages * 50
        self._default_language = youtube_language
        # Reused to enrich each result with channel subscriber counts.
        # `None` disables enrichment (the outlier signal is simply absent).
        self._get_channel_stats = get_channel_stats

    async def __call__(
        self,
        query: str,
        region: str | None,
        language: str | None,
        page: int,
        page_size: int,
        sort_by: SortBy = "published_desc",
        in_channel: str | None = None,
        published_after: datetime | None = None,
        published_before: datetime | None = None,
        video_duration: VideoDuration = "any",
        channel_id: str | None = None,
        video_category_id: int | None = None,
        view_count_min: int | None = None,
        view_count_max: int | None = None,
        video_format: VideoFormat = "any",
        subscriber_min: int | None = None,
        subscriber_max: int | None = None,
    ) -> TrendingListResult:
        normalized = self._normalize_query(query)
        region_typed = _resolve_region(region)
        language_typed = _resolve_language(language, self._default_language)
        in_channel_typed = _resolve_channel(in_channel)
        search_channel_typed = _resolve_search_channel(channel_id)
        _validate_date_range(published_after, published_before)
        order = _SEARCH_ORDER.get(sort_by)
        key = self._cache_key(
            normalized,
            region_typed,
            language_typed,
            published_after,
            published_before,
            video_duration,
            search_channel_typed,
            order,
            video_category_id,
        )

        cached = self._cache.get(key)
        if isinstance(cached, CachedVideos) and cached.is_fresh(self._clock.now()):
            self._logger.info(
                "videos.search.cache_hit",
                query=normalized,
                region=region_typed,
                language=language_typed,
                items=len(cached.videos),
            )
            entry = cached
        else:
            entry = await self._fetch_and_store(
                normalized,
                region_typed,
                language_typed,
                published_after,
                published_before,
                video_duration,
                search_channel_typed,
                key,
                order,
                video_category_id,
            )

        enriched: list[Video] = list(entry.videos)
        if self._get_channel_stats is not None:
            enriched = await enrich_with_subscribers(
                entry.videos,
                get_channel_stats=self._get_channel_stats,
                logger=self._logger,
            )
        filtered = _filter_by_channel(tuple(enriched), in_channel_typed)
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
        query: str,
        region: Region | None,
        language: Language,
        published_after: datetime | None,
        published_before: datetime | None,
        video_duration: VideoDuration,
        channel_id: ChannelId | None,
        key: str,
        order: str | None = None,
        video_category_id: int | None = None,
    ) -> CachedVideos:
        self._logger.info(
            "videos.search.cache_miss",
            query=query,
            region=region,
            language=language,
            max_videos=self._max_videos,
            published_after=published_after,
            published_before=published_before,
            video_duration=video_duration,
            channel_id=str(channel_id) if channel_id is not None else None,
            order=order,
            video_category_id=video_category_id,
        )
        duration_param: str | None = None if video_duration == "any" else video_duration
        fetched = await self._repo.fetch_search(
            query=query,
            region=region,
            language=language,
            max_videos=self._max_videos,
            published_after=published_after,
            published_before=published_before,
            video_duration=duration_param,
            channel_id=channel_id,
            order=order,
            video_category_id=video_category_id,
        )
        entry = CachedVideos(
            videos=tuple(fetched),
            fetched_at=self._clock.now(),
            ttl_seconds=self._cache_ttl_seconds,
        )
        self._cache.set(key, entry)
        return entry

    @staticmethod
    def _normalize_query(query: str) -> str:
        """Validate the raw query string; return the cache-ready normalized form.

        Empty / whitespace-only → raise `InvalidQueryError` (400). Over-long
        queries are silently truncated to `_QUERY_MAX_LEN` chars.
        """
        normalized = normalize_query(query)
        if not normalized:
            raise InvalidQueryError(query)
        return normalized

    @staticmethod
    def _cache_key(
        query: str,
        region: Region | None,
        language: Language,
        published_after: datetime | None,
        published_before: datetime | None,
        video_duration: VideoDuration,
        channel_id: ChannelId | None,
        order: str | None = None,
        video_category_id: int | None = None,
    ) -> str:
        """`search:{query}:{region|GLOBAL}:{lang}[:after][:before][:dur][:ch][:order][:cat]`.

        Each native fetch param contributes a suffix only when set, so the
        no-filter call shares a bucket with pre-existing caches. Post-fetch
        filters (view range, format, subscribers) are NOT in the key.
        """
        region_part = region if region is not None else "GLOBAL"
        suffix = _date_suffix(published_after, published_before)
        dur_suffix = "" if video_duration == "any" else f":dur={video_duration}"
        ch_suffix = "" if channel_id is None else f":ch={channel_id}"
        order_suffix = "" if order is None else f":order={order}"
        cat_suffix = "" if video_category_id is None else f":cat={video_category_id}"
        return (
            f"search:{query}:{region_part}:{language}"
            f"{suffix}{dur_suffix}{ch_suffix}{order_suffix}{cat_suffix}"
        )
