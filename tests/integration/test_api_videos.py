"""Integration tests for `GET /api/v1/videos`."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.integration.conftest import FakeVideoRepository
from youtube_trending.domain.errors import (
    YouTubeApiKeyMissingError,
    YouTubeNetworkError,
    YouTubeParseError,
    YouTubeQuotaExceededError,
)
from youtube_trending.ports.video_repository import VideoRepository

# ── happy path ─────────────────────────────────────────────────────────────


def test_lists_videos_with_default_region_language(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.get("/api/v1/videos")
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 3
    # Sorted by published_at desc (the default); all fixture items share the
    # same date so the stable sort preserves their insertion order.
    assert body["items"][0]["id"] == "vid_a"
    assert body["items"][2]["id"] == "vid_c"
    # Metadata: no `region` query param ⇒ global (None), default language `es`.
    assert body["metadata"]["region"] is None
    assert body["metadata"]["language"] == "es"
    assert body["metadata"]["source"] == "youtube_data_api_v3"
    assert body["metadata"]["cache_ttl_seconds"] >= 1
    assert "fetched_at" in body["metadata"]
    # Repo was called once (cache miss for the (None, es) bucket).
    assert len(fake_repo_from_app.calls) == 1
    # The repo received the `None` region unaltered.
    region, language, _ = fake_repo_from_app.calls[0]
    assert region is None
    assert language == "es"


def test_video_includes_all_required_fields(client: TestClient) -> None:
    from tests.integration.conftest import SAMPLE_CHANNEL_IDS

    body = client.get("/api/v1/videos").json()
    item = body["items"][0]
    assert item["id"] == "vid_a"
    assert item["title"] == "Top video"
    assert item["channel_title"] == "channel_vid_a"
    assert item["channel_id"] == SAMPLE_CHANNEL_IDS["vid_a"]
    assert item["thumbnail"]["url"] == "https://x/vid_a.jpg"
    assert item["thumbnail"]["width"] == 320
    assert item["thumbnail"]["height"] == 180
    assert item["video_url"] == "https://www.youtube.com/watch?v=vid_a"


def test_custom_region_and_language_passed_to_repo(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.get("/api/v1/videos?region=US&language=en")
    assert response.status_code == 200
    region, language, _ = fake_repo_from_app.calls[0]
    assert region == "US"
    assert language == "en"
    assert response.json()["metadata"]["region"] == "US"
    assert response.json()["metadata"]["language"] == "en"


def test_explicit_empty_region_means_global(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """`?region=` (empty) must be treated as global trending, NOT as the
    configured default. The repo receives `None` for `region`."""
    response = client.get("/api/v1/videos?region=")
    assert response.status_code == 200
    body = response.json()
    assert body["metadata"]["region"] is None
    region, language, _ = fake_repo_from_app.calls[0]
    assert region is None
    assert language == "es"


def test_global_and_specific_region_have_distinct_caches(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """A (None, es) request and an (ES, es) request must hit the repo twice
    — they're separate cache buckets, so the global view is not a fallback."""
    client.get("/api/v1/videos")  # (None, es)
    client.get("/api/v1/videos?region=ES")  # (ES, es)
    assert len(fake_repo_from_app.calls) == 2


# ── channel filter ─────────────────────────────────────────────────────────


def test_channel_filter_returns_only_matching_videos(
    client: TestClient,
) -> None:
    from tests.integration.conftest import SAMPLE_CHANNEL_IDS

    body = client.get(f"/api/v1/videos?channel_id={SAMPLE_CHANNEL_IDS['vid_a']}").json()
    assert [it["id"] for it in body["items"]] == ["vid_a"]
    # The fixture has 3 distinct channels; the filter must shrink `total` and
    # `total_pages` to reflect only vid_a's channel.
    assert body["total"] == 1
    assert body["total_pages"] == 1


def test_channel_filter_with_unknown_id_returns_empty(
    client: TestClient,
) -> None:
    body = client.get(
        "/api/v1/videos?channel_id=UCXXXXXXXXXXXXXXXXXXXXXX"
    ).json()
    assert body["items"] == []
    assert body["total"] == 0
    assert body["total_pages"] == 0


def test_invalid_channel_id_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/videos?channel_id=not-a-channel-id")
    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "INVALID_CHANNEL"
    assert "not-a-channel-id" in body["error"]["message"]


def test_channel_filter_shares_region_cache(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """Channel filter is post-fetch — must NOT trigger a repo refetch when
    only the channel filter changes."""
    from tests.integration.conftest import SAMPLE_CHANNEL_IDS

    client.get("/api/v1/videos?region=US")  # cache miss → 1 fetch
    client.get(f"/api/v1/videos?region=US&channel_id={SAMPLE_CHANNEL_IDS['vid_a']}")  # cache hit
    assert len(fake_repo_from_app.calls) == 1


# ── pagination ─────────────────────────────────────────────────────────────


def test_pagination_returns_requested_page(client: TestClient) -> None:
    response = client.get("/api/v1/videos?page=1&page_size=2")
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 2
    assert body["page"] == 1
    assert body["page_size"] == 2
    # `total` reflects the full universe (3 fixture items), not the page slice.
    assert body["total"] == 3
    assert body["total_pages"] == 2


def test_pagination_page2_returns_remaining_items(client: TestClient) -> None:
    """Page 2 over a 3-item universe with page_size=2 must return 1 item
    distinct from page 1, and `total`/`total_pages` must stay stable."""
    page1 = client.get("/api/v1/videos?page=1&page_size=2").json()
    page2 = client.get("/api/v1/videos?page=2&page_size=2").json()
    assert len(page1["items"]) == 2
    assert len(page2["items"]) == 1
    assert page2["page"] == 2
    assert page2["total"] == 3
    assert page2["total_pages"] == 2
    # Items on page 2 must not be a duplicate of page 1.
    page1_ids = {it["id"] for it in page1["items"]}
    page2_ids = {it["id"] for it in page2["items"]}
    assert page1_ids.isdisjoint(page2_ids)


def test_pagination_past_last_page_returns_empty(client: TestClient) -> None:
    response = client.get("/api/v1/videos?page=10&page_size=2")
    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["total"] == 3
    assert body["total_pages"] == 2


def test_invalid_page_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/videos?page=0")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_PAGE"


def test_invalid_page_size_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/videos?page_size=0")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_PAGE"


def test_page_size_above_max_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/videos?page_size=51")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_PAGE"


# ── validation errors ──────────────────────────────────────────────────────


def test_invalid_region_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/videos?region=USA")
    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "INVALID_REGION"
    assert "USA" in body["error"]["message"]


def test_invalid_language_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/videos?language=english")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_LANGUAGE"


# ── caching ────────────────────────────────────────────────────────────────


def test_second_call_hits_cache_not_repo(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    client.get("/api/v1/videos")
    # The second call should not hit the repo (cache is fresh).
    client.get("/api/v1/videos")
    assert len(fake_repo_from_app.calls) == 1


def test_cache_ttl_zero_forces_refetch_each_time(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """When the use case's TTL is 0, every cache entry is stale.

    The use case default uses `settings.cache_ttl_seconds` which is >= 1,
    so we use a separate path: call `cache_refresh` to invalidate.
    """
    client.get("/api/v1/videos")
    client.post("/api/v1/cache/refresh")
    client.get("/api/v1/videos")
    assert len(fake_repo_from_app.calls) == 2


# ── sort_by ────────────────────────────────────────────────────────────────


def test_sort_by_default_is_published_desc() -> None:
    """Without `?sort_by`, the response reflects the published_desc order.

    The fixture has all three videos sharing `published_at=2024-01-01`, so the
    stable sort preserves their original (insertion) order. The point of the
    test is to assert that the param is accepted with its default.
    """
    from youtube_trending.main import create_app

    repo = FakeVideoRepository()
    with TestClient(create_app(state={"repo": repo})) as c:
        body = c.get("/api/v1/videos").json()
    assert [it["id"] for it in body["items"]] == ["vid_a", "vid_b", "vid_c"]


def test_sort_by_published_desc_vs_views_desc() -> None:
    """With videos that have distinct view counts AND distinct publish dates,
    the two sorts must produce different orderings."""
    from datetime import UTC, datetime

    from youtube_trending.domain.models import (
        ChannelId,
        Thumbnail,
        Video,
        VideoId,
    )
    from youtube_trending.main import create_app

    # Most-viewed video is OLDEST; second-most-viewed is NEWEST.
    # views_desc → [most_views, second, third]
    # published_desc → [newest, mid, oldest]
    videos = (
        Video(
            id=VideoId("old_top"),
            title="t",
            channel_title="c",
            channel_id=ChannelId("UC_old_top"),
            view_count=1_000_000,
            published_at=datetime(2024, 1, 1, tzinfo=UTC),
            thumbnail=Thumbnail(url="x", width=1, height=1),
        ),
        Video(
            id=VideoId("new_mid"),
            title="t",
            channel_title="c",
            channel_id=ChannelId("UC_new_mid"),
            view_count=500_000,
            published_at=datetime(2024, 6, 1, tzinfo=UTC),
            thumbnail=Thumbnail(url="x", width=1, height=1),
        ),
        Video(
            id=VideoId("newest_low"),
            title="t",
            channel_title="c",
            channel_id=ChannelId("UC_newest_low"),
            view_count=100_000,
            published_at=datetime(2024, 12, 1, tzinfo=UTC),
            thumbnail=Thumbnail(url="x", width=1, height=1),
        ),
    )
    repo = FakeVideoRepository(videos=videos)

    with TestClient(create_app(state={"repo": repo})) as c:
        by_views = c.get("/api/v1/videos?sort_by=views_desc").json()
        by_published = c.get("/api/v1/videos?sort_by=published_desc").json()

    assert [it["id"] for it in by_views["items"]] == ["old_top", "new_mid", "newest_low"]
    assert [it["id"] for it in by_published["items"]] == [
        "newest_low",
        "new_mid",
        "old_top",
    ]


def test_sort_by_invalid_value_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/videos?sort_by=banana")
    assert response.status_code == 422  # FastAPI Literal validation


# ── domain error mapping ───────────────────────────────────────────────────


def _build_app_with_repo(repo: VideoRepository) -> tuple[FastAPI, TestClient]:
    """Build a fresh app whose `repo` is `repo` (so use cases bind to it)."""
    from youtube_trending.main import create_app

    app = create_app(state={"repo": repo})
    return app, TestClient(app)


def test_quota_exceeded_returns_503() -> None:
    class _QuotaRepo:
        async def fetch_trending(self, region, language, max_videos, *, video_category_id=None):
            raise YouTubeQuotaExceededError()

    app, _client = _build_app_with_repo(_QuotaRepo())
    with TestClient(app) as c:
        response = c.get("/api/v1/videos")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "YOUTUBE_QUOTA_EXCEEDED"


def test_api_key_missing_returns_503() -> None:
    class _NoKeyRepo:
        async def fetch_trending(self, region, language, max_videos, *, video_category_id=None):
            raise YouTubeApiKeyMissingError()

    app, _ = _build_app_with_repo(_NoKeyRepo())
    with TestClient(app) as c:
        response = c.get("/api/v1/videos")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "YOUTUBE_API_KEY_MISSING"


def test_network_error_returns_502() -> None:
    class _NetRepo:
        async def fetch_trending(self, region, language, max_videos, *, video_category_id=None):
            raise YouTubeNetworkError("connection reset")

    app, _ = _build_app_with_repo(_NetRepo())
    with TestClient(app) as c:
        response = c.get("/api/v1/videos")
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "YOUTUBE_NETWORK_ERROR"


def test_parse_error_returns_502() -> None:
    class _ParseRepo:
        async def fetch_trending(self, region, language, max_videos, *, video_category_id=None):
            raise YouTubeParseError("bad shape")

    app, _ = _build_app_with_repo(_ParseRepo())
    with TestClient(app) as c:
        response = c.get("/api/v1/videos")
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "YOUTUBE_PARSE_ERROR"
