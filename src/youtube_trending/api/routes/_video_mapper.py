"""Shared domain `Video` -> `VideoResponse` mapper for the video routes.

Both `/videos` and `/videos/search` return the same item shape, so the
mapping (including the derived `is_outlier` flag) lives here once.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from youtube_trending.api.schemas import ThumbnailResponse, VideoResponse
from youtube_trending.application import OUTLIER_VIEWS_PER_SUBSCRIBER

if TYPE_CHECKING:
    from youtube_trending.domain.models import Video


def to_video_response(video: Video) -> VideoResponse:
    """Map a domain `Video` to its API response, computing the outlier flag."""
    vps = video.views_per_subscriber
    return VideoResponse(
        id=str(video.id),
        title=video.title,
        channel_title=video.channel_title,
        channel_id=str(video.channel_id),
        view_count=video.view_count,
        published_at=video.published_at,
        duration_seconds=video.duration_seconds,
        thumbnail=ThumbnailResponse(
            url=video.thumbnail.url,
            width=video.thumbnail.width,
            height=video.thumbnail.height,
        ),
        video_url=video.video_url,
        channel_subscriber_count=video.channel_subscriber_count,
        views_per_subscriber=vps,
        is_outlier=vps is not None and vps >= OUTLIER_VIEWS_PER_SUBSCRIBER,
    )


__all__ = ["to_video_response"]
