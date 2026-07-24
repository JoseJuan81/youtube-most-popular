"""Integration tests for the replicability filters on /videos and /search."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi.testclient import TestClient

from tests.integration.conftest import SAMPLE_CHANNEL_IDS, FakeVideoRepository
from youtube_trending.domain.channel_stats import ChannelStats
from youtube_trending.domain.models import ChannelId, Thumbnail, Video, VideoId
from youtube_trending.main import create_app


def _stat(cid: str, subs: int | None) -> ChannelStats:
    return ChannelStats(
        id=ChannelId(cid),
        title="c",
        custom_url=None,
        thumbnail_url="x",
        subscriber_count=subs,
        video_count=10,
        view_count=1,
        hidden_subscriber_count=subs is None,
        created_at=datetime(2024, 1, 1, tzinfo=UTC),
        country=None,
        avg_views_per_video=None,
        views_per_subscriber=None,
    )


def _vid(stub: str, views: int, duration: int) -> Video:
    return Video(
        id=VideoId(stub),
        title=stub,
        channel_title=f"c_{stub}",
        channel_id=ChannelId(SAMPLE_CHANNEL_IDS[stub]),
        view_count=views,
        published_at=datetime(2024, 1, 1, tzinfo=UTC),
        thumbnail=Thumbnail(url="x", width=1, height=1),
        duration_seconds=duration,
    )


# Small channels (vid_a, vid_c) => high views-per-subscriber => outliers.
_VIDEOS = (_vid("vid_a", 1_000_000, 30), _vid("vid_b", 500_000, 120), _vid("vid_c", 100_000, 600))
_STATS = (
    _stat(SAMPLE_CHANNEL_IDS["vid_a"], 100),  # 1M/100 = 10000
    _stat(SAMPLE_CHANNEL_IDS["vid_b"], 1_000_000),  # 500k/1M = 0.5
    _stat(SAMPLE_CHANNEL_IDS["vid_c"], 50),  # 100k/50 = 2000
)


def _client(*, enrich: bool = True) -> TestClient:
    repo = FakeVideoRepository(videos=_VIDEOS, channel_stats=_STATS if enrich else ())
    return TestClient(create_app(state={"repo": repo}))


# ── native params forwarded to the repo ─────────────────────────────────────


def test_trending_forwards_video_category_id(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    client.get("/api/v1/videos?video_category_id=24")
    assert fake_repo_from_app.trending_category_calls[0] == 24


def test_search_views_desc_forwards_viewcount_order(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    client.get("/api/v1/videos/search?q=pilates&sort_by=views_desc")
    assert fake_repo_from_app.search_native_calls[0] == ("viewCount", None)


def test_search_forwards_category(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    client.get("/api/v1/videos/search?q=pilates&video_category_id=10")
    assert fake_repo_from_app.search_native_calls[0][1] == 10


# ── post-fetch filters ───────────────────────────────────────────────────────


def test_view_count_min_filters_trending() -> None:
    with _client() as c:
        body = c.get("/api/v1/videos?view_count_min=300000").json()
    assert body["total"] == 2  # vid_a (1M), vid_b (500k); vid_c (100k) excluded


def test_video_format_shorts_keeps_only_short() -> None:
    with _client() as c:
        body = c.get("/api/v1/videos?video_format=shorts").json()
    assert [it["id"] for it in body["items"]] == ["vid_a"]  # only the 30s clip


def test_subscriber_max_keeps_small_channels() -> None:
    with _client() as c:
        body = c.get("/api/v1/videos?subscriber_max=200").json()
    assert {it["id"] for it in body["items"]} == {"vid_a", "vid_c"}


# ── enrichment + outlier ─────────────────────────────────────────────────────


def test_response_carries_subscriber_and_ratio() -> None:
    with _client() as c:
        body = c.get("/api/v1/videos").json()
    by_id = {it["id"]: it for it in body["items"]}
    assert by_id["vid_a"]["channel_subscriber_count"] == 100
    assert by_id["vid_a"]["views_per_subscriber"] == 10000.0
    assert by_id["vid_a"]["is_outlier"] is True
    assert by_id["vid_b"]["is_outlier"] is False  # 0.5 ratio


def test_outlier_sort_orders_by_views_per_subscriber() -> None:
    with _client() as c:
        body = c.get("/api/v1/videos?sort_by=outlier_desc").json()
    assert [it["id"] for it in body["items"]] == ["vid_a", "vid_c", "vid_b"]


def test_enrichment_absent_leaves_ratio_null() -> None:
    with _client(enrich=False) as c:
        body = c.get("/api/v1/videos").json()
    assert body["items"][0]["views_per_subscriber"] is None
    assert body["items"][0]["is_outlier"] is False
