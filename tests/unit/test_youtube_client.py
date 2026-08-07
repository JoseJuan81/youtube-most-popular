"""Unit tests for YouTubeHttpAdapter.

httpx is mocked with `respx`. The SUT accepts an externally owned
`AsyncClient`, so we wire one up and intercept its calls.
"""

from __future__ import annotations

from typing import Any

import httpx
import pytest
import respx

from youtube_trending.adapters.youtube.client import (
    PER_PAGE,
    YOUTUBE_API_BASE,
    YouTubeHttpAdapter,
)
from youtube_trending.config import Settings
from youtube_trending.domain.errors import (
    YouTubeApiKeyMissingError,
    YouTubeNetworkError,
    YouTubeParseError,
    YouTubeQuotaExceededError,
)
from youtube_trending.domain.models import Language, Region
from youtube_trending.ports.logger import Logger


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("YOUTUBE_API_KEY", "test-key-1234")
    return Settings()


@pytest.fixture
def http_client() -> httpx.AsyncClient:
    return httpx.AsyncClient()


@pytest.fixture
def adapter(
    http_client: httpx.AsyncClient,
    settings: Settings,
    fake_logger: Logger,
) -> YouTubeHttpAdapter:
    return YouTubeHttpAdapter(
        client=http_client,
        settings=settings,
        logger=fake_logger,
    )


# ── guards ─────────────────────────────────────────────────────────────────


async def test_raises_when_api_key_missing(
    http_client: httpx.AsyncClient, fake_logger: Logger
) -> None:
    adapter = YouTubeHttpAdapter(
        client=http_client,
        settings=Settings(_env_file=None),
        logger=fake_logger,
    )
    with pytest.raises(YouTubeApiKeyMissingError):
        await adapter.fetch_trending(Region("US"), Language("en"), 5)


async def test_returns_empty_when_max_videos_zero(adapter: YouTubeHttpAdapter) -> None:
    result = await adapter.fetch_trending(Region("US"), Language("en"), 0)
    assert result == []


# ── happy path: single page ────────────────────────────────────────────────


async def test_fetch_trending_single_page(
    adapter: YouTubeHttpAdapter, youtube_trending_response: dict[str, Any]
) -> None:
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        mock.get("/videos").respond(200, json=youtube_trending_response)
        result = await adapter.fetch_trending(Region("ES"), Language("es"), 2)

    assert len(result) == 2
    assert str(result[0].id) == "dQw4w9WgXcQ"
    assert result[1].view_count == 275_000_000


async def test_request_includes_required_params(
    adapter: YouTubeHttpAdapter, youtube_trending_response: dict[str, Any]
) -> None:
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        route = mock.get("/videos").respond(200, json=youtube_trending_response)
        await adapter.fetch_trending(Region("US"), Language("en"), 5)

    assert route.called
    request = route.calls[0].request
    params = dict(request.url.params)
    assert params["part"] == "snippet,statistics,contentDetails"
    assert params["chart"] == "mostPopular"
    assert params["regionCode"] == "US"
    # `videos.list?chart=mostPopular` ignores `relevanceLanguage`; the
    # trending-language filter is applied post-fetch on
    # `snippet.defaultAudioLanguage`. See `ListTrendingVideos._filter_by_language`.
    assert "relevanceLanguage" not in params
    assert params["maxResults"] == str(PER_PAGE)
    assert params["key"] == "test-key-1234"


# ── pagination ─────────────────────────────────────────────────────────────


async def test_paginates_with_next_page_token(
    adapter: YouTubeHttpAdapter, youtube_trending_response: dict[str, Any]
) -> None:
    page2 = {
        "items": [
            {
                "id": "page2vid",
                "snippet": {
                    "publishedAt": "2024-01-01T00:00:00Z",
                    "channelId": "UC_x",
                    "title": "page 2",
                    "channelTitle": "ch",
                    "thumbnails": {"default": {"url": "https://x/d.jpg", "width": 1, "height": 1}},
                },
                "statistics": {"viewCount": "10"},
            }
        ],
        "nextPageToken": "CAUQAA",
    }
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        mock.get("/videos").mock(
            side_effect=[
                httpx.Response(200, json=youtube_trending_response),
                httpx.Response(200, json=page2),
            ]
        )
        # Ask for more than one page can return (PER_PAGE = 50) so the
        # client follows `nextPageToken`.
        result = await adapter.fetch_trending(Region("ES"), Language("es"), 75)

    assert len(result) == 3
    assert str(result[2].id) == "page2vid"


async def test_stops_when_enough_videos_collected(
    adapter: YouTubeHttpAdapter, youtube_trending_response: dict[str, Any]
) -> None:
    """If max_videos < PER_PAGE, we should not request a second page."""
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        route = mock.get("/videos").respond(200, json=youtube_trending_response)
        result = await adapter.fetch_trending(Region("ES"), Language("es"), 1)

    assert len(result) == 1
    assert route.call_count == 1


async def test_no_next_page_token_stops_pagination(
    adapter: YouTubeHttpAdapter, youtube_trending_response: dict[str, Any]
) -> None:
    payload = {**youtube_trending_response, "nextPageToken": ""}
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        route = mock.get("/videos").respond(200, json=payload)
        result = await adapter.fetch_trending(Region("ES"), Language("es"), 50)

    assert len(result) == 2
    assert route.call_count == 1


async def test_respects_youtube_fetch_pages_limit(
    monkeypatch: pytest.MonkeyPatch,
    http_client: httpx.AsyncClient,
    fake_logger: Logger,
    youtube_trending_response: dict[str, Any],
) -> None:
    monkeypatch.setenv("YOUTUBE_API_KEY", "test-key")
    monkeypatch.setenv("YOUTUBE_FETCH_PAGES", "1")
    settings = Settings()
    adapter = YouTubeHttpAdapter(client=http_client, settings=settings, logger=fake_logger)

    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        route = mock.get("/videos").respond(200, json=youtube_trending_response)
        await adapter.fetch_trending(Region("ES"), Language("es"), 999)

    assert route.call_count == 1


# ── error mapping ──────────────────────────────────────────────────────────


async def test_quota_exceeded_raises_domain_error(adapter: YouTubeHttpAdapter) -> None:
    body = {
        "error": {
            "code": 403,
            "message": "Quota exceeded",
            "errors": [{"reason": "quotaExceeded", "domain": "youtube.quota"}],
        }
    }
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        mock.get("/videos").respond(403, json=body)
        with pytest.raises(YouTubeQuotaExceededError):
            await adapter.fetch_trending(Region("US"), Language("en"), 5)


async def test_403_without_quota_raises_network_error(
    adapter: YouTubeHttpAdapter,
) -> None:
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        mock.get("/videos").respond(403, text="forbidden")
        with pytest.raises(YouTubeNetworkError, match="HTTP 403"):
            await adapter.fetch_trending(Region("US"), Language("en"), 5)


async def test_500_raises_network_error(adapter: YouTubeHttpAdapter) -> None:
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        mock.get("/videos").respond(500, text="boom")
        with pytest.raises(YouTubeNetworkError, match="HTTP 500"):
            await adapter.fetch_trending(Region("US"), Language("en"), 5)


async def test_400_raises_network_error(adapter: YouTubeHttpAdapter) -> None:
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        mock.get("/videos").respond(400, text="bad request")
        with pytest.raises(YouTubeNetworkError, match="HTTP 400"):
            await adapter.fetch_trending(Region("US"), Language("en"), 5)


async def test_network_error_on_connect_exception(
    adapter: YouTubeHttpAdapter,
) -> None:
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        mock.get("/videos").mock(side_effect=httpx.ConnectError("nope"))
        with pytest.raises(YouTubeNetworkError, match="nope"):
            await adapter.fetch_trending(Region("US"), Language("en"), 5)


async def test_invalid_json_raises_parse_error(adapter: YouTubeHttpAdapter) -> None:
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        mock.get("/videos").respond(200, content=b"not json at all")
        with pytest.raises(YouTubeParseError, match="not valid JSON"):
            await adapter.fetch_trending(Region("US"), Language("en"), 5)


async def test_json_object_required_for_payload(
    adapter: YouTubeHttpAdapter,
) -> None:
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        mock.get("/videos").respond(200, json=["just", "a", "list"])
        with pytest.raises(YouTubeParseError, match="not a JSON object"):
            await adapter.fetch_trending(Region("US"), Language("en"), 5)


async def test_unparseable_items_raise_parse_error(
    adapter: YouTubeHttpAdapter,
) -> None:
    """If items is missing, the parser raises — the client must surface it."""
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        mock.get("/videos").respond(200, json={"kind": "youtube#videoListResponse"})
        with pytest.raises(YouTubeParseError, match="'items' is missing"):
            await adapter.fetch_trending(Region("US"), Language("en"), 5)


# ── fetch_search: two-step flow ────────────────────────────────────────────
# search.list omits statistics, so the adapter follows up with
# `videos.list?part=statistics&id=...` to populate view_count.

_CHANNEL_ID = "UC" + "x" * 22  # 24 chars, valid channel id shape


def _build_search_item(*, video_id: str) -> dict[str, Any]:
    return {
        "id": {"kind": "youtube#video", "videoId": video_id},
        "snippet": {
            "title": "A video",
            "channelId": _CHANNEL_ID,
            "channelTitle": "Channel",
            "publishedAt": "2024-05-01T10:00:00Z",
            "thumbnails": {"high": {"url": f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"}},
        },
    }


def _build_statistics_response(view_counts: dict[str, int]) -> dict[str, Any]:
    return {
        "items": [
            {"id": vid, "statistics": {"viewCount": str(c)}} for vid, c in view_counts.items()
        ]
    }


async def test_fetch_search_calls_search_list_then_statistics(
    adapter: YouTubeHttpAdapter,
) -> None:
    search_payload = {
        "items": [_build_search_item(video_id="vid1"), _build_search_item(video_id="vid2")]
    }
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        search_route = mock.get("/search").respond(200, json=search_payload)
        stats_route = mock.get("/videos").respond(
            200, json=_build_statistics_response({"vid1": 100, "vid2": 200})
        )
        await adapter.fetch_search("pilates", None, Language("es"), 10)

    assert search_route.called
    assert stats_route.called
    search_params = dict(search_route.calls[0].request.url.params)
    assert search_params["q"] == "pilates"
    assert search_params["part"] == "snippet"
    stats_params = dict(stats_route.calls[0].request.url.params)
    assert stats_params["part"] == "statistics"
    assert set(stats_params["id"].split(",")) == {"vid1", "vid2"}


async def test_fetch_search_merges_view_counts_into_videos(
    adapter: YouTubeHttpAdapter,
) -> None:
    search_payload = {
        "items": [_build_search_item(video_id="vid1"), _build_search_item(video_id="vid2")]
    }
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        mock.get("/search").respond(200, json=search_payload)
        mock.get("/videos").respond(
            200, json=_build_statistics_response({"vid1": 1_234, "vid2": 5_678})
        )
        result = await adapter.fetch_search("pilates", None, Language("es"), 10)

    assert {str(v.id): v.view_count for v in result} == {"vid1": 1_234, "vid2": 5_678}


async def test_fetch_search_missing_stats_id_falls_back_to_zero(
    adapter: YouTubeHttpAdapter,
) -> None:
    """Stats response omits the id → view_count falls back to 0."""
    search_payload = {"items": [_build_search_item(video_id="vid1")]}
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        mock.get("/search").respond(200, json=search_payload)
        mock.get("/videos").respond(200, json={"items": []})
        result = await adapter.fetch_search("pilates", None, Language("es"), 10)

    assert len(result) == 1
    assert result[0].view_count == 0


async def test_fetch_search_skips_statistics_call_when_no_results(
    adapter: YouTubeHttpAdapter,
) -> None:
    """Empty search result → no follow-up call (no ids to look up)."""
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        search_route = mock.get("/search").respond(200, json={"items": []})
        result = await adapter.fetch_search("nothingmatches", None, Language("es"), 10)

    assert result == []
    assert search_route.called
    # No `/videos` route registered → any call would raise. Confirms the
    # adapter short-circuits when there are no ids to enrich.


async def test_fetch_search_propagates_quota_error_from_statistics(
    adapter: YouTubeHttpAdapter,
) -> None:
    body = {
        "error": {
            "code": 403,
            "message": "Quota exceeded",
            "errors": [{"reason": "quotaExceeded", "domain": "youtube.quota"}],
        }
    }
    search_payload = {"items": [_build_search_item(video_id="vid1")]}
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        mock.get("/search").respond(200, json=search_payload)
        mock.get("/videos").respond(403, json=body)
        with pytest.raises(YouTubeQuotaExceededError):
            await adapter.fetch_search("pilates", None, Language("es"), 10)


async def test_fetch_search_propagates_network_error_from_statistics(
    adapter: YouTubeHttpAdapter,
) -> None:
    search_payload = {"items": [_build_search_item(video_id="vid1")]}
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        mock.get("/search").respond(200, json=search_payload)
        mock.get("/videos").mock(side_effect=httpx.ConnectError("boom"))
        with pytest.raises(YouTubeNetworkError, match="boom"):
            await adapter.fetch_search("pilates", None, Language("es"), 10)


async def test_fetch_search_with_max_videos_zero_returns_empty(adapter: YouTubeHttpAdapter) -> None:
    assert await adapter.fetch_search("pilates", None, Language("es"), 0) == []


async def test_fetch_search_uses_single_batch_for_25_ids(
    adapter: YouTubeHttpAdapter,
) -> None:
    """All ids go in one call — search.list returns ≤50 per page."""
    search_payload = {"items": [_build_search_item(video_id=f"vid{i:02d}") for i in range(25)]}
    stats_payload = _build_statistics_response({f"vid{i:02d}": 100 for i in range(25)})
    with respx.mock(base_url=YOUTUBE_API_BASE) as mock:
        mock.get("/search").respond(200, json=search_payload)
        stats_route = mock.get("/videos").respond(200, json=stats_payload)
        result = await adapter.fetch_search("pilates", None, Language("es"), 25)

    assert len(result) == 25
    assert all(v.view_count == 100 for v in result)
    assert stats_route.call_count == 1
