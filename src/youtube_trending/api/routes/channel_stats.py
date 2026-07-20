"""Channel statistics API route."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from youtube_trending.api.deps import get_channel_stats_uc
from youtube_trending.api.schemas.channel_stats import (
    ChannelStatsListResponse,
    ChannelStatsResponse,
)
from youtube_trending.application.get_channel_stats import GetChannelStats, parse_channel_ids

router = APIRouter(tags=["channels"])


@router.get("/channels/stats", response_model=ChannelStatsListResponse)
async def get_channel_stats(
    ids: str = Query(
        default="",
        description="Comma-separated YouTube channel ids. Empty returns no channels.",
    ),
    uc: GetChannelStats = Depends(get_channel_stats_uc),
) -> ChannelStatsListResponse:
    raw_ids = [value.strip() for value in ids.split(",") if value.strip()]
    stats = await uc(parse_channel_ids(raw_ids))
    return ChannelStatsListResponse(
        channels=[
            ChannelStatsResponse(
                id=str(channel.id),
                title=channel.title,
                custom_url=channel.custom_url,
                thumbnail_url=channel.thumbnail_url,
                subscriber_count=channel.subscriber_count,
                video_count=channel.video_count,
                view_count=channel.view_count,
                hidden_subscriber_count=channel.hidden_subscriber_count,
                created_at=channel.created_at,
                country=channel.country,
                avg_views_per_video=channel.avg_views_per_video,
                views_per_subscriber=channel.views_per_subscriber,
            )
            for channel in stats
        ]
    )


__all__ = ["router"]
