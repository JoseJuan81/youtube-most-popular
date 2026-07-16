"""Unit tests for MemoryCacheAdapter."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from youtube_trending.adapters.cache.memory_cache import MemoryCacheAdapter
from youtube_trending.domain.models import CachedVideos, ChannelId, Thumbnail, Video, VideoId


def _entry(view_count: int = 1) -> CachedVideos:
    return CachedVideos(
        videos=(
            Video(
                id=VideoId("abc"),
                title="t",
                channel_title="c",
                channel_id=ChannelId("UC_x"),
                view_count=view_count,
                published_at=datetime(2024, 1, 1, tzinfo=UTC),
                thumbnail=Thumbnail(url="x", width=1, height=1),
            ),
        ),
        fetched_at=datetime(2024, 1, 1, tzinfo=UTC),
        ttl_seconds=60,
    )


# ── basic CRUD ─────────────────────────────────────────────────────────────


def test_get_missing_returns_none() -> None:
    cache = MemoryCacheAdapter()
    assert cache.get("nope") is None


def test_set_then_get() -> None:
    cache = MemoryCacheAdapter()
    entry = _entry()
    cache.set("k", entry)
    assert cache.get("k") is entry


def test_set_overwrites() -> None:
    cache = MemoryCacheAdapter()
    first = _entry(view_count=1)
    second = _entry(view_count=2)
    cache.set("k", first)
    cache.set("k", second)
    assert cache.get("k") is second


def test_invalidate_removes() -> None:
    cache = MemoryCacheAdapter()
    cache.set("k", _entry())
    cache.invalidate("k")
    assert cache.get("k") is None


def test_invalidate_missing_is_noop() -> None:
    cache = MemoryCacheAdapter()
    cache.invalidate("k")  # should not raise
    assert cache.get("k") is None


def test_clear_removes_all() -> None:
    cache = MemoryCacheAdapter()
    cache.set("a", _entry())
    cache.set("b", _entry())
    cache.clear()
    assert cache.get("a") is None
    assert cache.get("b") is None
    assert len(cache) == 0


# ── LRU eviction ───────────────────────────────────────────────────────────


def test_lru_evicts_least_recently_used() -> None:
    cache = MemoryCacheAdapter(max_size=2)
    a = _entry(view_count=1)
    b = _entry(view_count=2)
    c = _entry(view_count=3)
    cache.set("a", a)
    cache.set("b", b)
    # Touch 'a' so 'b' becomes the LRU
    cache.get("a")
    cache.set("c", c)
    assert cache.get("a") is a
    assert cache.get("b") is None  # evicted
    assert cache.get("c") is c
    assert len(cache) == 2


def test_set_on_existing_key_does_not_evict() -> None:
    cache = MemoryCacheAdapter(max_size=2)
    a = _entry(view_count=1)
    b = _entry(view_count=2)
    a2 = _entry(view_count=11)
    cache.set("a", a)
    cache.set("b", b)
    cache.set("a", a2)  # re-set 'a'; should not push out 'b'
    assert cache.get("a") is a2
    assert cache.get("b") is b


def test_max_size_zero_rejected() -> None:
    with pytest.raises(ValueError):
        MemoryCacheAdapter(max_size=0)


def test_max_size_negative_rejected() -> None:
    with pytest.raises(ValueError):
        MemoryCacheAdapter(max_size=-1)


# ── size helper ────────────────────────────────────────────────────────────


def test_len_reports_size() -> None:
    cache = MemoryCacheAdapter()
    assert len(cache) == 0
    cache.set("a", _entry())
    assert len(cache) == 1
    cache.set("b", _entry())
    assert len(cache) == 2
    cache.invalidate("a")
    assert len(cache) == 1
