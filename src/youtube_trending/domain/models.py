"""Domain value objects.

Pure data types used across the application. No infrastructure dependencies.
- `NewType` aliases add type-safety without runtime cost for branded strings.
- `@dataclass(frozen=True, slots=True)` gives immutability + memory savings.
- Factory functions (`parse_*`) validate inputs at the boundary and raise
  domain errors (see `errors.py`) so the rest of the code can trust types.
"""

from __future__ import annotations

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


__all__ = [
    "CachedVideos",
    "ChannelId",
    "Language",
    "Region",
    "Thumbnail",
    "Video",
    "VideoId",
    "parse_language",
    "parse_region",
]
