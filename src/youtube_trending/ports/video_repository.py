"""VideoRepository port.

The contract the application uses to fetch videos and channels. Adapters
implement this to talk to specific sources (YouTube Data API v3 today;
maybe a different provider or a local fixture store in tests).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from datetime import datetime

    from youtube_trending.domain.channel_stats import ChannelStats
    from youtube_trending.domain.models import (
        Channel,
        ChannelId,
        Language,
        Region,
        Video,
    )
    from youtube_trending.domain.niche import SearchForScoringResult


class VideoRepository(Protocol):
    """Abstract source of trending videos and search results.

    Implementations MUST return videos in the order the source provides
    (e.g. YouTube's own trending order). Sorting by `view_count` is the
    application layer's job (see `domain.sorting`).
    """

    async def fetch_trending(
        self,
        region: Region | None,
        language: Language,
        max_videos: int,
        *,
        video_category_id: int | None = None,
    ) -> list[Video]:
        """Fetch up to `max_videos` trending videos for the given region/language.

        Parameters
        ----------
        region:
            ISO 3166-1 alpha-2 region code (already validated), or `None`
            to omit region-scoped filtering (i.e. ask for global trending).
        language:
            ISO 639-1 language code (already validated).
        max_videos:
            Upper bound on the number of videos to return. Implementations
            may return fewer if the source has fewer trending items.
        video_category_id:
            Optional YouTube numeric `videoCategoryId` (e.g. 10=Music,
            20=Gaming, 24=Entertainment). `None` means no category filter.
            Distinct from the `/m/...` channel `topicId`.

        Raises
        ------
        YouTubeApiKeyMissingError
            When the underlying source requires an API key and it is not set.
        YouTubeQuotaExceededError
            When the source's daily quota is exhausted.
        YouTubeNetworkError
            When the network call to the source fails.
        YouTubeParseError
            When the response cannot be parsed into `Video` objects.
        """
        ...

    async def fetch_search(
        self,
        query: str,
        region: Region | None,
        language: Language,
        max_videos: int,
        *,
        published_after: datetime | None = None,
        published_before: datetime | None = None,
        video_duration: str | None = None,
        channel_id: ChannelId | None = None,
        order: str | None = None,
        video_category_id: int | None = None,
    ) -> list[Video]:
        """Fetch up to `max_videos` videos matching a keyword search.

        Implementations MUST return parsed `Video` objects with real
        `view_count` values when the source supports them. The YouTube
        implementation issues a follow-up `videos.list?part=statistics`
        call so search results carry real view counts (not `0`), which
        makes `sort_by=views_desc` usable on search results.

        Parameters
        ----------
        query:
            Non-empty, already-normalized search string.
        region:
            ISO 3166-1 alpha-2 region code (already validated), or `None`
            to omit region-scoped filtering (i.e. ask for global search).
        language:
            ISO 639-1 language code (already validated).
        max_videos:
            Upper bound on the number of videos to return.
        published_after:
            Optional lower bound on the video's upload date, UTC. YouTube
            accepts ISO 8601 / RFC 3339. `None` = no lower bound.
        published_before:
            Optional upper bound on the video's upload date, UTC. YouTube
            accepts ISO 8601 / RFC 3339. `None` = no upper bound.
        video_duration:
            Optional YouTube `videoDuration` filter (`"short"`, `"medium"`,
            `"long"`). `None` means no filter — the call passes through to
            YouTube as an omitted parameter. Use cases already validate the
            value against the four-state `Literal`.
        channel_id:
            Optional YouTube channel id (`UC...`) used as the upstream
            `channelId` filter — i.e. "search WITHIN this channel".
            Distinct from any post-fetch channel filter applied by the
            application layer. `None` means no upstream filter.
        order:
            Optional YouTube `search.list` `order` value (e.g. `"viewCount"`
            for most-viewed first). `None` keeps YouTube's default
            (`relevance`). The use case maps `sort_by=views_desc` to
            `"viewCount"` so the fetched page is the most-viewed slice.
        video_category_id:
            Optional YouTube numeric `videoCategoryId`. `None` means no
            category filter.

        Raises
        ------
        YouTubeApiKeyMissingError
            When the underlying source requires an API key and it is not set.
        YouTubeQuotaExceededError
            When the source's daily quota is exhausted.
        YouTubeNetworkError
            When the network call to the source fails.
        YouTubeParseError
            When the response cannot be parsed into `Video` objects.
        """
        ...

    async def fetch_channels(
        self,
        query: str,
        region: Region | None,
        language: Language,
        max_results: int,
        *,
        topic_id: str | None = None,
        order: str | None = None,
    ) -> list[Channel]:
        """Fetch up to `max_results` channels matching a keyword search.

        Implementations MUST return parsed `Channel` objects with
        `subscriber_count` and `video_count` populated (not `None`) when
        the source supports them. The YouTube implementation issues a
        follow-up `channels.list?part=statistics&id=...` call to enrich
        each channel with subscriber + video counts.

        Parameters
        ----------
        query:
            Non-empty, already-normalized search string.
        region:
            ISO 3166-1 alpha-2 region code (already validated), or `None`
            to omit region-scoped filtering.
        language:
            ISO 639-1 language code (already validated).
        max_results:
            Upper bound on the number of channels to return.
        topic_id:
            Optional YouTube `topicId` filter (e.g. `/m/05zjc` for Gaming).
            `None` means no filter. The use case pre-validates shape via
            `parse_topic_id`.

        Raises
        ------
        YouTubeApiKeyMissingError
            When the underlying source requires an API key and it is not set.
        YouTubeQuotaExceededError
            When the source's daily quota is exhausted.
        YouTubeNetworkError
            When the network call to the source fails.
        YouTubeParseError
            When the response cannot be parsed into `Channel` objects.
        """
        ...

    async def fetch_channel_stats(
        self,
        ids: list[ChannelId],
    ) -> list[ChannelStats]:
        """Fetch full statistics for a batch of channel ids.

        Returns one `ChannelStats` per id YouTube recognises, in the same
        order as the input list (when possible — YouTube's `channels.list`
        is not guaranteed to preserve order, so the implementation
        re-sorts by the input ordering on the way back).

        `subscriber_count` is `None` when the channel owner hides the
        subscriber count (`hiddenSubscriberCount=true` in the API).
        `avg_views_per_video` and `views_per_subscriber` are computed by
        the adapter so the application stays free of arithmetic.

        Empty input → empty output (no call to the source).

        Raises
        ------
        YouTubeApiKeyMissingError
            When the underlying source requires an API key and it is not set.
        YouTubeQuotaExceededError
            When the source's daily quota is exhausted.
        YouTubeNetworkError
            When the network call to the source fails.
        YouTubeParseError
            When the response cannot be parsed into `ChannelStats` objects.
        """
        ...

    async def fetch_search_for_scoring(
        self,
        query: str,
        region: Region | None,
        language: Language,
        max_videos: int,
    ) -> SearchForScoringResult:
        """Fetch a search result enriched for the niche-score computation.

        Returns both the videos (with real view counts) AND the raw
        `pageInfo.totalResults` count from YouTube's `search.list`
        response. The latter is the demand-signal proxy for the niche
        score; without it we'd be inferring demand from the page itself
        (which caps at 50), which is too coarse.

        Distinguished from `fetch_search` because the niche-scoring use
        case needs the total-result count, not just the slice.

        Raises
        ------
        YouTubeApiKeyMissingError
            When the underlying source requires an API key and it is not set.
        YouTubeQuotaExceededError
            When the source's daily quota is exhausted.
        YouTubeNetworkError
            When the network call to the source fails.
        YouTubeParseError
            When the response cannot be parsed into `Video` objects.
        """
        ...


__all__ = ["VideoRepository"]
