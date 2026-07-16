"""Pydantic schemas for the /videos endpoints (PRD §9.1, §9.2)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class VideoResponse(BaseModel):
    """A single video as returned by the API."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="11-char YouTube video id.")
    title: str
    channel_title: str
    channel_id: str
    view_count: int = Field(description="Views at the moment the snapshot was taken.")
    published_at: datetime
    thumbnail_url: str = Field(description="URL to the best available thumbnail.")
    video_url: str = Field(description="Canonical watch URL on YouTube.")


class VideoListMetadata(BaseModel):
    """Metadata about the snapshot returned alongside `items`."""

    model_config = ConfigDict(extra="forbid")

    region: str
    language: str
    fetched_at: datetime = Field(description="When the upstream snapshot was fetched.")
    cache_ttl_seconds: int = Field(description="TTL applied to the cache entry.")
    source: str = Field(default="youtube_data_api_v3", description="Provenance tag.")


class VideosListResponse(BaseModel):
    """Response body for `GET /api/v1/videos`."""

    model_config = ConfigDict(extra="forbid")

    items: list[VideoResponse]
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=50)
    total: int = Field(ge=0)
    total_pages: int = Field(ge=0)
    metadata: VideoListMetadata


class CacheRefreshResponse(BaseModel):
    """Response body for `POST /api/v1/cache/refresh`."""

    model_config = ConfigDict(extra="forbid")

    items_refreshed: int = Field(ge=0)
    fetched_at: datetime
    region: str
    language: str


__all__ = [
    "CacheRefreshResponse",
    "VideoListMetadata",
    "VideoResponse",
    "VideosListResponse",
]
