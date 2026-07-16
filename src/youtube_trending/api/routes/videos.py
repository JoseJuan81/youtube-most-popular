"""`GET /api/v1/videos` route (PRD §9.1)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from youtube_trending.api.deps import get_list_videos_uc
from youtube_trending.api.schemas import VideoListMetadata, VideoResponse, VideosListResponse
from youtube_trending.application import ListTrendingVideos, TrendingListResult
from youtube_trending.domain.pagination import DEFAULT_PAGE_SIZE_MAX, page_count

router = APIRouter(tags=["videos"])


@router.get("/videos", response_model=VideosListResponse)
async def list_videos(
    region: str | None = Query(default=None, description="ISO 3166-1 alpha-2 region code."),
    language: str | None = Query(default=None, description="ISO 639-1 language code."),
    page: int = Query(default=1, description="1-based page index."),
    page_size: int = Query(
        default=25,
        description=f"Items per page (max {DEFAULT_PAGE_SIZE_MAX}).",
    ),
    uc: ListTrendingVideos = Depends(get_list_videos_uc),
) -> VideosListResponse:
    """List trending videos for a region/language, ordered by view_count desc."""
    result = await uc(region=region, language=language, page=page, page_size=page_size)
    return _to_response(result, page=page, page_size=page_size)


def _to_response(
    result: TrendingListResult,
    *,
    page: int,
    page_size: int,
) -> VideosListResponse:
    items = [
        VideoResponse(
            id=str(v.id),
            title=v.title,
            channel_title=v.channel_title,
            channel_id=str(v.channel_id),
            view_count=v.view_count,
            published_at=v.published_at,
            thumbnail_url=v.thumbnail.url,
            video_url=v.video_url,
        )
        for v in result.videos
    ]
    return VideosListResponse(
        items=items,
        page=page,
        page_size=page_size,
        total=len(items),
        total_pages=page_count(len(items), page_size),
        metadata=VideoListMetadata(
            region=result.region,
            language=result.language,
            fetched_at=result.fetched_at,
            cache_ttl_seconds=result.cache_ttl_seconds,
            source=result.source,
        ),
    )


__all__ = ["router"]
