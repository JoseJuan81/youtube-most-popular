"""`GET /api/v1/videos` route (PRD §9.1)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import AfterValidator

from youtube_trending.api.deps import get_list_videos_uc
from youtube_trending.api.routes._video_mapper import to_video_response
from youtube_trending.api.schemas import (
    VideoListMetadata,
    VideosListResponse,
)
from youtube_trending.application import (
    ListTrendingVideos,
    SortBy,
    TrendingListResult,
    VideoDuration,
    VideoFormat,
)
from youtube_trending.domain.pagination import DEFAULT_PAGE_SIZE_MAX, page_count

router = APIRouter(tags=["videos"])


def _require_timezone(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("datetime must include a timezone offset")
    return value


AwareDatetime = Annotated[datetime, AfterValidator(_require_timezone)]


@router.get("/videos", response_model=VideosListResponse)
async def list_videos(
    region: str | None = Query(default=None, description="ISO 3166-1 alpha-2 region code."),
    language: str | None = Query(default=None, description="ISO 639-1 language code."),
    page: int = Query(default=1, description="1-based page index."),
    page_size: int = Query(
        default=25,
        description=f"Items per page (max {DEFAULT_PAGE_SIZE_MAX}).",
    ),
    sort_by: SortBy = Query(
        default="published_desc",
        description="Sort key. Default `published_desc` (most recent first).",
    ),
    channel_id: str | None = Query(
        default=None,
        description="YouTube channel id (24 chars, starts with 'UC'). Empty = no filter.",
    ),
    video_duration: VideoDuration = Query(
        default="any",
        description="Duration bucket: short (<4m), medium (4-20m), long (>20m), or any.",
    ),
    published_after: AwareDatetime | None = Query(
        default=None,
        description="Timezone-aware RFC 3339 / ISO 8601 lower publication bound.",
    ),
    published_before: AwareDatetime | None = Query(
        default=None,
        description="Timezone-aware RFC 3339 / ISO 8601 upper publication bound.",
    ),
    video_category_id: int | None = Query(
        default=None,
        ge=1,
        description="YouTube numeric videoCategoryId (e.g. 10=Music, 20=Gaming, 24=Entertainment).",
    ),
    view_count_min: int | None = Query(
        default=None, ge=0, description="Minimum view count (post-fetch filter)."
    ),
    view_count_max: int | None = Query(
        default=None, ge=0, description="Maximum view count (post-fetch filter)."
    ),
    video_format: VideoFormat = Query(
        default="any",
        description="Format bucket: `shorts` (<=60s), `long_form` (>60s), or `any`.",
    ),
    subscriber_min: int | None = Query(
        default=None, ge=0, description="Minimum channel subscribers (post-fetch)."
    ),
    subscriber_max: int | None = Query(
        default=None, ge=0, description="Maximum channel subscribers (post-fetch)."
    ),
    uc: ListTrendingVideos = Depends(get_list_videos_uc),
) -> VideosListResponse:
    """List trending videos for a region/language, ordered by `sort_by`."""
    result = await uc(
        region=region,
        language=language,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        channel_id=channel_id,
        video_duration=video_duration,
        published_after=published_after,
        published_before=published_before,
        video_category_id=video_category_id,
        view_count_min=view_count_min,
        view_count_max=view_count_max,
        video_format=video_format,
        subscriber_min=subscriber_min,
        subscriber_max=subscriber_max,
    )
    return _to_response(result, page=page, page_size=page_size)


def _to_response(
    result: TrendingListResult,
    *,
    page: int,
    page_size: int,
) -> VideosListResponse:
    items = [to_video_response(v) for v in result.videos]
    return VideosListResponse(
        items=items,
        page=page,
        page_size=page_size,
        total=result.total,
        total_pages=page_count(result.total, page_size),
        metadata=VideoListMetadata(
            region=result.region,
            language=result.language,
            fetched_at=result.fetched_at,
            cache_ttl_seconds=result.cache_ttl_seconds,
            source=result.source,
        ),
    )


__all__ = ["router"]
