"""Niche opportunity score API route."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from youtube_trending.api.deps import get_score_niche_uc
from youtube_trending.api.schemas.niches import (
    ComponentsSchema,
    NicheScoreResponse,
    TopChannelSchema,
    TopVideoStatsSchema,
)
from youtube_trending.application.score_niche import ScoreNiche
from youtube_trending.domain.niche import NicheScore

router = APIRouter(tags=["niches"])


@router.get("/niches/score", response_model=NicheScoreResponse)
async def score_niche(
    q: str = Query(..., max_length=500),
    region: str | None = Query(default=None),
    language: str | None = Query(default=None),
    uc: ScoreNiche = Depends(get_score_niche_uc),
) -> NicheScoreResponse:
    return _to_response(await uc(query=q, region=region, language=language))


def _to_response(score: NicheScore) -> NicheScoreResponse:
    return NicheScoreResponse(
        query=score.query,
        region=score.region,
        language=score.language,
        n_results=score.n_results,
        total_results_youtube=score.total_results_youtube,
        score=score.score,
        verdict=score.verdict,
        # Flat mirrors of `components.*` — see `NicheScoreResponse` for the
        # rationale. Same numbers, surfaced at the root so the web client
        # doesn't have to drill into a nested object.
        demand=score.components.demand,
        supply_weakness=score.components.supply_weakness,
        monetization_potential=score.components.monetization_potential,
        components=ComponentsSchema(
            demand=score.components.demand,
            supply_weakness=score.components.supply_weakness,
            monetization_potential=score.components.monetization_potential,
        ),
        top_channels=[
            TopChannelSchema(
                id=str(channel.id),
                title=channel.title,
                subscriber_count=channel.subscriber_count,
                video_count_in_results=channel.video_count_in_results,
            )
            for channel in score.top_channels
        ],
        top_video_stats=TopVideoStatsSchema(
            median_views=score.top_video_stats.median_views,
            median_age_days=score.top_video_stats.median_age_days,
            median_views_per_day=score.top_video_stats.median_views_per_day,
            oldest_video_age_days=score.top_video_stats.oldest_video_age_days,
            newest_video_age_days=score.top_video_stats.newest_video_age_days,
        ),
        explanation=score.explanation,
    )


__all__ = ["router"]
