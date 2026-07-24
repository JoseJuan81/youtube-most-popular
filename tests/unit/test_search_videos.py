"""Unit tests for the `SearchVideos` use case."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from tests.conftest import FakeLogger
from youtube_trending.adapters.cache.memory_cache import MemoryCacheAdapter
from youtube_trending.application.search_videos import SearchVideos, normalize_query
from youtube_trending.domain.errors import InvalidQueryError
from youtube_trending.domain.models import (
    ChannelId,
    Region,
    Thumbnail,
    Video,
    VideoId,
)
from youtube_trending.ports.clock import Clock


class FakeClock(Clock):
    """Always returns the same timestamp; advance() moves it forward."""

    def __init__(self) -> None:
        self._now = datetime(2026, 1, 1, tzinfo=UTC)

    def now(self) -> datetime:
        return self._now

    def advance(self, seconds: float) -> None:
        self._now = self._now + timedelta(seconds=seconds)


def _make_video(video_id: str) -> Video:
    # 24-char `UC` channel id derived deterministically from the video id.
    # Only alphanumerics — underscores would fail `isalnum()` in `parse_channel_id`.
    clean = "".join(c for c in video_id if c.isalnum())
    suffix = (clean + "X" * 22)[:22]
    return Video(
        id=VideoId(video_id),
        title=f"t_{video_id}",
        channel_title=f"ch_{video_id}",
        channel_id=ChannelId(f"UC{suffix}"),
        view_count=0,
        published_at=datetime(2024, 1, 1, tzinfo=UTC),
        thumbnail=Thumbnail(url="x", width=1, height=1),
    )


# ── normalize_query (pure) ─────────────────────────────────────────────────


def test_normalize_query_lowercases() -> None:
    assert normalize_query("PILATES") == "pilates"


def test_normalize_query_strips_whitespace() -> None:
    assert normalize_query("  pilates  ") == "pilates"


def test_normalize_query_collapses_internal_whitespace() -> None:
    assert normalize_query("foo   bar\t\nbaz") == "foo bar baz"


def test_normalize_query_truncates_long_queries() -> None:
    long_q = "a" * 200
    out = normalize_query(long_q)
    assert len(out) == 100


def test_normalize_query_empty_returns_empty() -> None:
    assert normalize_query("") == ""
    assert normalize_query("   ") == ""


# ── cache behavior ─────────────────────────────────────────────────────────


class _Recorder:
    def __init__(self) -> None:
        self.calls: list[tuple[str, Region | None, str, int]] = []

    async def fetch_search(
        self,
        query,
        region,
        language,
        max_videos,
        *,
        published_after=None,
        published_before=None,
        video_duration=None,
        channel_id=None,
        order=None,
        video_category_id=None,
    ):
        self.calls.append((query, region, language, max_videos))
        return [_make_video(f"v_{len(self.calls)}")]


def _build_uc(repo: _Recorder) -> SearchVideos:
    return SearchVideos(
        repo=repo,  # type: ignore[arg-type]
        cache=MemoryCacheAdapter(),
        clock=FakeClock(),
        logger=FakeLogger(),
        cache_ttl_seconds=900,
        youtube_fetch_pages=5,
        youtube_language="es",
    )


@pytest.mark.asyncio
async def test_search_calls_repo_on_cache_miss() -> None:
    repo = _Recorder()
    uc = _build_uc(repo)
    result = await uc(query="pilates", region=None, language=None, page=1, page_size=10)
    assert len(repo.calls) == 1
    assert result.total == 1


@pytest.mark.asyncio
async def test_search_does_not_call_repo_on_cache_hit() -> None:
    repo = _Recorder()
    uc = _build_uc(repo)
    await uc(query="pilates", region=None, language=None, page=1, page_size=10)
    await uc(query="pilates", region=None, language=None, page=1, page_size=10)
    assert len(repo.calls) == 1


@pytest.mark.asyncio
async def test_search_normalizes_query_before_caching() -> None:
    """Case + whitespace variations of the same query share a bucket."""
    repo = _Recorder()
    uc = _build_uc(repo)
    await uc(query="Pilates", region=None, language=None, page=1, page_size=10)
    await uc(query="  PILATES  ", region=None, language=None, page=1, page_size=10)
    assert len(repo.calls) == 1
    query, _, _, _ = repo.calls[0]
    assert query == "pilates"


@pytest.mark.asyncio
async def test_search_different_queries_have_separate_buckets() -> None:
    repo = _Recorder()
    uc = _build_uc(repo)
    await uc(query="pilates", region=None, language=None, page=1, page_size=10)
    await uc(query="espiritualidad", region=None, language=None, page=1, page_size=10)
    assert len(repo.calls) == 2


@pytest.mark.asyncio
async def test_search_different_regions_have_separate_buckets() -> None:
    repo = _Recorder()
    uc = _build_uc(repo)
    await uc(query="pilates", region="ES", language="es", page=1, page_size=10)
    await uc(query="pilates", region="US", language="es", page=1, page_size=10)
    assert len(repo.calls) == 2


@pytest.mark.asyncio
async def test_search_different_languages_have_separate_buckets() -> None:
    repo = _Recorder()
    uc = _build_uc(repo)
    await uc(query="pilates", region=None, language="es", page=1, page_size=10)
    await uc(query="pilates", region=None, language="en", page=1, page_size=10)
    assert len(repo.calls) == 2


# ── validation ─────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_search_empty_query_raises_invalid_query() -> None:
    repo = _Recorder()
    uc = _build_uc(repo)
    with pytest.raises(InvalidQueryError):
        await uc(query="", region=None, language=None, page=1, page_size=10)


@pytest.mark.asyncio
async def test_search_whitespace_query_raises_invalid_query() -> None:
    repo = _Recorder()
    uc = _build_uc(repo)
    with pytest.raises(InvalidQueryError):
        await uc(query="   ", region=None, language=None, page=1, page_size=10)


@pytest.mark.asyncio
async def test_search_returns_correct_total_after_channel_filter() -> None:
    """The cache key does not include in_channel; filtering happens post-fetch."""
    videos = (
        _make_video("vid_a"),
        _make_video("vid_b"),
    )

    class _Repo:
        async def fetch_search(
            self,
            query,
            region,
            language,
            max_videos,
            *,
            published_after=None,
            published_before=None,
            video_duration=None,
            channel_id=None,
            order=None,
            video_category_id=None,
        ):
            return list(videos)

    uc = SearchVideos(
        repo=_Repo(),  # type: ignore[arg-type]
        cache=MemoryCacheAdapter(),
        clock=FakeClock(),
        logger=FakeLogger(),
        cache_ttl_seconds=900,
        youtube_fetch_pages=5,
        youtube_language="es",
    )
    target = str(videos[0].channel_id)
    result = await uc(
        query="pilates",
        region=None,
        language=None,
        page=1,
        page_size=10,
        in_channel=target,
    )
    assert result.total == 1
    assert len(result.videos) == 1


@pytest.mark.asyncio
async def test_search_cache_ttl_used_for_entry() -> None:
    """Cache entries get the search TTL (900s), not the trending TTL (3600s)."""

    class _Repo:
        async def fetch_search(
            self,
            query,
            region,
            language,
            max_videos,
            *,
            published_after=None,
            published_before=None,
            video_duration=None,
            channel_id=None,
            order=None,
            video_category_id=None,
        ):
            return [_make_video("vid_a")]

    clock = FakeClock()
    cache = MemoryCacheAdapter()
    uc = SearchVideos(
        repo=_Repo(),  # type: ignore[arg-type]
        cache=cache,
        clock=clock,
        logger=FakeLogger(),
        cache_ttl_seconds=900,
        youtube_fetch_pages=5,
        youtube_language="es",
    )
    await uc(query="pilates", region=None, language=None, page=1, page_size=10)
    # Entry is fresh at t=0.
    entry = cache.get("search:pilates:GLOBAL:es")
    assert entry is not None
    assert entry.is_fresh(clock.now())
    # Advance past TTL → entry is stale.
    clock.advance(901)
    assert not entry.is_fresh(clock.now())
