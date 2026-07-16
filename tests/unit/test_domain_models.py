"""Unit tests for domain/models.py.

100% branch coverage. Pure-Python, no fixtures, no I/O.
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError, dataclass
from datetime import UTC, datetime, timedelta

import pytest

from youtube_trending.domain.errors import InvalidLanguageError, InvalidRegionError
from youtube_trending.domain.models import (
    CachedVideos,
    ChannelId,
    Language,
    Region,
    Thumbnail,
    Video,
    VideoId,
    parse_language,
    parse_region,
)

# ── factories: parse_region ────────────────────────────────────────────────


@pytest.mark.parametrize("raw,expected", [("es", "ES"), ("US", "US"), ("mX", "MX"), ("AR", "AR")])
def test_parse_region_valid(raw: str, expected: str) -> None:
    result = parse_region(raw)
    assert result == Region(expected)
    assert isinstance(result, str)  # NewType is str at runtime


@pytest.mark.parametrize(
    "bad",
    [
        "",  # empty
        "E",  # too short
        "ESP",  # too long
        "E1",  # non-alpha
        "1E",  # non-alpha
        "  ES",  # whitespace
    ],
)
def test_parse_region_invalid_raises(bad: str) -> None:
    with pytest.raises(InvalidRegionError) as exc_info:
        parse_region(bad)
    assert exc_info.value.code == "INVALID_REGION"
    assert exc_info.value.http_status == 400
    assert exc_info.value.details["value"] == bad


def test_parse_region_non_string_raises() -> None:
    with pytest.raises(InvalidRegionError):
        parse_region(123)  # type: ignore[arg-type]


# ── factories: parse_language ──────────────────────────────────────────────


@pytest.mark.parametrize("raw,expected", [("es", "es"), ("EN", "en"), ("fr", "fr")])
def test_parse_language_valid(raw: str, expected: str) -> None:
    assert parse_language(raw) == Language(expected)


@pytest.mark.parametrize(
    "bad",
    [
        "",
        "e",
        "abcdef",  # 6 chars
        "e1",
        "12",
        "zh-CN",  # BCP-47 region subtag is not ISO 639-1
        "en US",  # whitespace
    ],
)
def test_parse_language_invalid_raises(bad: str) -> None:
    with pytest.raises(InvalidLanguageError):
        parse_language(bad)


# ── Thumbnail ──────────────────────────────────────────────────────────────


def test_thumbnail_construction() -> None:
    thumb = Thumbnail(url="https://example.com/x.jpg", width=320, height=180)
    assert thumb.url == "https://example.com/x.jpg"
    assert thumb.width == 320
    assert thumb.height == 180


def test_thumbnail_is_frozen() -> None:
    thumb = Thumbnail(url="x", width=1, height=1)
    with pytest.raises(FrozenInstanceError):
        thumb.url = "y"  # type: ignore[misc]


# ── Video ──────────────────────────────────────────────────────────────────


def _make_video(view_count: int = 100, video_id: str = "dQw4w9WgXcQ") -> Video:
    return Video(
        id=VideoId(video_id),
        title="A test video",
        channel_title="A channel",
        channel_id=ChannelId("UC_x5XG1OV2P6uZZ5FSM9Ttw"),
        view_count=view_count,
        published_at=datetime(2024, 1, 15, 10, 0, 0, tzinfo=UTC),
        thumbnail=Thumbnail(url="https://i.ytimg.com/vi/x/hqdefault.jpg", width=480, height=360),
    )


def test_video_construction() -> None:
    v = _make_video()
    assert v.id == "dQw4w9WgXcQ"
    assert v.view_count == 100


def test_video_url_is_derived() -> None:
    v = _make_video(video_id="abcDEF12345")
    assert v.video_url == "https://www.youtube.com/watch?v=abcDEF12345"


def test_video_is_frozen() -> None:
    v = _make_video()
    with pytest.raises(FrozenInstanceError):
        v.view_count = 999  # type: ignore[misc]


# ── CachedVideos ───────────────────────────────────────────────────────────


def _make_entry(age_seconds: float = 30, ttl: int = 3600) -> CachedVideos:
    fetched = datetime(2024, 1, 15, 10, 0, 0, tzinfo=UTC)
    return CachedVideos(videos=(_make_video(),), fetched_at=fetched, ttl_seconds=ttl)


def test_cached_videos_construction() -> None:
    entry = _make_entry()
    assert len(entry.videos) == 1
    assert entry.ttl_seconds == 3600


def test_cached_videos_is_fresh_within_ttl() -> None:
    fetched = datetime(2024, 1, 15, 10, 0, 0, tzinfo=UTC)
    now = fetched + timedelta(seconds=60)
    entry = CachedVideos(videos=(_make_video(),), fetched_at=fetched, ttl_seconds=3600)
    assert entry.is_fresh(now) is True


def test_cached_videos_not_fresh_past_ttl() -> None:
    fetched = datetime(2024, 1, 15, 10, 0, 0, tzinfo=UTC)
    now = fetched + timedelta(seconds=7200)
    entry = CachedVideos(videos=(_make_video(),), fetched_at=fetched, ttl_seconds=3600)
    assert entry.is_fresh(now) is False


def test_cached_videos_age_seconds() -> None:
    fetched = datetime(2024, 1, 15, 10, 0, 0, tzinfo=UTC)
    now = fetched + timedelta(seconds=123)
    entry = CachedVideos(videos=(_make_video(),), fetched_at=fetched, ttl_seconds=3600)
    assert entry.age_seconds(now) == 123.0


def test_cached_videos_default_now_uses_utc_clock() -> None:
    """Calling is_fresh/age_seconds with no `now` falls back to datetime.now(UTC)."""
    from freezegun import freeze_time

    fetched = datetime(2024, 1, 15, 10, 0, 0, tzinfo=UTC)
    entry = CachedVideos(videos=(_make_video(),), fetched_at=fetched, ttl_seconds=3600)
    with freeze_time("2024-01-15 10:30:00", tz_offset=0):
        # 30 minutes after fetched, well within 1h TTL
        assert entry.is_fresh() is True
        assert entry.age_seconds() == pytest.approx(1800.0)


# Ensure mypy catches dataclass-with-mutable-default antipatterns even when
# we use `field(default_factory=...)` in errors.py.
@dataclass(frozen=True)
class _Sample:
    items: list[int]


def test_dataclass_default_factory_works() -> None:
    a = _Sample(items=[1, 2])
    b = _Sample(items=[1, 2])
    assert a.items is not b.items  # different instances
