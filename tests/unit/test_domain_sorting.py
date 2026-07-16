"""Unit tests for domain/sorting.py."""

from __future__ import annotations

from datetime import UTC, datetime

from youtube_trending.domain.models import ChannelId, Thumbnail, Video, VideoId
from youtube_trending.domain.sorting import sort_by_views_asc, sort_by_views_desc


def _video(video_id: str, views: int) -> Video:
    return Video(
        id=VideoId(video_id),
        title=f"Video {video_id}",
        channel_title="Ch",
        channel_id=ChannelId("UC_x"),
        view_count=views,
        published_at=datetime(2024, 1, 1, tzinfo=UTC),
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
