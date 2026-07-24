"""YouTube `search.list?type=channel` + `channels.list` parsers.

Pure functions: takes a dict (the parsed JSON response), returns domain
value objects, or raises `YouTubeParseError` with a precise reason.

Three distinct response shapes live here:
  * `parse_channel_search_response` parses `search.list?type=channel`,
    which returns channel snippets WITHOUT statistics.
  * `parse_channel_statistics_response` parses `channels.list?part=statistics`,
    which returns the subscriber + video counts used to enrich the snippet
    payload above. The YouTube adapter wires the two together.
  * `parse_channel_stats_response` parses `channels.list?part=snippet,statistics`
    (the rich variant used by the `fetch_channel_stats` adapter method).
"""

from __future__ import annotations

from typing import Any

from youtube_trending.adapters.youtube.parser import (
    _is_valid_channel_id_shape,
    _parse_published_at,
    _parse_thumbnail,
)
from youtube_trending.domain.channel_stats import ChannelStats
from youtube_trending.domain.errors import YouTubeParseError
from youtube_trending.domain.models import Channel, ChannelId


def parse_channel_search_response(payload: Any) -> list[Channel]:
    """Parse a YouTube `search.list?type=channel` response into `Channel`s.

    Skips items that do not look like channel results (e.g. `id.kind` is not
    `youtube#channel`). Subscriber/video counts are NOT populated here — the
    adapter enriches them with a follow-up `channels.list?part=statistics`.
    """
    if not isinstance(payload, dict):
        raise YouTubeParseError(f"payload is not a dict: {type(payload).__name__}")
    items = payload.get("items")
    if not isinstance(items, list):
        raise YouTubeParseError("'items' is missing or not a list")
    return [
        parsed
        for index, item in enumerate(items)
        if (parsed := _parse_channel_search_item(item, index)) is not None
    ]


def _parse_channel_search_item(item: Any, index: int) -> Channel | None:
    """Parse a single channel-shaped search result.

    Returns `None` to skip malformed entries. The follow-up `channels.list`
    call fills in `subscriber_count` / `video_count` (initially `None`).
    """
    if not isinstance(item, dict):
        raise YouTubeParseError(f"item[{index}] is not a dict: {type(item).__name__}")

    id_block = item.get("id")
    if not isinstance(id_block, dict):
        return None
    kind = id_block.get("kind")
    if kind != "youtube#channel":
        return None
    raw_channel_id = id_block.get("channelId")
    if not isinstance(raw_channel_id, str) or not _is_valid_channel_id_shape(raw_channel_id):
        return None

    snippet = item.get("snippet")
    if not isinstance(snippet, dict):
        return None

    title = snippet.get("title")
    description = snippet.get("description")
    custom_url_raw = snippet.get("customUrl")
    published_at = _parse_published_at(
        snippet.get("publishedAt"),
        video_id=raw_channel_id,
        location="snippet",
    )
    thumbnail = _parse_thumbnail(
        snippet.get("thumbnails"),
        video_id=raw_channel_id,
        lenient=True,
    )

    return Channel(
        id=ChannelId(raw_channel_id),
        title=title if isinstance(title, str) else "",
        description=description if isinstance(description, str) else "",
        thumbnail=thumbnail,
        published_at=published_at,
        subscriber_count=None,
        video_count=None,
        custom_url=custom_url_raw if isinstance(custom_url_raw, str) and custom_url_raw else None,
    )


def parse_channel_statistics_response(payload: Any) -> dict[str, tuple[int, int]]:
    """Parse a YouTube `channels.list?part=statistics` response.

    Returns
    -------
    dict[str, tuple[int, int]]
        Mapping of channel id → (subscriber_count, video_count). Items
        missing either count are skipped — a partial enrichment is still
        useful: the caller falls back to `None` for any id not in the map.

    Raises
    ------
    YouTubeParseError
        If the payload is not shaped like a channels.list response.
    """
    if not isinstance(payload, dict):
        raise YouTubeParseError(f"payload is not a dict: {type(payload).__name__}")
    items = payload.get("items")
    if not isinstance(items, list):
        raise YouTubeParseError("'items' is missing or not a list")

    result: dict[str, tuple[int, int]] = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        channel_id = item.get("id")
        if not isinstance(channel_id, str) or not channel_id:
            continue
        statistics = item.get("statistics")
        if not isinstance(statistics, dict):
            continue
        sub_raw = statistics.get("subscriberCount")
        video_raw = statistics.get("videoCount")
        sub = _parse_int_loose(sub_raw)
        video = _parse_int_loose(video_raw)
        if sub is None or video is None:
            continue
        result[channel_id] = (sub, video)
    return result


def _parse_int_loose(raw: Any) -> int | None:
    """Accept int or digit-string; return `None` otherwise."""
    if isinstance(raw, int):
        return raw
    if isinstance(raw, str) and raw.isdigit():
        return int(raw)
    return None


def parse_channel_stats_response(payload: Any) -> dict[str, ChannelStats]:
    """Parse `channels.list?part=snippet,statistics` → `ChannelStats` map.

    Returns
    -------
    dict[str, ChannelStats]
        Mapping of channel id → `ChannelStats`. Items missing required
        numeric fields (view / video counts) are silently skipped — the
        caller falls back to `None` (or simply omits the channel) for any
        id not in the map. Hidden-subscriber channels are kept and have
        `subscriber_count=None`.

    Raises
    ------
    YouTubeParseError
        If the payload is not shaped like a channels.list response.
    """
    if not isinstance(payload, dict):
        raise YouTubeParseError(f"payload is not a dict: {type(payload).__name__}")
    items = payload.get("items")
    if not isinstance(items, list):
        raise YouTubeParseError("'items' is missing or not a list")

    result: dict[str, ChannelStats] = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        channel_id = item.get("id")
        if not isinstance(channel_id, str) or not _is_valid_channel_id_shape(channel_id):
            continue

        snippet = item.get("snippet")
        statistics = item.get("statistics")
        if not isinstance(snippet, dict) or not isinstance(statistics, dict):
            continue

        # Counts. Missing/non-numeric → skip the channel entirely; we
        # can't compute ratios without view + video counts.
        view_count = _parse_int_loose(statistics.get("viewCount"))
        video_count = _parse_int_loose(statistics.get("videoCount"))
        if view_count is None or video_count is None:
            continue

        hidden = bool(statistics.get("hiddenSubscriberCount"))
        sub_raw = statistics.get("subscriberCount")
        if hidden:
            subscriber_count: int | None = None
        else:
            parsed_sub = _parse_int_loose(sub_raw)
            subscriber_count = parsed_sub

        title = snippet.get("title")
        custom_url_raw = snippet.get("customUrl")
        country = snippet.get("country")
        published_at = _parse_published_at(
            snippet.get("publishedAt"),
            video_id=channel_id,
            location="snippet",
        )
        # Re-use the shared thumbnail parser with `lenient=True` so a
        # channel without thumbnails still surfaces (rare; possible for
        # brand accounts). Empty Thumbnail is acceptable for stats-only
        # UX.
        thumbnail = _parse_thumbnail(
            snippet.get("thumbnails"),
            video_id=channel_id,
            lenient=True,
        )

        # Engagement ratios — `None` when the divisor is zero or hidden.
        avg_views_per_video = (
            view_count / video_count if video_count > 0 else None
        )
        views_per_subscriber: float | None = None
        if not hidden and subscriber_count and subscriber_count > 0:
            views_per_subscriber = view_count / subscriber_count

        result[channel_id] = ChannelStats(
            id=ChannelId(channel_id),
            title=title if isinstance(title, str) else "",
            custom_url=custom_url_raw if isinstance(custom_url_raw, str) and custom_url_raw else None,
            thumbnail_url=thumbnail.url,
            subscriber_count=subscriber_count,
            video_count=video_count,
            view_count=view_count,
            hidden_subscriber_count=hidden,
            created_at=published_at,
            country=country if isinstance(country, str) and country else None,
            avg_views_per_video=avg_views_per_video,
            views_per_subscriber=views_per_subscriber,
        )
    return result


__all__ = [
    "parse_channel_search_response",
    "parse_channel_statistics_response",
    "parse_channel_stats_response",
]
