"""Enrich videos with their channel's subscriber count (outlier signal).

The trending and search use cases call this after fetching a snapshot so
every `Video` carries `channel_subscriber_count` — enabling the
views-per-subscriber "outlier" metric and the channel-size filter. The
lookup is delegated to the cached `GetChannelStats` use case, so repeated
requests over the same channels do not re-hit YouTube.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from youtube_trending.domain.errors import DomainError

if TYPE_CHECKING:
    from collections.abc import Sequence

    from youtube_trending.application.get_channel_stats import GetChannelStats
    from youtube_trending.domain.models import Video
    from youtube_trending.ports.logger import Logger


async def enrich_with_subscribers(
    videos: Sequence[Video],
    *,
    get_channel_stats: GetChannelStats,
    logger: Logger,
) -> list[Video]:
    """Return `videos` with `channel_subscriber_count` populated.

    Collects the distinct channel ids, fetches their stats in one cached
    batch, and rebuilds each video via `dataclasses.replace` (frozen). On
    any domain failure the originals are returned unchanged — enrichment is
    a best-effort enhancement, never a hard dependency of the listing.
    """
    if not videos:
        return list(videos)

    distinct_ids = list({v.channel_id for v in videos})
    try:
        stats = await get_channel_stats(distinct_ids)
    except DomainError as exc:
        logger.warning(
            "videos.enrich.failed", error=str(exc), n_channels=len(distinct_ids)
        )
        return list(videos)

    subs_by_channel = {str(s.id): s.subscriber_count for s in stats}
    return [
        replace(v, channel_subscriber_count=subs_by_channel.get(str(v.channel_id)))
        for v in videos
    ]


__all__ = ["enrich_with_subscribers"]
