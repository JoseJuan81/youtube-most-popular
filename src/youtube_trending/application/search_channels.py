"""`search_channels` use case.

Mirror of `SearchVideos` but driven by `search.list?type=channel` instead
of `search.list?type=video`. Same cache-through + paginate pipeline; the
cache key is namespaced with the `channels_search:` prefix so it never
collides with the video search buckets.

No `channel_id` filter or `sort_by` are exposed — `search.list?type=channel`
does not accept a `channelId` filter cleanly, and YouTube's default
`order=relevance` is the right default for a topic search.

`topic_id` (e.g. `/m/05zjc` for Gaming) IS exposed: YouTube's
`search.list?type=channel&topicId=...` returns channels tagged with that
macro-category, letting the UI render category-scoped channel lists.
"""

from __future__ import annotations

from youtube_trending.application.result import ChannelListResult
from youtube_trending.application.search_videos import normalize_query
from youtube_trending.domain.models import (
    CachedChannels,
    Language,
    Region,
    parse_language,
    parse_region,
    parse_topic_id,
)
from youtube_trending.domain.pagination import paginate
from youtube_trending.ports.cache import Cache
from youtube_trending.ports.clock import Clock
from youtube_trending.ports.logger import Logger
from youtube_trending.ports.video_repository import VideoRepository

__all__ = ["SearchChannels"]


class SearchChannels:
    """Read-through cached list of channels matching a keyword query."""

    def __init__(
        self,
        *,
        repo: VideoRepository,
        cache: Cache,
        clock: Clock,
        logger: Logger,
        cache_ttl_seconds: int,
        max_results: int,
        youtube_language: str,
    ) -> None:
        self._repo = repo
        self._cache = cache
        self._clock = clock
        self._logger = logger
        self._cache_ttl_seconds = cache_ttl_seconds
        # Cap matches the YouTube `search.list` single-page ceiling of 50.
        self._max_results = max_results
        self._default_language = youtube_language

    async def __call__(
        self,
        query: str,
        region: str | None,
        language: str | None,
        page: int,
        page_size: int,
        topic_id: str | None = None,
    ) -> ChannelListResult:
        normalized = self._normalize_query(query)
        region_typed = _resolve_region(region)
        language_typed = _resolve_language(language, self._default_language)
        topic_typed = _resolve_topic(topic_id)
        # Empty query without a topic means "give me popular channels". We
        # forward an empty `query` to the adapter so it can switch to
        # `order=viewCount`; a topic alone is a meaningful scope on its own.
        is_popular_mode = not normalized and not topic_typed
        key = self._cache_key(normalized, region_typed, language_typed, topic_typed)

        cached = self._cache.get(key)
        if isinstance(cached, CachedChannels) and cached.is_fresh(self._clock.now()):
            self._logger.info(
                "channels.search.cache_hit",
                query=normalized,
                region=region_typed,
                language=language_typed,
                topic_id=topic_typed,
                popular=is_popular_mode,
                items=len(cached.channels),
            )
            entry = cached
        else:
            entry = await self._fetch_and_store(
                normalized, region_typed, language_typed, topic_typed, key
            )

        sorted_channels = list(entry.channels)
        sliced = paginate(sorted_channels, page=page, page_size=page_size)

        return ChannelListResult(
            channels=tuple(sliced),
            total=len(sorted_channels),
            region=region_typed,
            language=language_typed,
            fetched_at=entry.fetched_at,
            cache_ttl_seconds=self._cache_ttl_seconds,
            query=normalized,
        )

    # ── helpers ─────────────────────────────────────────────────────────────

    async def _fetch_and_store(
        self,
        query: str,
        region: Region | None,
        language: Language,
        topic_id: str | None,
        key: str,
    ) -> CachedChannels:
        popular_mode = not query and not topic_id
        self._logger.info(
            "channels.search.cache_miss",
            query=query,
            region=region,
            language=language,
            max_results=self._max_results,
            topic_id=topic_id,
            popular=popular_mode,
        )
        fetched = await self._repo.fetch_channels(
            query=query,
            region=region,
            language=language,
            max_results=self._max_results,
            topic_id=topic_id,
            order="viewCount" if popular_mode else None,
        )
        entry = CachedChannels(
            channels=tuple(fetched),
            fetched_at=self._clock.now(),
            ttl_seconds=self._cache_ttl_seconds,
        )
        self._cache.set(key, entry)
        return entry

    @staticmethod
    def _normalize_query(query: str) -> str:
        """Validate the raw query string; return the cache-ready normalized form.

        An empty/whitespace-only query is allowed because empty `q` with no
        `topic_id` is the "popular channels" path (the adapter switches to
        `order=viewCount`). The route still rejects whitespace-only `q`
        with a 400 `INVALID_QUERY` for callers that explicitly want a
        keyword search.

        Returns ``""`` to signal "no specific query" — the use case treats
        that as popular mode. Otherwise returns the lowercased,
        single-spaced, length-capped form for the cache key.
        """
        return normalize_query(query)

    @staticmethod
    def _cache_key(
        query: str,
        region: Region | None,
        language: Language,
        topic_id: str | None,
    ) -> str:
        """`channels_search:{query}:{region_or_GLOBAL}:{language}[:topic=...]`.

        The `channels_search:` prefix is non-negotiable: it stops the same
        query string in the video and channel namespaces from sharing a
        bucket (each lives in its own slot of the same in-memory cache).
        `topic` appears only when set; missing topics do not participate in
        the key so the no-filter call shares a bucket with pre-existing
        caches.
        """
        region_part = region if region is not None else "GLOBAL"
        topic_suffix = "" if topic_id is None else f":topic={topic_id}"
        return (
            f"channels_search:{query}:{region_part}:{language}{topic_suffix}"
        )


# ── Module-level helpers (mirrors of SearchVideos private helpers) ────────
# Kept as module functions rather than re-importing the originals so this
# use case is self-contained: removing or renaming SearchVideos in the
# future does not silently break SearchChannels.


def _resolve_region(region: str | None) -> Region | None:
    """`None` or empty → `None` (global); valid ISO 3166-1 alpha-2 → typed."""
    if not region:
        return None
    return parse_region(region)


def _resolve_language(language: str | None, default: str) -> Language:
    return parse_language(language) if language else parse_language(default)


def _resolve_topic(topic_id: str | None) -> str | None:
    """Validate the topic id at the use-case boundary; raises `InvalidTopicError`."""
    if not topic_id:
        return None
    return parse_topic_id(topic_id)
