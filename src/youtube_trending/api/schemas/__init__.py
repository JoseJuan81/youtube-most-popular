"""Pydantic schemas (request/response DTOs) for the API."""

from __future__ import annotations

from youtube_trending.api.schemas.error import ErrorBody, ErrorEnvelope
from youtube_trending.api.schemas.health import HealthResponse
from youtube_trending.api.schemas.videos import (
    CacheRefreshResponse,
    VideoListMetadata,
    VideoResponse,
    VideosListResponse,
)

__all__ = [
    "CacheRefreshResponse",
    "ErrorBody",
    "ErrorEnvelope",
    "HealthResponse",
    "VideoListMetadata",
    "VideoResponse",
    "VideosListResponse",
]
