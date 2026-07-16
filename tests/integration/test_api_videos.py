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
    # Sorted by view_count desc: vid_a > vid_b > vid_c.
    assert body["items"][0]["id"] == "vid_a"
    assert body["items"][0]["view_count"] == 1_000_000
    assert body["items"][2]["id"] == "vid_c"
    # Metadata
    assert body["metadata"]["region"] == "ES"
    assert body["metadata"]["language"] == "es"
    assert body["metadata"]["source"] == "youtube_data_api_v3"
    assert body["metadata"]["cache_ttl_seconds"] >= 1
    assert "fetched_at" in body["metadata"]
    # Repo was called once.
    assert len(fake_repo_from_app.calls) == 1


def test_video_includes_all_required_fields(client: TestClient) -> None:
    body = client.get("/api/v1/videos").json()
    item = body["items"][0]
    assert item["id"] == "vid_a"
    assert item["title"] == "Top video"
    assert item["channel_title"] == "channel_vid_a"
    assert item["channel_id"] == "UC_vid_a"
    assert item["thumbnail_url"] == "https://x/vid_a.jpg"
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


# ── pagination ─────────────────────────────────────────────────────────────


def test_pagination_returns_requested_page(client: TestClient) -> None:
    response = client.get("/api/v1/videos?page=1&page_size=2")
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 2
    assert body["page"] == 1
    assert body["page_size"] == 2


def test_pagination_past_last_page_returns_empty(client: TestClient) -> None:
    response = client.get("/api/v1/videos?page=10&page_size=2")
    assert response.status_code == 200
    assert response.json()["items"] == []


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


# ── domain error mapping ───────────────────────────────────────────────────


def _build_app_with_repo(repo: VideoRepository) -> tuple[FastAPI, TestClient]:
    """Build a fresh app whose `repo` is `repo` (so use cases bind to it)."""
    from youtube_trending.main import create_app

    app = create_app(state={"repo": repo})
    return app, TestClient(app)


def test_quota_exceeded_returns_503() -> None:
    class _QuotaRepo:
        async def fetch_trending(self, region, language, max_videos):
            raise YouTubeQuotaExceededError()

    app, _client = _build_app_with_repo(_QuotaRepo())
    with TestClient(app) as c:
        response = c.get("/api/v1/videos")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "YOUTUBE_QUOTA_EXCEEDED"


def test_api_key_missing_returns_503() -> None:
    class _NoKeyRepo:
        async def fetch_trending(self, region, language, max_videos):
            raise YouTubeApiKeyMissingError()

    app, _ = _build_app_with_repo(_NoKeyRepo())
    with TestClient(app) as c:
        response = c.get("/api/v1/videos")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "YOUTUBE_API_KEY_MISSING"


def test_network_error_returns_502() -> None:
    class _NetRepo:
        async def fetch_trending(self, region, language, max_videos):
            raise YouTubeNetworkError("connection reset")

    app, _ = _build_app_with_repo(_NetRepo())
    with TestClient(app) as c:
        response = c.get("/api/v1/videos")
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "YOUTUBE_NETWORK_ERROR"


def test_parse_error_returns_502() -> None:
    class _ParseRepo:
        async def fetch_trending(self, region, language, max_videos):
            raise YouTubeParseError("bad shape")

    app, _ = _build_app_with_repo(_ParseRepo())
    with TestClient(app) as c:
        response = c.get("/api/v1/videos")
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "YOUTUBE_PARSE_ERROR"
