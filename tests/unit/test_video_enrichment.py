"""Unit tests for application/_video_enrichment.py."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

import pytest

from tests.conftest import FakeLogger
from youtube_trending.application._video_enrichment import enrich_with_subscribers
from youtube_trending.domain.errors import YouTubeQuotaExceededError
from youtube_trending.domain.models import ChannelId, Thumbnail, Video, VideoId


@dataclass(frozen=True)
class _Stat:
    id: ChannelId
    subscriber_count: int | None


class _FakeStats:
    """Stand-in for GetChannelStats: returns canned subs per channel id."""

    def __init__(self, mapping: dict[str, int | None]) -> None:
        self.mapping = mapping
        self.calls: list[tuple[ChannelId, ...]] = []

    async def __call__(self, ids: list[ChannelId]) -> tuple[_Stat, ...]:
        self.calls.append(tuple(ids))
        return tuple(_Stat(cid, self.mapping[str(cid)]) for cid in ids if str(cid) in self.mapping)


class _RaisingStats:
    async def __call__(self, ids: list[ChannelId]) -> tuple[_Stat, ...]:
        raise YouTubeQuotaExceededError()


def _video(vid: str, channel: str, views: int) -> Video:
    return Video(
        id=VideoId(vid),
        title=vid,
        channel_title="ch",
        channel_id=ChannelId(channel),
        view_count=views,
        published_at=datetime(2024, 1, 1, tzinfo=UTC),
        thumbnail=Thumbnail(url="x", width=1, height=1),
    )


@pytest.mark.asyncio
async def test_enrich_populates_subscriber_count_and_ratio() -> None:
    videos = [_video("a", "UCa", 1000), _video("b", "UCb", 500)]
    stats = _FakeStats({"UCa": 100, "UCb": 1000})
    out = await enrich_with_subscribers(videos, get_channel_stats=stats, logger=FakeLogger())  # type: ignore[arg-type]
    by_id = {str(v.id): v for v in out}
    assert by_id["a"].channel_subscriber_count == 100
    assert by_id["a"].views_per_subscriber == 10.0  # 1000 / 100
    assert by_id["b"].views_per_subscriber == 0.5  # 500 / 1000


@pytest.mark.asyncio
async def test_enrich_unknown_channel_leaves_subs_none() -> None:
    videos = [_video("a", "UCa", 1000)]
    out = await enrich_with_subscribers(
        videos, get_channel_stats=_FakeStats({}), logger=FakeLogger()  # type: ignore[arg-type]
    )
    assert out[0].channel_subscriber_count is None
    assert out[0].views_per_subscriber is None


@pytest.mark.asyncio
async def test_enrich_deduplicates_channel_ids() -> None:
    videos = [_video("a", "UCa", 1), _video("b", "UCa", 2)]
    stats = _FakeStats({"UCa": 50})
    await enrich_with_subscribers(videos, get_channel_stats=stats, logger=FakeLogger())  # type: ignore[arg-type]
    assert len(stats.calls) == 1
    assert stats.calls[0] == (ChannelId("UCa"),)


@pytest.mark.asyncio
async def test_enrich_degrades_gracefully_on_domain_error() -> None:
    videos = [_video("a", "UCa", 1000)]
    out = await enrich_with_subscribers(
        videos, get_channel_stats=_RaisingStats(), logger=FakeLogger()  # type: ignore[arg-type]
    )
    assert out == videos  # unchanged, no crash


@pytest.mark.asyncio
async def test_enrich_empty_input_returns_empty() -> None:
    out = await enrich_with_subscribers([], get_channel_stats=_FakeStats({}), logger=FakeLogger())  # type: ignore[arg-type]
    assert out == []
