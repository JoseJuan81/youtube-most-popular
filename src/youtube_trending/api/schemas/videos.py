"""Pydantic schemas for the /videos and /channels endpoints (PRD 9.1-9.3)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ThumbnailResponse(BaseModel):
    """Thumbnail as returned by the API. Mirrors the domain `Thumbnail` value object."""

    model_config = ConfigDict(extra="forbid")

    url: str = Field(description="URL to the best available thumbnail.")
    # YouTube occasionally omits width/height in the API response; we coerce to 0
    # in the parser, so the wire format accepts it rather than rejecting the item.
    width: int = Field(ge=0, description="Pixel width (0 if unknown).")
    height: int = Field(ge=0, description="Pixel height (0 if unknown).")


class VideoResponse(BaseModel):
    """A single video as returned by the API."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="11-char YouTube video id.")
    title: str
    channel_title: str
    channel_id: str
    view_count: int = Field(description="Views at the moment the snapshot was taken.")
    published_at: datetime
    duration_seconds: int | None = Field(
        default=None,
        ge=0,
        description="Video duration in seconds (None when unavailable).",
    )
    thumbnail: ThumbnailResponse
    video_url: str = Field(description="Canonical watch URL on YouTube.")
    channel_subscriber_count: int | None = Field(
        default=None,
        ge=0,
        description="Subscriber count of the owning channel (None if unknown/hidden).",
    )
    views_per_subscriber: float | None = Field(
        default=None,
        ge=0,
        description="Views divided by channel subscribers - the replicability signal.",
    )
    is_outlier: bool = Field(
        default=False,
        description="True when views_per_subscriber meets the outlier threshold.",
    )


class VideoListMetadata(BaseModel):
    """Metadata about the snapshot returned alongside `items`."""

    model_config = ConfigDict(extra="forbid")

    # `None` means global trending (no `regionCode` was sent to YouTube).
    region: str | None
    language: str
    fetched_at: datetime = Field(description="When the upstream snapshot was fetched.")
    cache_ttl_seconds: int = Field(description="TTL applied to the cache entry.")
    source: str = Field(default="youtube_data_api_v3", description="Provenance tag.")
    # `None` for trending, the query string for search — lets the UI tell
    # the two responses apart without inferring from `source` alone.
    query: str | None = Field(
        default=None,
        description="Search query (None for trending).",
    )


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
    # `None` means global (no region filter was applied during refresh).
    region: str | None
    language: str


# ── channel schemas ──────────────────────────────────────────────────────


class ChannelResponse(BaseModel):
    """A single channel as returned by the API."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(description="24-char YouTube channel id.")
    title: str
    description: str
    thumbnail: ThumbnailResponse
    published_at: datetime = Field(description="When the channel was created.")
    # `None` if the upstream `channels.list?part=statistics` call did not
    # return data for this channel (rare; partial enrichment is graceful).
    subscriber_count: int | None = Field(
        default=None,
        description="Subscriber count at the moment the snapshot was taken.",
    )
    video_count: int | None = Field(
        default=None,
        description="Public video count at the moment the snapshot was taken.",
    )
    custom_url: str | None = Field(
        default=None,
        description="YouTube custom handle (e.g. `@channelname`), if any.",
    )
    channel_url: str = Field(description="Canonical channel URL on YouTube.")


class ChannelListMetadata(BaseModel):
    """Metadata about a channel-search snapshot."""

    model_config = ConfigDict(extra="forbid")

    region: str | None
    language: str
    fetched_at: datetime
    cache_ttl_seconds: int
    source: str = Field(default="youtube_data_api_v3")
    query: str = Field(description="Echo of the search query that produced this snapshot.")


class ChannelsListResponse(BaseModel):
    """Response body for `GET /api/v1/channels/search`."""

    model_config = ConfigDict(extra="forbid")

    items: list[ChannelResponse]
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=50)
    total: int = Field(ge=0)
    total_pages: int = Field(ge=0)
    metadata: ChannelListMetadata


__all__ = [
    "CacheRefreshResponse",
    "ChannelListMetadata",
    "ChannelResponse",
    "ChannelsListResponse",
    "ThumbnailResponse",
    "VideoListMetadata",
    "VideoResponse",
    "VideosListResponse",
]
