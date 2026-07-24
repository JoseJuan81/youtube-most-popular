"""Unit tests for domain/sorting.py."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from youtube_trending.domain.models import ChannelId, Thumbnail, Video, VideoId
from youtube_trending.domain.sorting import (
    sort_by_outlier_desc,
    sort_by_published_asc,
    sort_by_published_desc,
    sort_by_views_asc,
    sort_by_views_desc,
)


def _video(video_id: str, views: int, *, days_ago: int = 0) -> Video:
    """Build a video with `view_count=views` and `published_at` = today - days_ago."""
    published = datetime(2024, 6, 1, tzinfo=UTC) - timedelta(days=days_ago)
    return Video(
        id=VideoId(video_id),
        title=f"Video {video_id}",
        channel_title="Ch",
        channel_id=ChannelId("UC_x"),
        view_count=views,
        published_at=published,
        thumbnail=Thumbnail(url="x", width=1, height=1),
    )


# ── sort_by_views_desc ─────────────────────────────────────────────────────


def test_sort_empty() -> None:
    assert sort_by_views_desc([]) == []


def test_sort_single() -> None:
    v = _video("a", 100)
    assert sort_by_views_desc([v]) == [v]


def test_sort_already_sorted() -> None:
    items = [_video("a", 100), _video("b", 200), _video("c", 300)]
    result = sort_by_views_desc(items)
    assert [v.id for v in result] == ["c", "b", "a"]


def test_sort_reverse() -> None:
    items = [_video("a", 100), _video("b", 200), _video("c", 300)]
    result = sort_by_views_desc(items)
    assert [v.id for v in result] == ["c", "b", "a"]


def test_sort_unsorted() -> None:
    items = [_video("a", 200), _video("b", 100), _video("c", 300)]
    result = sort_by_views_desc(items)
    assert [v.id for v in result] == ["c", "a", "b"]


def test_sort_is_stable_for_equal_views() -> None:
    """When two videos have the same view_count, their relative order is preserved."""
    items = [
        _video("first", 100),
        _video("second", 100),
        _video("third", 200),
        _video("fourth", 100),
    ]
    result = sort_by_views_desc(items)
    # The 200-views one comes first; the three 100-views ones preserve their order
    assert [v.id for v in result] == ["third", "first", "second", "fourth"]


def test_sort_does_not_mutate_input() -> None:
    items = [_video("a", 200), _video("b", 100), _video("c", 300)]
    original_ids = [v.id for v in items]
    _ = sort_by_views_desc(items)
    assert [v.id for v in items] == original_ids


def test_sort_with_zero_views() -> None:
    items = [_video("a", 0), _video("b", 1), _video("c", 0)]
    result = sort_by_views_desc(items)
    # 'b' first (1), then 'a' and 'c' (0) in original order (stability)
    assert [v.id for v in result] == ["b", "a", "c"]


def test_sort_with_negative_views_clamps_correctly() -> None:
    # Defensive: even if YouTube ever returns negative counts, sort still works
    items = [_video("a", -5), _video("b", 0), _video("c", 5)]
    result = sort_by_views_desc(items)
    assert [v.id for v in result] == ["c", "b", "a"]


# ── sort_by_views_asc ──────────────────────────────────────────────────────


def test_sort_asc_basic() -> None:
    items = [_video("a", 300), _video("b", 100), _video("c", 200)]
    result = sort_by_views_asc(items)
    assert [v.id for v in result] == ["b", "c", "a"]


def test_sort_asc_empty() -> None:
    assert sort_by_views_asc([]) == []


# ── sort_by_published_desc ────────────────────────────────────────────────


def test_sort_published_desc_empty() -> None:
    assert sort_by_published_desc([]) == []


def test_sort_published_desc_single() -> None:
    v = _video("a", 0, days_ago=1)
    assert sort_by_published_desc([v]) == [v]


def test_sort_published_desc_newest_first() -> None:
    items = [
        _video("old", 0, days_ago=30),
        _video("new", 0, days_ago=0),
        _video("mid", 0, days_ago=7),
    ]
    result = sort_by_published_desc(items)
    assert [v.id for v in result] == ["new", "mid", "old"]


def test_sort_published_desc_is_stable_for_equal_dates() -> None:
    items = [
        _video("first", 0, days_ago=1),
        _video("second", 0, days_ago=1),
        _video("newer", 0, days_ago=0),
    ]
    result = sort_by_published_desc(items)
    # Newer first; then the two same-day items preserve insertion order.
    assert [v.id for v in result] == ["newer", "first", "second"]


def test_sort_published_desc_does_not_mutate_input() -> None:
    items = [_video("a", 0, days_ago=5), _video("b", 0, days_ago=1)]
    original = [v.id for v in items]
    _ = sort_by_published_desc(items)
    assert [v.id for v in items] == original


# ── sort_by_published_asc ─────────────────────────────────────────────────


def test_sort_published_asc_oldest_first() -> None:
    items = [
        _video("new", 0, days_ago=0),
        _video("old", 0, days_ago=30),
        _video("mid", 0, days_ago=7),
    ]
    result = sort_by_published_asc(items)
    assert [v.id for v in result] == ["old", "mid", "new"]


def test_sort_published_asc_empty() -> None:
    assert sort_by_published_asc([]) == []


# ── sort_by_outlier_desc ──────────────────────────────────────────────────


def _outlier_video(video_id: str, views: int, subs: int | None) -> Video:
    return Video(
        id=VideoId(video_id),
        title=f"Video {video_id}",
        channel_title="Ch",
        channel_id=ChannelId("UC_x"),
        view_count=views,
        published_at=datetime(2024, 6, 1, tzinfo=UTC),
        thumbnail=Thumbnail(url="x", width=1, height=1),
        channel_subscriber_count=subs,
    )


def test_sort_outlier_desc_highest_ratio_first() -> None:
    # b: 100/10 = 10x (best), a: 100/100 = 1x, c: 50/1000 = 0.05x
    items = [
        _outlier_video("a", 100, 100),
        _outlier_video("b", 100, 10),
        _outlier_video("c", 50, 1000),
    ]
    result = sort_by_outlier_desc(items)
    assert [v.id for v in result] == ["b", "a", "c"]


def test_sort_outlier_desc_unknown_subs_sinks_to_bottom() -> None:
    items = [_outlier_video("known", 100, 50), _outlier_video("unknown", 1_000_000, None)]
    result = sort_by_outlier_desc(items)
    assert [v.id for v in result] == ["known", "unknown"]


def test_sort_outlier_desc_empty() -> None:
    assert sort_by_outlier_desc([]) == []
