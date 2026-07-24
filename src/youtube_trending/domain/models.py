"""Domain value objects.

Pure data types used across the application. No infrastructure dependencies.
- `NewType` aliases add type-safety without runtime cost for branded strings.
- `@dataclass(frozen=True, slots=True)` gives immutability + memory savings.
- Factory functions (`parse_*`) validate inputs at the boundary and raise
  domain errors (see `errors.py`) so the rest of the code can trust types.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final, NewType

# ── Branded string types ────────────────────────────────────────────────────
# NewType is zero-cost at runtime but lets mypy catch mix-ups between
# raw strings and domain strings (e.g. swapping region and language).

VideoId = NewType("VideoId", str)
ChannelId = NewType("ChannelId", str)
Region = NewType("Region", str)  # ISO 3166-1 alpha-2, e.g. "ES", "US"
Language = NewType("Language", str)  # ISO 639-1, e.g. "es", "en"

# ── Validation regexes / shapes ─────────────────────────────────────────────

_REGION_LEN: Final = 2
_LANGUAGE_LEN_MIN: Final = 2
_LANGUAGE_LEN_MAX: Final = 5
# YouTube channel ids are 24 characters and start with `UC`. See:
# https://support.google.com/youtube/answer/6180214
_CHANNEL_ID_LEN: Final = 24
_CHANNEL_ID_PREFIX: Final = "UC"
_ISO8601_DURATION_RE: Final = re.compile(
    r"^P(?:(?P<days>\d+)D)?(?:T(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?)?$"
)
_SECONDS_PER_MINUTE: Final = 60
_SECONDS_PER_HOUR: Final = 60 * _SECONDS_PER_MINUTE
_SECONDS_PER_DAY: Final = 24 * _SECONDS_PER_HOUR


def _now_utc() -> datetime:
    """Return the current UTC time. Centralized so tests can freeze it."""
    return datetime.now(tz=UTC)


def parse_region(value: str) -> Region:
    """Parse and validate an ISO 3166-1 alpha-2 region code.

    >>> parse_region("es")
    Region('ES')
    >>> parse_region("USA")  # doctest: +IGNORE_EXCEPTION_DETAIL
    Traceback (most recent call last):
        InvalidRegionError: ...
    """
    # Local import to avoid a circular dependency between models and errors.
    from youtube_trending.domain.errors import InvalidRegionError

    if not isinstance(value, str) or len(value) != _REGION_LEN or not value.isalpha():
        raise InvalidRegionError(value)
    return Region(value.upper())


def parse_language(value: str) -> Language:
    """Parse and validate an ISO 639-1 (or BCP-47 short) language code.

    Accepts 2-letter codes ("es", "en") and short BCP-47 forms up to 5 chars
    ("zh-CN"). Pure ascii alphabetic characters, case-insensitive.
    """
    from youtube_trending.domain.errors import InvalidLanguageError

    if (
        not isinstance(value, str)
        or len(value) < _LANGUAGE_LEN_MIN
        or len(value) > _LANGUAGE_LEN_MAX
        or not value.isalpha()
    ):
        raise InvalidLanguageError(value)
    return Language(value.lower())


def parse_channel_id(value: str) -> ChannelId:
    """Parse and validate a YouTube channel id (24 chars, starts with `UC`)."""
    from youtube_trending.domain.errors import InvalidChannelError

    if (
        not isinstance(value, str)
        or len(value) != _CHANNEL_ID_LEN
        or not value.startswith(_CHANNEL_ID_PREFIX)
        or not value.isalnum()
    ):
        raise InvalidChannelError(value)
    return ChannelId(value)


def parse_topic_id(value: str) -> str:
    """Parse and validate a YouTube topic id.

    Accepts any non-empty path-like id with at least two segments — e.g.
    `/m/05zjc` (Gaming), `/m/04rlf` (Music). The leading `/` and at least
    one further `/`-separated segment are required so we reject absolute
    garbage early (`garbage`, `m/foo` would pass the first check but the
    second one requires the leading slash).

    The validated form is returned as-is (no normalization); the value
    flows straight through to the cache key and the YouTube adapter.
    """
    from youtube_trending.domain.errors import InvalidTopicError

    if not isinstance(value, str) or not value or not value.startswith("/"):
        raise InvalidTopicError(value)
    # At least one more segment after the leading slash.
    if value.count("/") < 2:
        raise InvalidTopicError(value)
    return value


def parse_iso8601_duration(value: str) -> int:
    """Parse YouTube's integer ISO 8601 duration subset into seconds.

    Invalid or unsupported values map to zero so malformed upstream metadata
    remains explicit and deterministic without failing the whole snapshot.
    """
    match = _ISO8601_DURATION_RE.fullmatch(value)
    if match is None or not any(part is not None for part in match.groups()):
        return 0
    parts = {name: int(raw or 0) for name, raw in match.groupdict().items()}
    return (
        parts["days"] * _SECONDS_PER_DAY
        + parts["hours"] * _SECONDS_PER_HOUR
        + parts["minutes"] * _SECONDS_PER_MINUTE
        + parts["seconds"]
    )


# ── Value objects ───────────────────────────────────────────────────────────


@dataclass(frozen=True, slots=True)
class Thumbnail:
    """A video thumbnail with explicit dimensions."""

    url: str
    width: int
    height: int


@dataclass(frozen=True, slots=True)
class Video:
    """A YouTube video as the domain sees it.

    `video_url` is derived from `id` and not stored — saves a redundant field
    and guarantees the URL is always in sync with the id.
    """

    id: VideoId
    title: str
    channel_title: str
    channel_id: ChannelId
    view_count: int
    published_at: datetime
    thumbnail: Thumbnail
    duration_seconds: int | None = None
    # ISO 639-1 (or short BCP-47) code from `snippet.defaultAudioLanguage`.
    # `None` for videos that never had the field populated by the uploader;
    # the trending-language post-filter treats those as "unknown" rather than
    # as a hard exclude.
    default_audio_language: str | None = None

    @property
    def video_url(self) -> str:
        """Canonical watch URL on YouTube."""
        return f"https://www.youtube.com/watch?v={self.id}"


@dataclass(frozen=True, slots=True)
class CachedVideos:
    """A cache entry: a snapshot of videos plus freshness metadata."""

    videos: tuple[Video, ...]
    fetched_at: datetime
    ttl_seconds: int

    def is_fresh(self, now: datetime | None = None) -> bool:
        """Return True if this entry has not yet exceeded its TTL."""
        reference = now if now is not None else _now_utc()
        elapsed = (reference - self.fetched_at).total_seconds()
        return elapsed < self.ttl_seconds

    def age_seconds(self, now: datetime | None = None) -> float:
        """Seconds elapsed since `fetched_at`. Useful for "updated X ago" UIs."""
        reference = now if now is not None else _now_utc()
        return (reference - self.fetched_at).total_seconds()


@dataclass(frozen=True, slots=True)
class Channel:
    """A YouTube channel as the domain sees it.

    Result of `search.list?type=channel`. `search.list` does not include
    statistics, so `subscriber_count` / `video_count` may be `None` until
    the adapter enriches the result with a follow-up `channels.list` call.
    """

    id: ChannelId
    title: str
    description: str
    thumbnail: Thumbnail
    published_at: datetime
    subscriber_count: int | None
    video_count: int | None
    custom_url: str | None

    @property
    def channel_url(self) -> str:
        """Canonical channel URL on YouTube (uses `custom_url` when known)."""
        if self.custom_url:
            return f"https://www.youtube.com/{self.custom_url}"
        return f"https://www.youtube.com/channel/{self.id}"


@dataclass(frozen=True, slots=True)
class CachedChannels:
    """A cache entry: a snapshot of channels plus freshness metadata.

    Mirrors `CachedVideos` but for channel search results. Both live in
    the same in-memory cache under distinct key prefixes.
    """

    channels: tuple[Channel, ...]
    fetched_at: datetime
    ttl_seconds: int

    def is_fresh(self, now: datetime | None = None) -> bool:
        reference = now if now is not None else _now_utc()
        elapsed = (reference - self.fetched_at).total_seconds()
        return elapsed < self.ttl_seconds


# ── Channel stats (Feature 1) ─────────────────────────────────────────────


@dataclass(frozen=True, slots=True)
class ChannelStats:
    """Full statistics for a single channel.

    Combines `snippet` (title, thumbnail, country) + `statistics`
    (subscriber / video / view counts) from YouTube's `channels.list`,
    plus two engagement ratios the niche-discovery UI surfaces.

    `subscriber_count` is `None` when the channel hides it. Other counts
    come from the API as strings and are coerced to `int`; the parser
    drops items with unparseable values, so the non-Optional fields are
    guaranteed populated in practice.
    """

    id: ChannelId
    title: str
    custom_url: str | None
    thumbnail_url: str
    subscriber_count: int | None
    video_count: int
    view_count: int
    hidden_subscriber_count: bool
    created_at: datetime
    country: str | None
    # view_count / max(video_count, 1); `None` when video_count == 0.
    avg_views_per_video: float | None
    # view_count / max(subscriber_count, 1); `None` when subs hidden.
    views_per_subscriber: float | None


@dataclass(frozen=True, slots=True)
class CachedChannelStats:
    """Cache entry for a batch of `ChannelStats` keyed by sorted id set."""

    stats: tuple[ChannelStats, ...]
    fetched_at: datetime
    ttl_seconds: int

    def is_fresh(self, now: datetime | None = None) -> bool:
        reference = now if now is not None else _now_utc()
        elapsed = (reference - self.fetched_at).total_seconds()
        return elapsed < self.ttl_seconds


__all__ = [
    "CachedChannelStats",
    "CachedChannels",
    "CachedVideos",
    "Channel",
    "ChannelId",
    "ChannelStats",
    "Language",
    "Region",
    "Thumbnail",
    "Video",
    "VideoId",
    "parse_channel_id",
    "parse_iso8601_duration",
    "parse_language",
    "parse_region",
    "parse_topic_id",
]
