"""Integration tests for `GET /api/v1/channels/search`."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.integration.conftest import FakeVideoRepository, make_channel
from youtube_trending.main import create_app
from youtube_trending.ports.video_repository import VideoRepository


def test_channels_search_with_valid_query_returns_items(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.get("/api/v1/channels/search?q=meditacion")
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 3
    # Metadata echoes the query.
    assert body["metadata"]["query"] == "meditacion"
    assert body["metadata"]["region"] is None
    assert body["metadata"]["language"] == "es"
    # The repo was called exactly once with the expected args.
    assert len(fake_repo_from_app.channel_search_calls) == 1
    query, region, language, max_results = fake_repo_from_app.channel_search_calls[0]
    assert query == "meditacion"
    assert region is None
    assert language == "es"
    assert max_results > 0


def test_channels_search_empty_query_triggers_popular_mode(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """`?q=` (empty value) falls into popular mode and returns channels."""
    response = client.get("/api/v1/channels/search?q=")
    assert response.status_code == 200
    assert fake_repo_from_app.channel_search_order_calls[-1] == "viewCount"


def test_channels_search_whitespace_query_triggers_popular_mode(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """Whitespace-only `q` normalizes to empty and falls into popular mode."""
    response = client.get("/api/v1/channels/search?q=%20%20%20")
    assert response.status_code == 200
    # The use case forwards `order=viewCount` to the adapter in popular mode.
    assert fake_repo_from_app.channel_search_order_calls[-1] == "viewCount"


def test_channels_search_empty_q_triggers_popular_mode(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """`q` is optional now: missing it returns popular channels."""
    response = client.get("/api/v1/channels/search")
    assert response.status_code == 200
    assert fake_repo_from_app.channel_search_order_calls[-1] == "viewCount"


def test_channels_search_respects_region_param(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.get("/api/v1/channels/search?q=futbol&region=US")
    assert response.status_code == 200
    body = response.json()
    assert body["metadata"]["region"] == "US"
    _, region, _, _ = fake_repo_from_app.channel_search_calls[0]
    assert region == "US"


def test_channels_search_invalid_region_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/channels/search?q=futbol&region=USA")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_REGION"


def test_channels_search_invalid_language_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/channels/search?q=futbol&language=english")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_LANGUAGE"


def test_channels_search_uses_cache_second_call_does_not_refetch(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    client.get("/api/v1/channels/search?q=meditacion")
    client.get("/api/v1/channels/search?q=meditacion")
    assert len(fake_repo_from_app.channel_search_calls) == 1


def test_channels_search_supports_pagination(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.get("/api/v1/channels/search?q=meditacion&page=1&page_size=2")
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 2
    assert body["page"] == 1
    assert body["page_size"] == 2
    assert body["total"] == 3
    assert body["total_pages"] == 2


def test_channels_search_pagination_past_last_page_returns_empty(
    client: TestClient,
) -> None:
    response = client.get("/api/v1/channels/search?q=meditacion&page=10&page_size=2")
    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["total"] == 3


def test_channels_search_response_items_have_subscriber_and_video_counts(
    client: TestClient,
) -> None:
    """The fake repo returns canned channels with non-zero subscriber / video
    counts. The endpoint must surface them so the UI can render real numbers."""
    channels = (
        make_channel(stub="ch_one", subscribers=5_000, videos=42),
        make_channel(stub="ch_two", subscribers=10_000, videos=100),
    )
    repo = FakeVideoRepository(channels=channels)
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        body = c.get("/api/v1/channels/search?q=anything").json()
    assert len(body["items"]) == 2
    for item in body["items"]:
        assert item["subscriber_count"] is not None and item["subscriber_count"] > 0
        assert item["video_count"] is not None and item["video_count"] > 0
        assert item["channel_url"].startswith("https://www.youtube.com/")


def test_channels_search_response_includes_channel_url(client: TestClient) -> None:
    body = client.get("/api/v1/channels/search?q=meditacion").json()
    first = body["items"][0]
    assert first["channel_url"].startswith("https://www.youtube.com/")
    assert "channel_" in first["channel_url"] or first["id"] in first["channel_url"]


def test_channels_search_unknown_query_returns_empty(
    client: TestClient,
) -> None:
    """An empty channels fixture → 200 with `items=[]`."""
    repo = FakeVideoRepository(channels=())
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        response = c.get("/api/v1/channels/search?q=zzznothingmatches")
    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["total"] == 0


# ── domain error mapping ──────────────────────────────────────────────────


def _build_app_with_repo(repo: VideoRepository) -> tuple[FastAPI, TestClient]:
    app = create_app(state={"repo": repo})
    return app, TestClient(app)


def test_channels_search_quota_exceeded_returns_503() -> None:
    class _QuotaRepo:
        async def fetch_trending(self, region, language, max_videos):
            raise NotImplementedError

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
        ):
            raise NotImplementedError

        async def fetch_channels(
            self,
            query,
            region,
            language,
            max_results,
            *,
            topic_id=None,
            order=None,
        ):
            from youtube_trending.domain.errors import YouTubeQuotaExceededError

            raise YouTubeQuotaExceededError()

    app, _ = _build_app_with_repo(_QuotaRepo())
    with TestClient(app) as c:
        response = c.get("/api/v1/channels/search?q=foo")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "YOUTUBE_QUOTA_EXCEEDED"


def test_channels_search_api_key_missing_returns_503() -> None:
    class _NoKeyRepo:
        async def fetch_trending(self, region, language, max_videos):
            raise NotImplementedError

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
        ):
            raise NotImplementedError

        async def fetch_channels(
            self,
            query,
            region,
            language,
            max_results,
            *,
            topic_id=None,
            order=None,
        ):
            from youtube_trending.domain.errors import YouTubeApiKeyMissingError

            raise YouTubeApiKeyMissingError()

    app, _ = _build_app_with_repo(_NoKeyRepo())
    with TestClient(app) as c:
        response = c.get("/api/v1/channels/search?q=foo")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "YOUTUBE_API_KEY_MISSING"


# ── topic_id filter ──────────────────────────────────────────────────────


def test_channels_search_topic_id_forwards_to_repo(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """`?topic_id=/m/05zjc` is forwarded to the adapter as `topic_id`."""
    response = client.get("/api/v1/channels/search?q=gaming&topic_id=/m/05zjc")
    assert response.status_code == 200
    assert len(fake_repo_from_app.channel_search_topic_calls) == 1
    assert fake_repo_from_app.channel_search_topic_calls[0] == "/m/05zjc"


def test_channels_search_topic_id_omitted_sends_none(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """Without `?topic_id=...`, the adapter sees `None` (no upstream filter)."""
    response = client.get("/api/v1/channels/search?q=meditacion")
    assert response.status_code == 200
    assert fake_repo_from_app.channel_search_topic_calls[0] is None


def test_channels_search_topic_id_invalid_rejected(client: TestClient) -> None:
    """A topic id that doesn't start with `/` (e.g. `garbage`) fails the
    `parse_topic_id` shape check and is rejected as 400 INVALID_TOPIC.
    NOTE: `?q=` is empty so it would raise `INVALID_QUERY` first — we
    use a non-empty `q` to isolate the topic validation."""
    response = client.get("/api/v1/channels/search?q=gaming&topic_id=garbage")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_TOPIC"


def test_channels_search_topic_id_with_one_segment_rejected(
    client: TestClient,
) -> None:
    """A leading `/` alone (e.g. `/m`) lacks a second segment — also rejected."""
    response = client.get("/api/v1/channels/search?q=gaming&topic_id=/m")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_TOPIC"


def test_channels_search_topic_id_uses_separate_cache_bucket(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """Two queries with different topic ids hit distinct cache buckets.

    Note: the `q` query is dropped before reaching the repo because it's
    empty/whitespace — it raises `INVALID_QUERY` first. We deliberately
    use a non-empty query and assert at the bucket boundary instead."""
    response_a = client.get("/api/v1/channels/search?q=gaming&topic_id=/m/05zjc")
    response_b = client.get("/api/v1/channels/search?q=gaming&topic_id=/m/04rlf")
    assert response_a.status_code == 200
    assert response_b.status_code == 200
    assert len(fake_repo_from_app.channel_search_calls) == 2