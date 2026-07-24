"""Pure post-fetch video filters shared by the trending and search use cases.

None of these hit the network or the cache: they slice an in-memory
snapshot of `Video`s. Kept in one module (DRY) so `ListTrendingVideos`
and `SearchVideos` apply identical rules and both stay under the LOC cap.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from collections.abc import Sequence

    from youtube_trending.domain.models import Video

VideoFormat = Literal["any", "shorts", "long_form"]

# Max duration (seconds) a video can have to count as a "Short". YouTube's
# native `videoDuration=short` bucket is <4min and does not isolate Shorts,
# so we filter post-fetch on the parsed duration instead.
DEFAULT_SHORTS_MAX_SECONDS = 60

# Threshold (views per subscriber) at/above which a video is flagged as an
# "outlier": it far outperformed its channel's audience, i.e. a replicable
# format worth studying. Surfaced as a badge by the API/UI.
OUTLIER_VIEWS_PER_SUBSCRIBER = 5.0


def filter_by_view_range(
    videos: Sequence[Video],
    min_views: int | None,
    max_views: int | None,
) -> list[Video]:
    """Keep videos whose `view_count` falls within [min_views, max_views].

    Either bound may be `None` (open-ended); both bounds are inclusive.
    """
    return [
        v
        for v in videos
        if (min_views is None or v.view_count >= min_views)
        and (max_views is None or v.view_count <= max_views)
    ]


def filter_by_format(
    videos: Sequence[Video],
    video_format: VideoFormat,
    shorts_max_seconds: int = DEFAULT_SHORTS_MAX_SECONDS,
) -> list[Video]:
    """Keep videos matching the requested format bucket.

    - ``"any"``: no filtering.
    - ``"shorts"``: `duration_seconds` known and <= `shorts_max_seconds`.
    - ``"long_form"``: `duration_seconds` known and > `shorts_max_seconds`.

    Videos with an unknown duration are dropped by both non-"any" buckets
    (mirrors the existing duration filter's handling of missing metadata).
    """
    if video_format == "any":
        return list(videos)

    def matches(video: Video) -> bool:
        seconds = video.duration_seconds
        if seconds is None:
            return False
        if video_format == "shorts":
            return seconds <= shorts_max_seconds
        return seconds > shorts_max_seconds

    return [v for v in videos if matches(v)]


def filter_by_channel_size(
    videos: Sequence[Video],
    min_subscribers: int | None,
    max_subscribers: int | None,
) -> list[Video]:
    """Keep videos whose owning channel is within [min, max] subscribers.

    Requires the video to be enriched (`channel_subscriber_count` set). When
    a bound is active and the subscriber count is unknown, the video is
    dropped — we cannot confirm it satisfies the constraint. Both bounds are
    inclusive and either may be `None`.
    """
    if min_subscribers is None and max_subscribers is None:
        return list(videos)

    def matches(video: Video) -> bool:
        subs = video.channel_subscriber_count
        if subs is None:
            return False
        return (min_subscribers is None or subs >= min_subscribers) and (
            max_subscribers is None or subs <= max_subscribers
        )

    return [v for v in videos if matches(v)]


def apply_common_filters(
    videos: Sequence[Video],
    *,
    view_count_min: int | None,
    view_count_max: int | None,
    video_format: VideoFormat,
    subscriber_min: int | None,
    subscriber_max: int | None,
) -> list[Video]:
    """Apply the replicability filters shared by trending and search.

    Chains view-range → format → channel-size in one call so both use
    cases stay DRY and identical. Order is irrelevant (all are pure
    predicates); view-range first tends to shrink the set the fastest.
    """
    result = filter_by_view_range(videos, view_count_min, view_count_max)
    result = filter_by_format(result, video_format)
    return filter_by_channel_size(result, subscriber_min, subscriber_max)


__all__ = [
    "DEFAULT_SHORTS_MAX_SECONDS",
    "OUTLIER_VIEWS_PER_SUBSCRIBER",
    "VideoFormat",
    "apply_common_filters",
    "filter_by_channel_size",
    "filter_by_format",
    "filter_by_view_range",
]
