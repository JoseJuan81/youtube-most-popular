"""YouTube `search.list?type=channel` + `channels.list` fetch helpers.

Extracted from `client.py` to keep that file under the 300 LOC cap. The
public `fetch_channels` and `fetch_channel_stats` methods on
`YouTubeHttpAdapter` delegate here — this module owns the
search+statistics flow for channels and the batched stats lookup for
the niche-discovery feature.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from youtube_trending.adapters.youtube._helpers import chunked
from youtube_trending.adapters.youtube.channel_parser import (
    parse_channel_search_response,
    parse_channel_statistics_response,
    parse_channel_stats_response,
)
from youtube_trending.adapters.youtube.request import (
    CHANNELS_PATH,
    PER_PAGE,
    SEARCH_PATH,
    STATISTICS_BATCH_SIZE,
    base_params,
)
from youtube_trending.domain.errors import YouTubeApiKeyMissingError, YouTubeParseError
from youtube_trending.domain.models import Region

if TYPE_CHECKING:
    from youtube_trending.config import Settings
    from youtube_trending.domain.channel_stats import ChannelStats
    from youtube_trending.domain.models import Channel, ChannelId, Language
    from youtube_trending.ports.logger import Logger

# A thunk that performs an authenticated GET and returns the parsed JSON
# dict. The caller wires this to the live `YouTubeHttpAdapter._request`
# so all calls share the same semaphore + error mapping.
RequestFn = Callable[[str, dict[str, str | int]], Awaitable[dict[str, Any]]]

RegionOrNone = Region | None


async def fetch_channels(
    *,
    query: str,
    region: RegionOrNone,
    language: Language,
    max_results: int,
    settings: Settings,
    logger: Logger,
    request_fn: RequestFn,
    topic_id: str | None = None,
    order: str | None = None,
) -> list[Channel]:
    """Two-step channel search (mirrors `fetch_search`).

    An empty `query` is treated as "popular channels" — the request uses a
    single space as the `q` value (YouTube requires `q` to be non-empty)
    and `order=viewCount` so the response is ordered by view count.
    """
    if not settings.youtube_api_key:
        raise YouTubeApiKeyMissingError()
    if max_results < 1:
        return []

    requested = min(max_results, PER_PAGE)
    logger.info(
        "youtube.fetch_channels.start",
        query=query,
        region=region,
        language=language,
        max_results=requested,
        topic_id=topic_id,
        order=order,
    )

    payload = await _fetch_channel_search_page(
        query=query,
        region=region,
        language=language,
        max_results=requested,
        settings=settings,
        request_fn=request_fn,
        topic_id=topic_id,
        order=order,
    )
    try:
        channels = parse_channel_search_response(payload)
    except YouTubeParseError as e:
        logger.error("youtube.parse_error", reason=str(e))
        raise

    channel_ids = [str(c.id) for c in channels]
    stats = await _fetch_channel_statistics_page(
        channel_ids=channel_ids, settings=settings, logger=logger, request_fn=request_fn
    )
    channels = [
        replace(
            c,
            subscriber_count=stats.get(str(c.id), (None, None))[0],
            video_count=stats.get(str(c.id), (None, None))[1],
        )
        for c in channels
    ]

    result = channels[:max_results]
    logger.info(
        "youtube.fetch_channels.done",
        query=query,
        region=region,
        language=language,
        returned=len(result),
        stats_fetched=len(stats),
    )
    return result


async def _fetch_channel_search_page(
    *,
    query: str,
    region: RegionOrNone,
    language: Language,
    max_results: int,
    settings: Settings,
    request_fn: RequestFn,
    topic_id: str | None,
    order: str | None,
) -> dict[str, Any]:
    # YouTube's `search.list` rejects an empty `q`. Use a single space as a
    # canonical "no specific term" sentinel so empty queries still return a
    # list (and respect `order=viewCount` for the popular-channels mode).
    q_value = query if query.strip() else " "
    params: dict[str, str | int] = {
        "part": "snippet",
        "type": "channel",
        "q": q_value,
        "maxResults": max_results,
        "relevanceLanguage": language,
        **base_params(settings.youtube_api_key),
    }
    if region:
        params["regionCode"] = region
    if topic_id:
        params["topicId"] = topic_id
    if order:
        params["order"] = order
    return await request_fn(SEARCH_PATH, params)


async def _fetch_channel_statistics_page(
    *,
    channel_ids: list[str],
    settings: Settings,
    logger: Logger,
    request_fn: RequestFn,
) -> dict[str, tuple[int, int]]:
    """Fetch subscriber + video counts via `channels.list?part=statistics`."""
    if not channel_ids:
        return {}
    aggregated: dict[str, tuple[int, int]] = {}
    for chunk in chunked(channel_ids, STATISTICS_BATCH_SIZE):
        params: dict[str, str | int] = {
            "part": "statistics",
            "id": ",".join(chunk),
            "maxResults": len(chunk),
            **base_params(settings.youtube_api_key),
        }
        payload = await request_fn(CHANNELS_PATH, params)
        try:
            aggregated.update(parse_channel_statistics_response(payload))
        except YouTubeParseError as e:
            logger.warning("youtube.channel_statistics_parse_error", reason=str(e))
    return aggregated


async def fetch_channel_stats(
    *,
    ids: list[ChannelId],
    settings: Settings,
    logger: Logger,
    request_fn: RequestFn,
) -> list[ChannelStats]:
    """Batch fetch of full channel statistics for the niche-discovery feature.

    Issues one or more `channels.list?part=snippet,statistics&id=...`
    calls (50 ids per call, matching YouTube's cap) and returns the
    parsed `ChannelStats` in the same order as the input. Channels that
    YouTube doesn't recognise are silently omitted — the caller can
    detect this by `len(result) < len(ids)`.

    Empty input → empty output (no API call).
    """
    if not settings.youtube_api_key:
        raise YouTubeApiKeyMissingError()
    if not ids:
        return []

    str_ids = [str(cid) for cid in ids]
    logger.info(
        "youtube.fetch_channel_stats.start",
        n_ids=len(str_ids),
    )

    aggregated: dict[str, ChannelStats] = {}
    for chunk in chunked(str_ids, STATISTICS_BATCH_SIZE):
        params: dict[str, str | int] = {
            "part": "snippet,statistics",
            "id": ",".join(chunk),
            "maxResults": len(chunk),
            **base_params(settings.youtube_api_key),
        }
        payload = await request_fn(CHANNELS_PATH, params)
        try:
            aggregated.update(parse_channel_stats_response(payload))
        except YouTubeParseError as e:
            logger.warning("youtube.channel_stats_parse_error", reason=str(e))

    # Preserve input order; missing ids are dropped.
    result = [aggregated[cid] for cid in str_ids if cid in aggregated]
    logger.info(
        "youtube.fetch_channel_stats.done",
        requested=len(str_ids),
        returned=len(result),
    )
    return result


__all__ = ["fetch_channel_stats", "fetch_channels"]
