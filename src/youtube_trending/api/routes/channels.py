"""`GET /api/v1/channels/search` route.

Channel search driven by YouTube's `search.list?type=channel`. Mirrors
the video search surface where it makes sense (region, language, page,
page_size, q) but does not expose `sort_by` or `channel_id` — YouTube's
default `order=relevance` is the right default for a topic search, and
`search.list` does not accept a `channelId` filter cleanly with
`type=channel`.

`topic_id` (e.g. `/m/05zjc` for Gaming) IS exposed — it passes through
to YouTube's `topicId` filter so the UI can render a category-scoped
channel directory (Gaming / Sports / Music / etc.).

Caching is per-query (`channels_search:{q}:{region}:{lang}`, with
`:topic=...` appended when set), same TTL as video search (900s).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from youtube_trending.api.deps import get_search_channels_uc
from youtube_trending.api.schemas import (
    ChannelListMetadata,
    ChannelResponse,
    ChannelsListResponse,
    ThumbnailResponse,
)
from youtube_trending.application import ChannelListResult, SearchChannels
from youtube_trending.domain.pagination import DEFAULT_PAGE_SIZE_MAX, page_count

router = APIRouter(tags=["channels"])


@router.get("/channels/search", response_model=ChannelsListResponse)
async def search_channels(
    q: str = Query(
        default="",
        max_length=500,
        description=(
            "Topic search string. Empty/whitespace falls back to popular "
            "channels when no `topic_id` is supplied; otherwise raises "
            "400 INVALID_QUERY."
        ),
    ),
    region: str | None = Query(default=None, description="ISO 3166-1 alpha-2 region code."),
    language: str | None = Query(default=None, description="ISO 639-1 language code."),
    page: int = Query(default=1, description="1-based page index."),
    page_size: int = Query(
        default=25,
        description=f"Items per page (max {DEFAULT_PAGE_SIZE_MAX}).",
    ),
    topic_id: str | None = Query(
        default=None,
        description=(
            "YouTube topic id (e.g. '/m/05zjc' for Gaming). "
            "Forwarded to YouTube as `topicId`. Empty = no filter."
        ),
    ),
    uc: SearchChannels = Depends(get_search_channels_uc),
) -> ChannelsListResponse:
    """List channels matching `q` and `topic_id`.

    Empty `q` without a `topic_id` triggers "popular channels" mode: the
    use case asks YouTube for `search.list?type=channel&order=viewCount`
    so the channels tab always shows something on first open.
    Over-long queries are silently truncated before the API call.
    Malformed topic ids raise 400 INVALID_TOPIC.
    """
    result = await uc(
        query=q,
        region=region,
        language=language,
        page=page,
        page_size=page_size,
        topic_id=topic_id,
    )
    return _to_response(result, page=page, page_size=page_size)


def _to_response(
    result: ChannelListResult,
    *,
    page: int,
    page_size: int,
) -> ChannelsListResponse:
    items = [
        ChannelResponse(
            id=str(c.id),
            title=c.title,
            description=c.description,
            thumbnail=ThumbnailResponse(
                url=c.thumbnail.url,
                width=c.thumbnail.width,
                height=c.thumbnail.height,
            ),
            published_at=c.published_at,
            subscriber_count=c.subscriber_count,
            video_count=c.video_count,
            custom_url=c.custom_url,
            channel_url=c.channel_url,
        )
        for c in result.channels
    ]
    return ChannelsListResponse(
        items=items,
        page=page,
        page_size=page_size,
        total=result.total,
        total_pages=page_count(result.total, page_size),
        metadata=ChannelListMetadata(
            region=result.region,
            language=result.language,
            fetched_at=result.fetched_at,
            cache_ttl_seconds=result.cache_ttl_seconds,
            source=result.source,
            query=result.query,
        ),
    )


__all__ = ["router"]
