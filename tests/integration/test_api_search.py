"""Integration tests for `GET /api/v1/videos/search`."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.integration.conftest import FakeVideoRepository
from youtube_trending.main import create_app
from youtube_trending.ports.video_repository import VideoRepository

# ── happy path ─────────────────────────────────────────────────────────────


def test_search_with_valid_query_returns_items(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.get("/api/v1/videos/search?q=pilates")
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 3
    # Metadata reflects search: `query` populated, default region/language.
    assert body["metadata"]["query"] == "pilates"
    assert body["metadata"]["region"] is None
    assert body["metadata"]["language"] == "es"
    # The repo was called exactly once with the query and (None, es).
    assert len(fake_repo_from_app.search_calls) == 1
    query, region, language, max_videos = fake_repo_from_app.search_calls[0]
    assert query == "pilates"
    assert region is None
    assert language == "es"
    assert max_videos > 0


def test_search_query_is_normalized_to_metadata_field(
    client: TestClient,
) -> None:
    """The route echoes the trimmed input as `metadata.query` — the
    `q.strip()` lets the UI display a tidy query even if the user typed
    leading/trailing whitespace."""
    response = client.get("/api/v1/videos/search?q=%20%20pilates%20%20")
    assert response.status_code == 200
    body = response.json()
    assert body["metadata"]["query"] == "pilates"


# ── validation errors ──────────────────────────────────────────────────────


def test_search_with_empty_query_rejected(client: TestClient) -> None:
    """`?q=` (empty) is rejected by the use case as INVALID_QUERY → 400."""
    response = client.get("/api/v1/videos/search?q=")
    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "INVALID_QUERY"


def test_search_with_whitespace_query_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/videos/search?q=%20%20%20")
    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "INVALID_QUERY"


def test_search_without_q_rejected(client: TestClient) -> None:
    """`q` is required by the route — FastAPI returns 422."""
    response = client.get("/api/v1/videos/search")
    assert response.status_code == 422


# ── region & language ──────────────────────────────────────────────────────


def test_search_respects_region_param(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.get("/api/v1/videos/search?q=pilates&region=US")
    assert response.status_code == 200
    body = response.json()
    assert body["metadata"]["region"] == "US"
    _, region, language, _ = fake_repo_from_app.search_calls[0]
    assert region == "US"
    assert language == "es"


def test_search_respects_language_param(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.get("/api/v1/videos/search?q=pilates&language=en")
    assert response.status_code == 200
    body = response.json()
    assert body["metadata"]["language"] == "en"
    _, _, language, _ = fake_repo_from_app.search_calls[0]
    assert language == "en"


def test_search_explicit_empty_region_means_global(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """`?region=` (empty) must be treated as global — same semantics as trending."""
    response = client.get("/api/v1/videos/search?q=pilates&region=")
    assert response.status_code == 200
    _, region, _, _ = fake_repo_from_app.search_calls[0]
    assert region is None


def test_search_invalid_region_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/videos/search?q=pilates&region=USA")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_REGION"


def test_search_invalid_language_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/videos/search?q=pilates&language=english")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_LANGUAGE"


# ── in_channel (post-fetch) filter ────────────────────────────────────────
# The previous name `channel_id` was renamed to make room for the new
# YouTube-native `channel_id` filter (search within a channel) — see the
# tests further down. The post-fetch filter is now exposed as `in_channel`.


def test_search_respects_in_channel_filter(
    client: TestClient,
) -> None:
    from tests.integration.conftest import SAMPLE_CHANNEL_IDS

    body = client.get(
        f"/api/v1/videos/search?q=pilates&in_channel={SAMPLE_CHANNEL_IDS['vid_a']}"
    ).json()
    assert [it["id"] for it in body["items"]] == ["vid_a"]
    assert body["total"] == 1


def test_search_in_channel_filter_with_unknown_id_returns_empty(
    client: TestClient,
) -> None:
    body = client.get("/api/v1/videos/search?q=pilates&in_channel=UCXXXXXXXXXXXXXXXXXXXXXX").json()
    assert body["items"] == []
    assert body["total"] == 0


def test_search_invalid_in_channel_id_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/videos/search?q=pilates&in_channel=not-a-channel-id")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_CHANNEL"


# ── pagination ─────────────────────────────────────────────────────────────


def test_search_supports_pagination(client: TestClient) -> None:
    response = client.get("/api/v1/videos/search?q=pilates&page=1&page_size=2")
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 2
    assert body["page"] == 1
    assert body["page_size"] == 2
    assert body["total"] == 3
    assert body["total_pages"] == 2


def test_search_pagination_past_last_page_returns_empty(client: TestClient) -> None:
    response = client.get("/api/v1/videos/search?q=pilates&page=10&page_size=2")
    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["total"] == 3


def test_search_invalid_page_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/videos/search?q=pilates&page=0")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_PAGE"


def test_search_invalid_page_size_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/videos/search?q=pilates&page_size=0")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_PAGE"


# ── sort_by ────────────────────────────────────────────────────────────────


def test_search_default_sort_is_published_desc(
    client: TestClient,
) -> None:
    """Without `?sort_by`, the published_desc ordering is used.

    The fixture has all three videos sharing `published_at=2024-01-01`, so
    the stable sort preserves their insertion order."""
    body = client.get("/api/v1/videos/search?q=pilates").json()
    assert [it["id"] for it in body["items"]] == ["vid_a", "vid_b", "vid_c"]


def test_search_supports_views_desc_sort(client: TestClient) -> None:
    """The fake repo returns canned view counts, so views_desc reorders the
    fixture by `view_count` descending (vid_a=1M, vid_b=500k, vid_c=100k).
    The point is to assert that the param is accepted AND produces real
    ordering — proving the search endpoint now exposes view counts."""
    body = client.get("/api/v1/videos/search?q=pilates&sort_by=views_desc").json()
    assert [it["id"] for it in body["items"]] == ["vid_a", "vid_b", "vid_c"]


def test_search_response_items_have_real_view_counts(client: TestClient) -> None:
    """Regression test for the bug where search results returned view_count=0
    because `search.list` does not include a `statistics` block. The fake
    repo's canned videos have non-zero views; the endpoint must surface
    them so the UI can render real numbers."""
    body = client.get("/api/v1/videos/search?q=pilates").json()
    for item in body["items"]:
        assert item["view_count"] > 0, f"video {item['id']} has view_count=0"


def test_search_sort_by_invalid_value_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/videos/search?q=pilates&sort_by=banana")
    assert response.status_code == 422


# ── caching ────────────────────────────────────────────────────────────────


def test_search_uses_cache_second_call_does_not_refetch(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    client.get("/api/v1/videos/search?q=pilates")
    client.get("/api/v1/videos/search?q=pilates")
    assert len(fake_repo_from_app.search_calls) == 1


def test_search_cache_key_normalizes_query_case_and_whitespace(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """Three queries that differ only in case/whitespace must hit the same
    cache bucket — one upstream call."""
    client.get("/api/v1/videos/search?q=Pilates")
    client.get("/api/v1/videos/search?q=pilates")
    client.get("/api/v1/videos/search?q=%20%20PILATES%20%20")
    assert len(fake_repo_from_app.search_calls) == 1
    # The repo was called once with the normalized form.
    query, _, _, _ = fake_repo_from_app.search_calls[0]
    assert query == "pilates"


def test_search_different_queries_have_separate_caches(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    client.get("/api/v1/videos/search?q=pilates")
    client.get("/api/v1/videos/search?q=espiritualidad")
    assert len(fake_repo_from_app.search_calls) == 2


def test_search_cache_uses_search_ttl() -> None:
    """`cache_ttl_seconds` in the response metadata reflects the search TTL,
    not the trending TTL (3600). The fake repo carries the default Settings,
    so the response must say 900."""
    repo = FakeVideoRepository()
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        body = c.get("/api/v1/videos/search?q=pilates").json()
    assert body["metadata"]["cache_ttl_seconds"] == 900


def test_search_cache_ttl_does_not_apply_to_trending_endpoint() -> None:
    """Sanity: the trending endpoint still uses the longer TTL (3600)."""
    repo = FakeVideoRepository()
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        trending_ttl = c.get("/api/v1/videos").json()["metadata"]["cache_ttl_seconds"]
        search_ttl = c.get("/api/v1/videos/search?q=pilates").json()["metadata"][
            "cache_ttl_seconds"
        ]
    assert trending_ttl == 3600
    assert search_ttl == 900
    assert trending_ttl != search_ttl


def test_search_in_channel_filter_shares_query_cache(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """Channel filter is post-fetch — must NOT trigger a repo refetch when
    only the channel filter changes."""
    from tests.integration.conftest import SAMPLE_CHANNEL_IDS

    client.get("/api/v1/videos/search?q=pilates")  # cache miss → 1 fetch
    client.get(
        f"/api/v1/videos/search?q=pilates&in_channel={SAMPLE_CHANNEL_IDS['vid_a']}"
    )  # cache hit
    assert len(fake_repo_from_app.search_calls) == 1


# ── unknown query returns empty list ───────────────────────────────────────


def test_search_with_unknown_query_returns_empty(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """When the underlying repo returns an empty list (e.g. no matches),
    the response is 200 with `items=[]` and `total=0`."""
    repo = FakeVideoRepository(videos=())  # empty fixture → no hits
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        response = c.get("/api/v1/videos/search?q=xyzzy")
    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["total"] == 0
    assert body["total_pages"] == 0


# ── response shape ─────────────────────────────────────────────────────────


def test_search_response_includes_query_in_metadata(client: TestClient) -> None:
    body = client.get("/api/v1/videos/search?q=pilates").json()
    assert "query" in body["metadata"]
    assert body["metadata"]["query"] == "pilates"
    assert body["metadata"]["source"] == "youtube_data_api_v3"


def test_search_response_includes_video_url(client: TestClient) -> None:
    body = client.get("/api/v1/videos/search?q=pilates").json()
    assert body["items"][0]["video_url"] == "https://www.youtube.com/watch?v=vid_a"


# ── domain error mapping ───────────────────────────────────────────────────


def _build_app_with_repo(repo: VideoRepository) -> tuple[FastAPI, TestClient]:
    """Build a fresh app whose `repo` is `repo` (so use cases bind to it)."""
    app = create_app(state={"repo": repo})
    return app, TestClient(app)


def test_search_quota_exceeded_returns_503() -> None:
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
            order=None,
            video_category_id=None,
        ):
            from youtube_trending.domain.errors import YouTubeQuotaExceededError

            raise YouTubeQuotaExceededError()

    app, _ = _build_app_with_repo(_QuotaRepo())
    with TestClient(app) as c:
        response = c.get("/api/v1/videos/search?q=pilates")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "YOUTUBE_QUOTA_EXCEEDED"


def test_search_api_key_missing_returns_503() -> None:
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
            order=None,
            video_category_id=None,
        ):
            from youtube_trending.domain.errors import YouTubeApiKeyMissingError

            raise YouTubeApiKeyMissingError()

    app, _ = _build_app_with_repo(_NoKeyRepo())
    with TestClient(app) as c:
        response = c.get("/api/v1/videos/search?q=pilates")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "YOUTUBE_API_KEY_MISSING"


def test_search_network_error_returns_502() -> None:
    class _NetRepo:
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
            order=None,
            video_category_id=None,
        ):
            from youtube_trending.domain.errors import YouTubeNetworkError

            raise YouTubeNetworkError("connection reset")

    app, _ = _build_app_with_repo(_NetRepo())
    with TestClient(app) as c:
        response = c.get("/api/v1/videos/search?q=pilates")
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "YOUTUBE_NETWORK_ERROR"


def test_search_parse_error_returns_502() -> None:
    class _ParseRepo:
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
            order=None,
            video_category_id=None,
        ):
            from youtube_trending.domain.errors import YouTubeParseError

            raise YouTubeParseError("bad shape")

    app, _ = _build_app_with_repo(_ParseRepo())
    with TestClient(app) as c:
        response = c.get("/api/v1/videos/search?q=pilates")
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "YOUTUBE_PARSE_ERROR"
