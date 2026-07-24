"""`GET /api/v1/videos/search` route.

Search endpoint driven by YouTube's `search.list` (instead of
`videos.list?chart=mostPopular`). Mirrors the trending endpoint's query
surface — same pagination, region, language, sort_by — plus a required
`q` query string and optional date filters.

Two distinct channel filters coexist on this endpoint:
  * `in_channel` — post-fetch filter applied to already-cached trending
    results (cheap, shared cache bucket). Renamed from the older
    `channel_id` to make room for the YouTube-native filter below.
  * `channel_id` — upstream YouTube-native `search.list?channelId=...`
    filter ("search within this channel"). Different cache bucket.

Other YouTube-native search filters:
  * `video_duration` — `short` (<4m), `medium` (4-20m), `long` (>20m), or
    `any` (no filter). Constrained at the route via Literal so anything
    else returns 422 before hitting the use case.

Caching is per-query: identical searches within the TTL window share a
single upstream call. Date / duration / channel filters participate in
the cache key.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query

from youtube_trending.api.deps import get_search_videos_uc
from youtube_trending.api.routes._video_mapper import to_video_response
from youtube_trending.api.schemas import (
    VideoListMetadata,
    VideosListResponse,
)
from youtube_trending.application import (
    SearchVideos,
    SortBy,
    TrendingListResult,
    VideoDuration,
    VideoFormat,
)
from youtube_trending.domain.pagination import DEFAULT_PAGE_SIZE_MAX, page_count

router = APIRouter(tags=["videos"])


@router.get("/videos/search", response_model=VideosListResponse)
async def search_videos(
    q: str = Query(
        ...,
        max_length=500,
        description="Search query string. Empty/whitespace → 400 INVALID_QUERY.",
    ),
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
    in_channel: str | None = Query(
        default=None,
        description=(
            "24-char YouTube channel id. Filters the cached trending "
            "results to a single channel — does NOT trigger a refetch."
        ),
    ),
    published_after: datetime | None = Query(
        default=None,
        description="RFC 3339 / ISO 8601 lower bound on video upload date.",
    ),
    published_before: datetime | None = Query(
        default=None,
        description="RFC 3339 / ISO 8601 upper bound on video upload date.",
    ),
    video_duration: VideoDuration = Query(
        default="any",
        description=(
            "YouTube duration bucket. `short` (<4m), `medium` (4-20m), "
            "`long` (>20m), `any` (no filter, default)."
        ),
    ),
    channel_id: str | None = Query(
        default=None,
        description=(
            "YouTube-native channel filter (24 chars, starts with 'UC'). "
            "Forces a `search.list?channelId=...` upstream call to search "
            "WITHIN this channel — distinct from the post-fetch "
            "`in_channel` filter above. Triggers a separate cache bucket."
        ),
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
    uc: SearchVideos = Depends(get_search_videos_uc),
) -> VideosListResponse:
    """List videos matching `q`, ordered by `sort_by`.

    Empty / whitespace-only queries are rejected with 400 INVALID_QUERY by
    the use case. Over-long queries are silently truncated before the API
    call. Date filters are validated by FastAPI (parse shape) and by the
    use case (`published_after <= published_before`).
    """
    result = await uc(
        query=q,
        region=region,
        language=language,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        in_channel=in_channel,
        published_after=published_after,
        published_before=published_before,
        video_duration=video_duration,
        channel_id=channel_id,
        video_category_id=video_category_id,
        view_count_min=view_count_min,
        view_count_max=view_count_max,
        video_format=video_format,
        subscriber_min=subscriber_min,
        subscriber_max=subscriber_max,
    )
    return _to_response(result, page=page, page_size=page_size, query=q.strip())


def _to_response(
    result: TrendingListResult,
    *,
    page: int,
    page_size: int,
    query: str,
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
            query=query,
        ),
    )


__all__ = ["router"]
