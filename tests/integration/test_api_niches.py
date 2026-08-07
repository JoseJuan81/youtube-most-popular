"""Integration tests for `GET /api/v1/niches/score` — endpoint surface.

Tests for the formula behavior (verdicts, sub-score math) live in
`test_api_niches_formula.py` so this file stays under the 300 LOC cap.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from tests.integration.conftest import (
    FakeVideoRepository,
    make_video,
)
from youtube_trending.main import create_app


def _now() -> datetime:
    """Stable reference time used by `now=` in fake scoring paths."""
    return datetime(2026, 7, 17, tzinfo=UTC)


# ── happy path ─────────────────────────────────────────────────────────────


def test_returns_score_for_valid_query(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """A canned payload (3 items, 35K totalResults) produces a populated
    response shape mirroring the schema."""
    response = client.get("/api/v1/niches/score?q=pilates")
    assert response.status_code == 200
    body = response.json()
    # Top-level fields per `NicheScoreResponse`.
    for field in (
        "query",
        "region",
        "language",
        "n_results",
        "total_results_youtube",
        "score",
        "verdict",
        "components",
        "top_channels",
        "top_video_stats",
        "explanation",
    ):
        assert field in body, f"missing field: {field}"
    assert body["query"] == "pilates"
    assert body["region"] is None
    assert body["language"] == "es"
    assert body["n_results"] == 3
    assert body["total_results_youtube"] == 35_000
    assert body["verdict"] in {"EXPLOITABLE", "PROMISING", "CROWDED", "DEAD"}
    # Flat sub-scores mirror the nested `components` block. The web client
    # reads from the root; both shapes must stay in sync (mapper is the
    # single source of truth — see `routes/niches.py:_to_response`).
    for c in ("demand", "supply_weakness", "monetization_potential"):
        assert c in body, f"missing flat field: {c}"
        assert body[c] == body["components"][c], f"flat/nested mismatch for {c}"
    # Top-video stats block has every required field.
    stats = body["top_video_stats"]
    for s in (
        "median_views",
        "median_age_days",
        "median_views_per_day",
        "oldest_video_age_days",
        "newest_video_age_days",
    ):
        assert s in stats
    # Explanation is a non-empty Spanish string.
    assert isinstance(body["explanation"], str)
    assert body["explanation"]
    # The repo was called once with the expected query args.
    assert len(fake_repo_from_app.scoring_calls) == 1
    query, region, language, max_videos = fake_repo_from_app.scoring_calls[0]
    assert query == "pilates"
    assert region is None
    assert language == "es"
    assert max_videos > 0


# ── empty results ─────────────────────────────────────────────────────────


def test_empty_results_returns_dead() -> None:
    """An empty fake payload → score 0, verdict DEAD, n_results 0.
    The monetization component still reflects the keyword match (so the
    explanation has something to say), but no supply-side data exists."""
    repo = FakeVideoRepository(videos=(), total_search_results=0)
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        body = c.get("/api/v1/niches/score?q=pilates").json()
    assert body["score"] == 0
    assert body["verdict"] == "DEAD"
    assert body["n_results"] == 0
    assert body["top_video_stats"]["median_views"] == 0
    assert body["top_video_stats"]["median_views_per_day"] == 0
    assert body["top_channels"] == []


# ── channel-stats enrichment ──────────────────────────────────────────────


def test_top_channels_carry_subscriber_counts(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """Each top channel in the response carries the `subscriber_count`
    from the fake repo's `channel_stats` table — proves the
    `ScoreNiche → GetChannelStats → fetch_channel_stats` chain is wired
    end-to-end (not just the `videos.list` call)."""
    body = client.get("/api/v1/niches/score?q=pilates").json()
    assert body["top_channels"], "expected at least one top channel"
    for ch in body["top_channels"]:
        assert ch["subscriber_count"] is not None, (
            f"subscriber_count should not be null for {ch['id']}; "
            f"if it is, channel-stats enrichment is not running."
        )
        # The fake derives subscriber_count from the channel fixture's
        # `view_count` field, which we control. Spot-check the mapping
        # round-tripped correctly.
        assert ch["subscriber_count"] > 0
    # And the repo was hit exactly once with the search slice's channels
    # (not with every channel in the default fixture).
    assert len(fake_repo_from_app.channel_stats_calls) == 1
    requested_ids = {str(cid) for cid in fake_repo_from_app.channel_stats_calls[0]}
    assert len(requested_ids) > 0


def test_top_channels_null_when_stats_unavailable(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """If the fake repo's channel_stats table is empty (so the channel
    can't be enriched), `subscriber_count` falls back to `null` — the
    UI renders "Suscriptores ocultos" — instead of crashing the score."""
    fake_repo_from_app.channel_stats = ()
    body = client.get("/api/v1/niches/score?q=pilates").json()
    assert body["top_channels"]
    for ch in body["top_channels"]:
        assert ch["subscriber_count"] is None


# ── validation ─────────────────────────────────────────────────────────────


def test_invalid_query_returns_invalid_query_error(client: TestClient) -> None:
    """`?q=` (empty) is rejected by the use case → 400 INVALID_QUERY."""
    response = client.get("/api/v1/niches/score?q=")
    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "INVALID_QUERY"


def test_whitespace_query_returns_invalid_query_error(client: TestClient) -> None:
    """`?q=%20%20%20` (whitespace only) — the use case normalizes, finds
    the result empty, and rejects."""
    response = client.get("/api/v1/niches/score?q=%20%20%20")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_QUERY"


def test_q_is_required(client: TestClient) -> None:
    """Without `?q=...`, FastAPI returns 422 (Query is `...`-required)."""
    response = client.get("/api/v1/niches/score")
    assert response.status_code == 422


# ── caching ────────────────────────────────────────────────────────────────


def test_caches_results(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """Two calls with the same query return the cached value —
    `fetch_search_for_scoring` is invoked only once."""
    client.get("/api/v1/niches/score?q=pilates")
    client.get("/api/v1/niches/score?q=pilates")
    assert len(fake_repo_from_app.scoring_calls) == 1


def test_different_queries_have_separate_caches(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """Distinct queries hit distinct cache buckets — one repo call each."""
    client.get("/api/v1/niches/score?q=pilates")
    client.get("/api/v1/niches/score?q=cripto")
    assert len(fake_repo_from_app.scoring_calls) == 2


# ── region / language forwarding ──────────────────────────────────────────


def test_region_and_language_forwarded_to_repo(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.get("/api/v1/niches/score?q=pilates&region=US&language=en")
    assert response.status_code == 200
    body = response.json()
    assert body["region"] == "US"
    assert body["language"] == "en"
    _, region, language, _ = fake_repo_from_app.scoring_calls[0]
    assert region == "US"
    assert language == "en"


def test_invalid_region_returns_400(client: TestClient) -> None:
    response = client.get("/api/v1/niches/score?q=pilates&region=USA")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_REGION"


def test_invalid_language_returns_400(client: TestClient) -> None:
    response = client.get("/api/v1/niches/score?q=pilates&language=english")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_LANGUAGE"


# ── score bounds ──────────────────────────────────────────────────────────


def test_score_is_clamped_0_to_100() -> None:
    """Across extreme fixture shapes, `score` must always satisfy
    `0 <= score <= 100`. Three fixtures spanning the spectrum: empty,
    saturated supply, and a moderate one."""
    # 1) Empty fixture → score 0.
    repo = FakeVideoRepository(videos=(), total_search_results=0)
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        score = c.get("/api/v1/niches/score?q=pilates").json()["score"]
    assert 0 <= score <= 100

    # 2) Saturated supply, high demand, low monetization — pushes the
    #    blend down but the formula is clamped at 0.
    recent = _now() - timedelta(days=1)
    hot = tuple(make_video(id_=f"sat_{i}", views=10_000_000) for i in range(5))
    hot = tuple(
        v.__class__(
            id=v.id,
            title=v.title,
            channel_title=v.channel_title,
            channel_id=v.channel_id,
            view_count=v.view_count,
            published_at=recent,
            thumbnail=v.thumbnail,
        )
        for v in hot
    )
    repo = FakeVideoRepository(videos=hot, total_search_results=5_000_000)
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        score = c.get("/api/v1/niches/score?q=musica").json()["score"]
    assert 0 <= score <= 100

    # 3) Very low supply, high demand, finance bucket — pushes the blend
    #    up but the formula is clamped at 100.
    old = _now() - timedelta(days=365)
    cold = tuple(make_video(id_=f"cold_{i}", views=10) for i in range(5))
    cold = tuple(
        v.__class__(
            id=v.id,
            title=v.title,
            channel_title=v.channel_title,
            channel_id=v.channel_id,
            view_count=v.view_count,
            published_at=old,
            thumbnail=v.thumbnail,
        )
        for v in cold
    )
    repo = FakeVideoRepository(videos=cold, total_search_results=2_000_000)
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        score = c.get("/api/v1/niches/score?q=cripto").json()["score"]
    assert 0 <= score <= 100
