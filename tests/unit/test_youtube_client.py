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
    assert params["part"] == "snippet,statistics"
    assert params["chart"] == "mostPopular"
    assert params["regionCode"] == "US"
    assert params["relevanceLanguage"] == "en"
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
                    "thumbnails": {
                        "default": {"url": "https://x/d.jpg", "width": 1, "height": 1}
                    },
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
    adapter = YouTubeHttpAdapter(
        client=http_client, settings=settings, logger=fake_logger
    )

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
