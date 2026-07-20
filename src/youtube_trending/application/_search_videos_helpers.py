"""Pure helpers for the `SearchVideos` use case.

Extracted from `search_videos.py` to keep that file under the 300 LOC
cap. All helpers here are module-level pure functions; they don't
depend on the use case itself, only on the domain layer.

`SearchChannels` mirrors these helpers locally — see the note at the
top of `search_channels.py` for why we don't share them globally.
"""

from __future__ import annotations

from datetime import datetime

from youtube_trending.domain.errors import InvalidDateRangeError
from youtube_trending.domain.models import (
    ChannelId,
    Language,
    Region,
    Video,
    parse_channel_id,
    parse_language,
    parse_region,
)


def resolve_region(region: str | None) -> Region | None:
    """`None` or empty → `None` (global); valid ISO 3166-1 alpha-2 → typed."""
    if not region:
        return None
    return parse_region(region)


def resolve_language(language: str | None, default: str) -> Language:
    return parse_language(language) if language else parse_language(default)


def resolve_channel(channel_id: str | None) -> ChannelId | None:
    if not channel_id:
        return None
    return parse_channel_id(channel_id)


def resolve_search_channel(channel_id: str | None) -> ChannelId | None:
    """Resolve the YouTube-native `channelId` search filter.

    Same parser as `resolve_channel` (parse_channel_id). Split out as a
    named helper so the call site at the use case is self-documenting —
    `in_channel_typed` and `search_channel_typed` are clearly distinct
    in intent even though both are validated ChannelIds.
    """
    return resolve_channel(channel_id)


def filter_by_channel(
    videos: tuple[Video, ...],
    channel_id: ChannelId | None,
) -> list[Video]:
    """Post-fetch filter: keep only videos belonging to `channel_id`."""
    if channel_id is None:
        return list(videos)
    return [v for v in videos if v.channel_id == channel_id]


def validate_date_range(
    published_after: datetime | None,
    published_before: datetime | None,
) -> None:
    """Reject `published_after > published_before`.

    Type validation (parsing ISO 8601 / RFC 3339) is the route's job —
    FastAPI handles it via the `datetime` query param type. By the time
    we get here, both values are already real `datetime` objects (or
    `None`), so we only need to check the ordering.
    """
    if (
        published_after is not None
        and published_before is not None
        and published_after > published_before
    ):
        raise InvalidDateRangeError(
            published_after=published_after.isoformat(),
            published_before=published_before.isoformat(),
            reason="published_after must be <= published_before.",
        )


def date_suffix(
    published_after: datetime | None,
    published_before: datetime | None,
) -> str:
    """Build the date suffix for the cache key.

    Each bound contributes an `after=...` / `before=...` segment only
    when set; missing dates don't appear in the key. ISO 8601 with
    timezone is stable and sortable, which makes cache keys grep-friendly.
    """
    parts: list[str] = []
    if published_after is not None:
        parts.append(f"after={published_after.isoformat()}")
    if published_before is not None:
        parts.append(f"before={published_before.isoformat()}")
    if not parts:
        return ""
    return ":" + ":".join(parts)


__all__ = [
    "date_suffix",
    "filter_by_channel",
    "resolve_channel",
    "resolve_language",
    "resolve_region",
    "resolve_search_channel",
    "validate_date_range",
]
