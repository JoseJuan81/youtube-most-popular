"""Integration tests for `GET /api/v1/channels/stats`."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi.testclient import TestClient

from tests.integration.conftest import (
    FakeVideoRepository,
    _make_channel_id,
)
from youtube_trending.domain.channel_stats import ChannelStats
from youtube_trending.domain.models import (
    ChannelId,
)
from youtube_trending.main import create_app


def _make_stats(
    *,
    stub: str,
    view_count: int = 10_000,
    subscriber_count: int | None = 100,
    video_count: int = 10,
    hidden: bool = False,
) -> ChannelStats:
    """Build a ChannelStats with explicit numeric inputs (the FakeVideoRepository
    default uses canned values, which makes ratio assertions brittle)."""
    return ChannelStats(
        id=ChannelId(_make_channel_id(stub)),
        title=f"ch_{stub}",
        custom_url=f"@{stub}",
        thumbnail_url=f"https://x/{stub}.jpg",
        subscriber_count=subscriber_count,
        video_count=video_count,
        view_count=view_count,
        hidden_subscriber_count=hidden,
        created_at=datetime(2024, 1, 1, tzinfo=UTC),
        country="ES",
        avg_views_per_video=(
            view_count / video_count if video_count else None
        ),
        views_per_subscriber=(
            view_count / subscriber_count if subscriber_count else None
        ),
    )


# ── happy path ─────────────────────────────────────────────────────────────


def test_returns_stats_for_valid_ids(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """Pass 2 valid ids; response shape mirrors the schema, both ids present.

    The fake repo's default `channel_stats` are keyed by `ch_<vid_id>` ids,
    so we build the request id list from the same derivation rather than
    from `SAMPLE_CHANNEL_IDS` (which keys sample channels by video id)."""
    id_a = _make_channel_id("ch_vid_a")
    id_b = _make_channel_id("ch_vid_b")
    response = client.get(f"/api/v1/channels/stats?ids={id_a},{id_b}")
    assert response.status_code == 200
    body = response.json()
    assert "channels" in body
    assert len(body["channels"]) == 2
    expected_ids = {id_a, id_b}
    returned_ids = {ch["id"] for ch in body["channels"]}
    assert returned_ids == expected_ids
    # Spot-check one channel's populated fields.
    first = body["channels"][0]
    for field in (
        "id",
        "title",
        "thumbnail_url",
        "subscriber_count",
        "video_count",
        "view_count",
        "hidden_subscriber_count",
        "created_at",
        "country",
        "avg_views_per_video",
        "views_per_subscriber",
    ):
        assert field in first, f"missing field: {field}"
    # Repo was called once with the requested id tuple.
    assert len(fake_repo_from_app.channel_stats_calls) == 1
    requested = {str(cid) for cid in fake_repo_from_app.channel_stats_calls[0]}
    assert requested == expected_ids


def test_returns_empty_list_for_no_ids(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """`?ids=` (empty) is treated as 'no ids requested' — empty channels list,
    200 OK, and the repo is NOT called (early return)."""
    response = client.get("/api/v1/channels/stats?ids=")
    assert response.status_code == 200
    assert response.json() == {"channels": []}
    assert fake_repo_from_app.channel_stats_calls == []


# ── validation ─────────────────────────────────────────────────────────────


def test_rejects_malformed_id_with_invalid_channel_error(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """`?ids=foo` is rejected by `parse_channel_id` → 400 INVALID_CHANNEL."""
    response = client.get("/api/v1/channels/stats?ids=foo")
    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "INVALID_CHANNEL"
    # The malformed value is surfaced in the error envelope's details.
    assert body["error"]["details"]["value"] == "foo"


# ── derived ratios ─────────────────────────────────────────────────────────


def test_hidden_subscriber_count_returns_null() -> None:
    """When `hidden_subscriber_count=true`, the response surfaces
    `subscriber_count=null` and `views_per_subscriber=null` (you can't
    compute a per-subscriber ratio without the count)."""
    stats = (_make_stats(stub="hidden_one", hidden=True, subscriber_count=None),)
    repo = FakeVideoRepository(channel_stats=stats)
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        body = c.get(f"/api/v1/channels/stats?ids={stats[0].id}").json()
    assert len(body["channels"]) == 1
    channel = body["channels"][0]
    assert channel["hidden_subscriber_count"] is True
    assert channel["subscriber_count"] is None
    assert channel["views_per_subscriber"] is None


def test_computes_avg_views_per_video() -> None:
    """`avg_views_per_video = view_count / video_count` (1000/10 = 100.0)."""
    stats = (_make_stats(stub="ratio_a", view_count=1000, video_count=10),)
    repo = FakeVideoRepository(channel_stats=stats)
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        body = c.get(f"/api/v1/channels/stats?ids={stats[0].id}").json()
    assert body["channels"][0]["avg_views_per_video"] == 100.0


def test_computes_views_per_subscriber() -> None:
    """`views_per_subscriber = view_count / subscriber_count` (1000/20 = 50.0)."""
    stats = (_make_stats(stub="ratio_b", view_count=1000, subscriber_count=20),)
    repo = FakeVideoRepository(channel_stats=stats)
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        body = c.get(f"/api/v1/channels/stats?ids={stats[0].id}").json()
    assert body["channels"][0]["views_per_subscriber"] == 50.0


def test_handles_zero_video_count() -> None:
    """`video_count=0` must NOT divide by zero — `avg_views_per_video` is null."""
    stats = (_make_stats(stub="zero_videos", view_count=1000, video_count=0),)
    repo = FakeVideoRepository(channel_stats=stats)
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        body = c.get(f"/api/v1/channels/stats?ids={stats[0].id}").json()
    assert body["channels"][0]["video_count"] == 0
    assert body["channels"][0]["avg_views_per_video"] is None


# ── caching ────────────────────────────────────────────────────────────────


def test_caches_results(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """Two calls with the same id hit the repo exactly once."""
    ids = _make_channel_id("ch_vid_a")
    client.get(f"/api/v1/channels/stats?ids={ids}")
    client.get(f"/api/v1/channels/stats?ids={ids}")
    assert len(fake_repo_from_app.channel_stats_calls) == 1


def test_caches_results_independent_of_request_order(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """`?ids=A,B` and `?ids=B,A` are the same cache bucket — the second
    call must NOT hit the repo a second time."""
    id_a = _make_channel_id("ch_vid_a")
    id_b = _make_channel_id("ch_vid_b")
    client.get(f"/api/v1/channels/stats?ids={id_a},{id_b}")
    client.get(f"/api/v1/channels/stats?ids={id_b},{id_a}")
    assert len(fake_repo_from_app.channel_stats_calls) == 1


# ── response shape ─────────────────────────────────────────────────────────


def test_unknown_id_returns_empty_channels_list() -> None:
    """An id YouTube doesn't recognise is silently dropped — the use case
    returns fewer entries than were requested. With only one requested id
    and the fake repo containing zero matching stats, the response is empty."""
    stats = (_make_stats(stub="known"),)
    repo = FakeVideoRepository(channel_stats=stats)
    app = create_app(state={"repo": repo})
    # An id that doesn't match any canned ChannelStats.
    unknown_id = _make_channel_id("zzz_unknown_zzz_zzz")
    with TestClient(app) as c:
        body = c.get(f"/api/v1/channels/stats?ids={unknown_id}").json()
    assert body == {"channels": []}


# ── domain error mapping ──────────────────────────────────────────────────


def test_quota_exceeded_returns_503() -> None:
    """`fetch_channel_stats` raising `YouTubeQuotaExceededError` → 503."""

    class _QuotaRepo:
        async def fetch_trending(self, region, language, max_videos):
            raise NotImplementedError

        async def fetch_search(self, *args, **kwargs):
            raise NotImplementedError

        async def fetch_channels(self, *args, **kwargs):
            raise NotImplementedError

        async def fetch_channel_stats(self, ids):
            from youtube_trending.domain.errors import YouTubeQuotaExceededError
            raise YouTubeQuotaExceededError()

        async def fetch_search_for_scoring(self, *args, **kwargs):
            raise NotImplementedError

    app = create_app(state={"repo": _QuotaRepo()})
    with TestClient(app) as c:
        response = c.get(
            f"/api/v1/channels/stats?ids={_make_channel_id('ch_vid_a')}"
        )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "YOUTUBE_QUOTA_EXCEEDED"
