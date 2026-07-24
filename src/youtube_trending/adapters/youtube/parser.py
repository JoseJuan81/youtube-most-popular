"""YouTube Data API v3 → domain.Video parser.

Pure functions: takes a dict (the parsed JSON response), returns domain
`Video` value objects, or raises `YouTubeParseError` with a precise
reason. Channel-related parsers live in `channel_parser.py`.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Final, cast

from youtube_trending.domain.errors import YouTubeParseError
from youtube_trending.domain.models import (
    ChannelId,
    Thumbnail,
    Video,
    VideoId,
    parse_iso8601_duration,
)

# Order of preference when picking a thumbnail. "maxres" is 1280x720 but
# not always present; "high" is a safer default.
_THUMBNAIL_PREFERENCE: Final[tuple[str, ...]] = (
    "maxres",
    "standard",
    "high",
    "medium",
    "default",
)


def parse_video_list_response(payload: Any) -> list[Video]:
    """Parse a YouTube `videos.list` response into a list of `Video`.

    Raises
    ------
    YouTubeParseError
        If the payload is not shaped like a videos.list response, or if any
        individual item is missing required fields.
    """
    if not isinstance(payload, dict):
        raise YouTubeParseError(f"payload is not a dict: {type(payload).__name__}")
    items = payload.get("items")
    if not isinstance(items, list):
        raise YouTubeParseError("'items' is missing or not a list")
    return [parse_video_item(item, index) for index, item in enumerate(items)]


def parse_video_item(item: Any, index: int = 0) -> Video:
    """Parse a single video resource into a `Video`."""
    if not isinstance(item, dict):
        raise YouTubeParseError(f"item[{index}] is not a dict: {type(item).__name__}")

    video_id = _require_str(item, "id", f"item[{index}]")

    snippet = item.get("snippet")
    if not isinstance(snippet, dict):
        raise YouTubeParseError(f"item[{video_id}].snippet is missing or not a dict")
    title = _require_str(snippet, "title", f"item[{video_id}].snippet")
    channel_id_raw = _require_str(snippet, "channelId", f"item[{video_id}].snippet")
    channel_title = _require_str(snippet, "channelTitle", f"item[{video_id}].snippet")
    published_at = _parse_published_at(
        snippet.get("publishedAt"), video_id=video_id, location="snippet"
    )

    statistics = item.get("statistics")
    if not isinstance(statistics, dict):
        raise YouTubeParseError(f"item[{video_id}].statistics is missing or not a dict")
    view_count = _parse_view_count(
        statistics.get("viewCount"), video_id=video_id, location="statistics"
    )

    thumbnail = _parse_thumbnail(snippet.get("thumbnails"), video_id=video_id)
    duration_seconds = _parse_duration(item.get("contentDetails"))
    # `defaultAudioLanguage` is the BCP-47 short form (e.g. "en", "zh-CN",
    # "es-419"). Some videos don't have it set — those get `None` and the
    # post-filter treats them as unknown rather than as a hard exclude.
    default_audio_language = _parse_optional_str(snippet.get("defaultAudioLanguage"))

    return Video(
        id=VideoId(video_id),
        title=title,
        channel_title=channel_title,
        channel_id=ChannelId(channel_id_raw),
        view_count=view_count,
        published_at=published_at,
        thumbnail=thumbnail,
        duration_seconds=duration_seconds,
        default_audio_language=default_audio_language,
    )


# ── shared helpers ──────────────────────────────────────────────────────


def _require_str(d: dict[str, Any], key: str, location: str) -> str:
    value = d.get(key)
    if not isinstance(value, str) or not value:
        raise YouTubeParseError(f"{location}.{key} is missing or not a non-empty string")
    return value


def _parse_optional_str(raw: Any) -> str | None:
    """Return `raw` only when it is a non-empty string; else `None`.

    Used for fields like `snippet.defaultAudioLanguage` that the uploader
    may leave unset. We never raise on these — they're metadata hints, not
    structural requirements.
    """
    if isinstance(raw, str) and raw:
        return raw
    return None


def _parse_duration(raw: Any) -> int | None:
    """Parse optional contentDetails.duration; search resources omit it."""
    if not isinstance(raw, dict):
        return None
    value = raw.get("duration")
    if not isinstance(value, str):
        return None
    return parse_iso8601_duration(value)


def _parse_view_count(raw: Any, *, video_id: str, location: str) -> int:
    """YouTube returns viewCount as a string of digits."""
    if isinstance(raw, int):
        return raw
    if isinstance(raw, str) and raw.isdigit():
        return int(raw)
    raise YouTubeParseError(
        f"item[{video_id}].{location}.viewCount is missing or not a number: {raw!r}"
    )


def _parse_published_at(raw: Any, *, video_id: str, location: str) -> datetime:
    """Parse the ISO 8601 timestamp YouTube returns, ensuring UTC."""
    if not isinstance(raw, str) or not raw:
        raise YouTubeParseError(
            f"item[{video_id}].{location}.publishedAt is missing or not a string"
        )
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError as e:
        raise YouTubeParseError(
            f"item[{video_id}].{location}.publishedAt is not valid ISO 8601: {raw!r} ({e})"
        ) from e
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def _parse_thumbnail(raw: Any, *, video_id: str, lenient: bool = False) -> Thumbnail:
    """Pick the best available thumbnail from a `thumbnails` block.

    `lenient=True` returns an empty placeholder on missing thumbnails —
    used by the search parsers, where just-uploaded items may lack one.
    """
    empty = Thumbnail(url="", width=0, height=0)
    if not isinstance(raw, dict) or not raw:
        if lenient:
            return empty
        raise YouTubeParseError(f"item[{video_id}].snippet.thumbnails is missing or empty")
    for quality in _THUMBNAIL_PREFERENCE:
        candidate = raw.get(quality)
        if not isinstance(candidate, dict):
            continue
        url = candidate.get("url")
        width = candidate.get("width")
        height = candidate.get("height")
        if not isinstance(url, str) or not url:
            continue
        w = int(cast("Any", width)) if isinstance(width, (int, str)) and str(width).isdigit() else 0
        h = (
            int(cast("Any", height))
            if isinstance(height, (int, str)) and str(height).isdigit()
            else 0
        )
        return Thumbnail(url=url, width=w, height=h)
    if lenient:
        return empty
    raise YouTubeParseError(f"item[{video_id}].snippet.thumbnails has no usable entry")


def _is_valid_channel_id_shape(value: str) -> bool:
    """Channel ids are 24 chars, `UC` prefix, alphanumeric. Mirrors `parse_channel_id`."""
    return len(value) == 24 and value.startswith("UC") and value.isalnum()


# ── search.list parser ─────────────────────────────────────────────────────
#
# `search.list` has a different shape than `videos.list`:
#   * `items[].id.videoId` (not `items[].id`).
#   * No `statistics` block — `view_count` is unavailable here, so the parser
#     emits `0` for every video. The adapter enriches the result by issuing
#     a follow-up `videos.list?part=statistics` call and merging the real
#     view counts back into each `Video` (see `YouTubeHttpAdapter.fetch_search`).
# Some fields (channelId, thumbnails) may occasionally be absent — we coerce
# to safe defaults rather than raising, because search responses are noisier
# than videos.list responses and a missing channel should not black-hole an
# otherwise valid hit.


def parse_search_list_response(payload: Any) -> list[Video]:
    """Parse a YouTube `search.list` response into a list of `Video`.

    Skips items that do not look like video results (e.g. `id.kind` is not
    `youtube#video`) so a mixed-type response (channel + playlist + video)
    from the API still yields only videos.
    """
    if not isinstance(payload, dict):
        raise YouTubeParseError(f"payload is not a dict: {type(payload).__name__}")
    items = payload.get("items")
    if not isinstance(items, list):
        raise YouTubeParseError("'items' is missing or not a list")
    return [
        parsed
        for index, item in enumerate(items)
        if (parsed := _parse_search_item(item, index)) is not None
    ]


def _parse_search_item(item: Any, index: int) -> Video | None:
    """Parse a single search result. Returns `None` to skip non-video items."""
    if not isinstance(item, dict):
        raise YouTubeParseError(f"item[{index}] is not a dict: {type(item).__name__}")

    id_block = item.get("id")
    if not isinstance(id_block, dict):
        return None
    kind = id_block.get("kind")
    if kind != "youtube#video":
        return None
    raw_video_id = id_block.get("videoId")
    if not isinstance(raw_video_id, str) or not raw_video_id:
        return None

    snippet = item.get("snippet")
    if not isinstance(snippet, dict):
        return None

    title = snippet.get("title")
    if not isinstance(title, str):
        title = ""

    raw_channel_id = snippet.get("channelId")
    raw_channel_title = snippet.get("channelTitle")
    channel_id_str = raw_channel_id if isinstance(raw_channel_id, str) and raw_channel_id else ""
    channel_title_str = raw_channel_title if isinstance(raw_channel_title, str) else ""

    if not _is_valid_channel_id_shape(channel_id_str):
        return None

    published_at = _parse_published_at(
        snippet.get("publishedAt"),
        video_id=raw_video_id,
        location="snippet",
    )
    thumbnail = _parse_thumbnail(
        snippet.get("thumbnails"),
        video_id=raw_video_id,
        lenient=True,
    )

    return Video(
        id=VideoId(raw_video_id),
        title=title,
        channel_title=channel_title_str,
        channel_id=ChannelId(channel_id_str),
        view_count=0,  # search.list has no statistics block — see module docstring.
        published_at=published_at,
        thumbnail=thumbnail,
        default_audio_language=_parse_optional_str(snippet.get("defaultAudioLanguage")),
    )


__all__ = [
    "parse_search_list_response",
    "parse_video_item",
    "parse_video_list_response",
]
