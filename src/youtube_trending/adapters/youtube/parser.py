"""YouTube Data API v3 → domain.Video parser.

Pure functions: takes a dict (the parsed JSON response), returns domain
value objects, or raises `YouTubeParseError` with a precise reason.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Final, cast

from youtube_trending.domain.errors import YouTubeParseError
from youtube_trending.domain.models import ChannelId, Thumbnail, Video, VideoId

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

    Parameters
    ----------
    payload:
        The parsed JSON body (a dict) returned by the YouTube Data API.

    Returns
    -------
    list[Video]
        One `Video` per item in `payload["items"]`. The list is in the
        same order as the source — sort it later if you need to.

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

    return Video(
        id=VideoId(video_id),
        title=title,
        channel_title=channel_title,
        channel_id=ChannelId(channel_id_raw),
        view_count=view_count,
        published_at=published_at,
        thumbnail=thumbnail,
    )


# ── helpers ────────────────────────────────────────────────────────────────


def _require_str(d: dict[str, Any], key: str, location: str) -> str:
    value = d.get(key)
    if not isinstance(value, str) or not value:
        raise YouTubeParseError(f"{location}.{key} is missing or not a non-empty string")
    return value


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
    # YouTube uses a trailing "Z"; fromisoformat in 3.11+ accepts it directly.
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError as e:
        raise YouTubeParseError(
            f"item[{video_id}].{location}.publishedAt is not valid ISO 8601: {raw!r} ({e})"
        ) from e
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def _parse_thumbnail(raw: Any, *, video_id: str) -> Thumbnail:
    """Pick the best available thumbnail from a `thumbnails` block."""
    if not isinstance(raw, dict) or not raw:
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
        # YouTube sometimes omits width/height; coerce to 0 (the dataclass accepts it).
        w = int(cast("Any", width)) if isinstance(width, (int, str)) and str(width).isdigit() else 0
        h = int(cast("Any", height)) if isinstance(height, (int, str)) and str(height).isdigit() else 0
        return Thumbnail(url=url, width=w, height=h)
    raise YouTubeParseError(f"item[{video_id}].snippet.thumbnails has no usable entry")
