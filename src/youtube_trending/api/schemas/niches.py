"""Response schemas for niche opportunity scoring."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ComponentsSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    demand: float = Field(ge=0, le=100)
    supply_weakness: float = Field(ge=0, le=100)
    monetization_potential: float = Field(ge=0, le=100)


class TopChannelSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    subscriber_count: int | None = Field(default=None, ge=0)
    video_count_in_results: int = Field(ge=1)


class TopVideoStatsSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    median_views: int = Field(ge=0)
    median_age_days: int = Field(ge=0)
    median_views_per_day: int = Field(ge=0)
    oldest_video_age_days: int = Field(ge=0)
    newest_video_age_days: int = Field(ge=0)


class NicheScoreResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str
    region: str | None
    language: str
    n_results: int = Field(ge=0)
    total_results_youtube: int = Field(ge=0)
    score: int = Field(ge=0, le=100)
    verdict: Literal["EXPLOITABLE", "PROMISING", "CROWDED", "DEAD"]
    # Flat mirrors of `components.*` — exposed at the root because the web
    # client renders the three sub-scores directly on the card. Keeping
    # `components` too so API consumers that prefer nested access still
    # have it. Both shapes carry the same numbers; the mapper in
    # `routes/niches.py` is the single source of truth.
    demand: float = Field(ge=0, le=100)
    supply_weakness: float = Field(ge=0, le=100)
    monetization_potential: float = Field(ge=0, le=100)
    components: ComponentsSchema
    top_channels: list[TopChannelSchema]
    top_video_stats: TopVideoStatsSchema
    explanation: str


__all__ = [
    "ComponentsSchema",
    "NicheScoreResponse",
    "TopChannelSchema",
    "TopVideoStatsSchema",
]
