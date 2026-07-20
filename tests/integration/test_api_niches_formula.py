"""Integration tests for the niche-score formula behavior.

The endpoint shape, validation, and caching live in `test_api_niches.py`.
This file exercises the verdicts and component sub-scores that the
`score_niche` use case computes from the repo payload.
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


def _republish(
    videos: tuple, *, when: datetime
) -> tuple:
    """Return a new tuple of videos with `published_at=when`.

    `make_video` hardcodes `2024-01-01`; the niche formula divides by
    `(now - published_at)` so the per-day view rate changes by an order
    of magnitude between a 30-day-old video and a 5-year-old one. We
    rebuild each Video through its own class so the slot-based dataclass
    keeps a clean instance."""
    return tuple(
        v.__class__(
            id=v.id,
            title=v.title,
            channel_title=v.channel_title,
            channel_id=v.channel_id,
            view_count=v.view_count,
            published_at=when,
            thumbnail=v.thumbnail,
        )
        for v in videos
    )


# ── verdicts ───────────────────────────────────────────────────────────────


def test_exploitable_verdict_for_weak_competition() -> None:
    """Low view counts on the top-N videos → supply_weakness close to 100,
    score >= 75, verdict EXPLOITABLE.

    The blend weights are 0.35 demand + 0.40 supply_weakness + 0.25
    monetization, so to clear the EXPLOITABLE threshold (>=75) we need
    all three signals to be high — we use a finance keyword
    (monetization 90), 100K totalResults (demand ~ 67), and tiny
    views-per-day (weakness ~ 100)."""
    # Each video has 100 views; ~2.5 years old → ~0.1 views/day.
    old_date = _now() - timedelta(days=900)
    videos = tuple(make_video(id_=f"weak_{i}", views=100) for i in range(5))
    videos = _republish(videos, when=old_date)
    # 100K totalResults → demand ~ 67.
    repo = FakeVideoRepository(videos=videos, total_search_results=100_000)
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        body = c.get("/api/v1/niches/score?q=cripto").json()
    assert body["score"] >= 75
    assert body["verdict"] == "EXPLOITABLE"


def test_crowded_verdict_for_strong_competition() -> None:
    """Very high view counts + recent dates → median vpd saturates, supply
    weakness close to 0, score < 55, verdict in {CROWDED, DEAD}.

    We pick the music bucket (monetization=20) to push the weighted blend
    down: 0.35*demand + 0.40*0 + 0.25*20 = 0.35*d + 5. With demand ~ 66
    (1e5 total) → ~ 28 → DEAD. We assert the upper bound, not the exact
    bucket, to avoid coupling the test to demand-component rounding.
    """
    recent_date = _now() - timedelta(days=1)
    videos = tuple(make_video(id_=f"hot_{i}", views=500_000) for i in range(5))
    videos = _republish(videos, when=recent_date)
    # Saturated demand (1M totalResults) for a strong signal.
    repo = FakeVideoRepository(videos=videos, total_search_results=1_000_000)
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        body = c.get("/api/v1/niches/score?q=musica").json()
    # Saturated supply: weakness is 0.
    assert body["components"]["supply_weakness"] == 0.0
    # Score must be in the CROWDED or DEAD bucket (< 55).
    assert body["verdict"] in {"CROWDED", "DEAD"}


# ── component sub-scores ───────────────────────────────────────────────────


def test_demand_component_scales_with_total_results() -> None:
    """`components.demand` tracks `log10(totalResults) / log10(1M) * 100`
    (per `demand_component` in the domain layer)."""
    for total_results, expected in (
        (10_000, 33.33),
        (100_000, 66.67),
        (1_000_000, 100.0),
    ):
        repo = FakeVideoRepository(total_search_results=total_results)
        app = create_app(state={"repo": repo})
        with TestClient(app) as c:
            body = c.get("/api/v1/niches/score?q=pilates").json()
        # `demand` is rounded to 2 dp in the response.
        assert body["components"]["demand"] == round(expected, 2)


def test_supply_weakness_inverts_median_views_per_day() -> None:
    """`supply_weakness` is the inverse of `supply_strength_pct`: low vpd
    → near 100; high vpd → near 0.
    """
    # 1) All videos: 10 views / 30 days = ~0 vpd → weakness should be 100.
    old_date = _now() - timedelta(days=30)
    low_vpd_videos = tuple(make_video(id_=f"lo_{i}", views=10) for i in range(5))
    low_vpd_videos = _republish(low_vpd_videos, when=old_date)
    repo = FakeVideoRepository(videos=low_vpd_videos, total_search_results=1_000)
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        body = c.get("/api/v1/niches/score?q=cosas").json()
    assert body["components"]["supply_weakness"] == 100.0

    # 2) All videos: 200_000 views / 1 day = 200_000 vpd → saturated → 0.
    recent_date = _now() - timedelta(days=1)
    high_vpd_videos = tuple(
        make_video(id_=f"hi_{i}", views=200_000) for i in range(5)
    )
    high_vpd_videos = _republish(high_vpd_videos, when=recent_date)
    repo = FakeVideoRepository(videos=high_vpd_videos, total_search_results=1_000)
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        body = c.get("/api/v1/niches/score?q=cosas").json()
    assert body["components"]["supply_weakness"] == 0.0


def test_monetization_heuristic_matches_keyword_categories() -> None:
    """Three queries land in three distinct buckets of the keyword table:
    finance → 90, salud → 60, music → 20. Asserting the absolute
    values (not just ranges) keeps the test honest — drift in the
    keyword table is a bug worth catching."""
    # Finance bucket (cripto → 90).
    repo = FakeVideoRepository()
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        body = c.get("/api/v1/niches/score?q=cripto").json()
    assert body["components"]["monetization_potential"] == 90.0

    # Salud bucket (meditacion → 60).
    repo = FakeVideoRepository()
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        body = c.get("/api/v1/niches/score?q=meditacion").json()
    assert body["components"]["monetization_potential"] == 60.0

    # Music bucket (musica → 20).
    repo = FakeVideoRepository()
    app = create_app(state={"repo": repo})
    with TestClient(app) as c:
        body = c.get("/api/v1/niches/score?q=musica").json()
    assert body["components"]["monetization_potential"] == 20.0
