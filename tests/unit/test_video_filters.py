"""Unit tests for application/_video_filters.py."""

from __future__ import annotations

from datetime import UTC, datetime

from youtube_trending.application._video_filters import (
    filter_by_channel_size,
    filter_by_format,
    filter_by_view_range,
)
from youtube_trending.domain.models import ChannelId, Thumbnail, Video, VideoId


def _video(
    video_id: str,
    *,
    views: int = 0,
    duration: int | None = None,
    subs: int | None = None,
) -> Video:
    return Video(
        id=VideoId(video_id),
        title=f"Video {video_id}",
        channel_title="Ch",
        channel_id=ChannelId("UC_x"),
        view_count=views,
        published_at=datetime(2024, 6, 1, tzinfo=UTC),
        thumbnail=Thumbnail(url="x", width=1, height=1),
        duration_seconds=duration,
        channel_subscriber_count=subs,
    )


# ── filter_by_view_range ────────────────────────────────────────────────────


def test_view_range_no_bounds_is_passthrough() -> None:
    items = [_video("a", views=10), _video("b", views=20)]
    assert filter_by_view_range(items, None, None) == items


def test_view_range_min_only_inclusive() -> None:
    items = [_video("a", views=99), _video("b", views=100), _video("c", views=101)]
    result = filter_by_view_range(items, 100, None)
    assert [v.id for v in result] == ["b", "c"]


def test_view_range_max_only_inclusive() -> None:
    items = [_video("a", views=99), _video("b", views=100), _video("c", views=101)]
    result = filter_by_view_range(items, None, 100)
    assert [v.id for v in result] == ["a", "b"]


def test_view_range_both_bounds() -> None:
    items = [_video("a", views=50), _video("b", views=150), _video("c", views=250)]
    result = filter_by_view_range(items, 100, 200)
    assert [v.id for v in result] == ["b"]


# ── filter_by_format ────────────────────────────────────────────────────────


def test_format_any_is_passthrough() -> None:
    items = [_video("a", duration=30), _video("b", duration=None)]
    assert filter_by_format(items, "any") == items


def test_format_shorts_keeps_short_known_duration() -> None:
    items = [_video("a", duration=45), _video("b", duration=120), _video("c", duration=None)]
    result = filter_by_format(items, "shorts")
    assert [v.id for v in result] == ["a"]


def test_format_long_form_excludes_shorts_and_unknown() -> None:
    items = [_video("a", duration=45), _video("b", duration=120), _video("c", duration=None)]
    result = filter_by_format(items, "long_form")
    assert [v.id for v in result] == ["b"]


def test_format_shorts_boundary_is_inclusive() -> None:
    items = [_video("a", duration=60), _video("b", duration=61)]
    assert [v.id for v in filter_by_format(items, "shorts", shorts_max_seconds=60)] == ["a"]


# ── filter_by_channel_size ──────────────────────────────────────────────────


def test_channel_size_no_bounds_is_passthrough() -> None:
    items = [_video("a", subs=10), _video("b", subs=None)]
    assert filter_by_channel_size(items, None, None) == items


def test_channel_size_drops_unknown_subs_when_bounded() -> None:
    items = [_video("a", subs=500), _video("b", subs=None)]
    result = filter_by_channel_size(items, None, 1000)
    assert [v.id for v in result] == ["a"]


def test_channel_size_range_inclusive() -> None:
    items = [_video("a", subs=100), _video("b", subs=1000), _video("c", subs=100_000)]
    result = filter_by_channel_size(items, 1000, 100_000)
    assert [v.id for v in result] == ["b", "c"]
