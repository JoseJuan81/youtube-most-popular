"""Response schemas for channel statistics."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ChannelStatsResponse(BaseModel):
    """Full statistics and derived ratios for one channel."""

    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    custom_url: str | None = None
    thumbnail_url: str
    subscriber_count: int | None = Field(default=None, ge=0)
    video_count: int = Field(ge=0)
    view_count: int = Field(ge=0)
    hidden_subscriber_count: bool
    created_at: datetime
    country: str | None = None
    avg_views_per_video: float | None = Field(default=None, ge=0)
    views_per_subscriber: float | None = Field(default=None, ge=0)


class ChannelStatsListResponse(BaseModel):
    """Batch channel-statistics response."""

    model_config = ConfigDict(extra="forbid")

    channels: list[ChannelStatsResponse]


__all__ = ["ChannelStatsListResponse", "ChannelStatsResponse"]
