"""Pydantic schemas (request/response DTOs) for the API."""

from __future__ import annotations

from youtube_trending.api.schemas.channel_stats import (
    ChannelStatsListResponse,
    ChannelStatsResponse,
)
from youtube_trending.api.schemas.error import ErrorBody, ErrorEnvelope
from youtube_trending.api.schemas.health import HealthResponse
from youtube_trending.api.schemas.niches import NicheScoreResponse
from youtube_trending.api.schemas.videos import (
    CacheRefreshResponse,
    ChannelListMetadata,
    ChannelResponse,
    ChannelsListResponse,
    ThumbnailResponse,
    VideoListMetadata,
    VideoResponse,
    VideosListResponse,
)

__all__ = [
    "CacheRefreshResponse",
    "ChannelListMetadata",
    "ChannelResponse",
    "ChannelStatsListResponse",
    "ChannelStatsResponse",
    "ChannelsListResponse",
    "ErrorBody",
    "ErrorEnvelope",
    "HealthResponse",
    "NicheScoreResponse",
    "ThumbnailResponse",
    "VideoListMetadata",
    "VideoResponse",
    "VideosListResponse",
]
