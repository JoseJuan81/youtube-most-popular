"""YouTube `search.list` + statistics fetch helpers for video search.

Extracted from `client.py` to keep that adapter under the 300 LOC cap.
The public `fetch_search` and `fetch_search_for_scoring` methods on
`YouTubeHttpAdapter` delegate here. This module owns the two-step
search + statistics flow for video search, mirroring the pattern in
`_channels_client.py`.

The callable `request_fn` is wired to the adapter's `_request` so the
fetched requests share the same semaphore + error mapping.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import datetime
from typing import TYPE_CHECKING, Any

from youtube_trending.adapters.youtube._helpers import chunked
from youtube_trending.adapters.youtube.parser import parse_search_list_response
from youtube_trending.adapters.youtube.request import (
    PER_PAGE,
    SEARCH_PATH,
    STATISTICS_BATCH_SIZE,
    VIDEOS_PATH,
    base_params,
)
from youtube_trending.adapters.youtube.statistics_parser import (
    parse_statistics_response,
)
from youtube_trending.domain.errors import YouTubeApiKeyMissingError, YouTubeParseError
from youtube_trending.domain.niche import SearchForScoringResult

if TYPE_CHECKING:
    from youtube_trending.domain.models import Language, Region, Video
    from youtube_trending.ports.logger import Logger

# Same shape as `_channels_client.RequestFn`. Typed locally rather than
# imported so future divergence (extra kwargs) doesn't break one or the
# other at import time.
RequestFn = Callable[[str, dict[str, str | int]], Awaitable[dict[str, Any]]]


async def run_fetch_search(
    *,
    query: str,
    region: Region | None,
    language: Language,
    max_videos: int,
    published_after: datetime | None,
    published_before: datetime | None,
    video_duration: str | None,
    channel_id: str | None,
    order: str | None,
    video_category_id: int | None,
    api_key: str | None,
    logger: Logger,
    request_fn: RequestFn,
) -> list[Video]:
    """Two-step video search.

    Step 1: `search.list` returns snippet data only (no statistics).
    Step 2: `videos.list?part=statistics&id=...` fetches view counts
    and the caller merges them into each `Video` via `dataclasses.replace`.
    """
    if not api_key:
        raise YouTubeApiKeyMissingError()
    if max_videos < 1 or not query:
        return []

    requested = min(max_videos, PER_PAGE)
    logger.info(
        "youtube.fetch_search.start",
        query=query,
        region=region,
        language=language,
        max_results=requested,
        published_after=published_after,
        published_before=published_before,
        video_duration=video_duration,
        channel_id=channel_id,
        order=order,
        video_category_id=video_category_id,
    )

    payload = await _fetch_search_page(
        query=query,
        region=region,
        language=language,
        max_results=requested,
        published_after=published_after,
        published_before=published_before,
        video_duration=video_duration,
        channel_id=channel_id,
        order=order,
        video_category_id=video_category_id,
        api_key=api_key,
        request_fn=request_fn,
    )
    videos = parse_search_list_response(payload)

    video_ids = [str(v.id) for v in videos]
    view_counts = await _fetch_statistics_page(
        video_ids, api_key=api_key, request_fn=request_fn, logger=logger
    )
    videos = [replace(v, view_count=view_counts.get(str(v.id), 0)) for v in videos]

    result = videos[:max_videos]
    logger.info(
        "youtube.fetch_search.done",
        query=query,
        region=region,
        language=language,
        returned=len(result),
        view_counts_fetched=len(view_counts),
    )
    return result


async def _fetch_search_page(
    *,
    query: str,
    region: Region | None,
    language: Language,
    max_results: int,
    published_after: datetime | None,
    published_before: datetime | None,
    video_duration: str | None,
    channel_id: str | None,
    order: str | None,
    video_category_id: int | None,
    api_key: str,
    request_fn: RequestFn,
) -> dict[str, Any]:
    params: dict[str, str | int] = {
        "part": "snippet",
        "type": "video",
        "q": query,
        "maxResults": max_results,
        "relevanceLanguage": language,
        **base_params(api_key),
    }
    if region:
        params["regionCode"] = region
    if published_after is not None:
        params["publishedAfter"] = published_after.isoformat()
    if published_before is not None:
        params["publishedBefore"] = published_before.isoformat()
    if video_duration:
        params["videoDuration"] = video_duration
    if channel_id:
        params["channelId"] = channel_id
    if order:
        params["order"] = order
    if video_category_id is not None:
        params["videoCategoryId"] = video_category_id
    return await request_fn(SEARCH_PATH, params)


async def _fetch_statistics_page(
    video_ids: list[str],
    *,
    api_key: str,
    request_fn: RequestFn,
    logger: Logger,
) -> dict[str, int]:
    """Fetch view counts via `videos.list?part=statistics&id=...`."""
    if not video_ids:
        return {}
    aggregated: dict[str, int] = {}
    for chunk in chunked(video_ids, STATISTICS_BATCH_SIZE):
        params: dict[str, str | int] = {
            "part": "statistics",
            "id": ",".join(chunk),
            "maxResults": len(chunk),
            **base_params(api_key),
        }
        payload = await request_fn(VIDEOS_PATH, params)
        try:
            aggregated.update(parse_statistics_response(payload))
        except YouTubeParseError as e:
            logger.warning("youtube.statistics_parse_error", reason=str(e))
    return aggregated


def _parse_total_results(payload: dict[str, Any]) -> int:
    """Read `pageInfo.totalResults` from a search.list response.

    Coerces non-int values (YouTube sometimes sends them as strings) and
    falls back to 0 when missing or malformed — the niche-score
    computation treats 0 as "no demand" which is a graceful fallback.
    """
    page_info = payload.get("pageInfo")
    if not isinstance(page_info, dict):
        return 0
    raw = page_info.get("totalResults")
    if isinstance(raw, int):
        return raw
    if isinstance(raw, str) and raw.isdigit():
        return int(raw)
    return 0


async def run_fetch_search_for_scoring(
    *,
    query: str,
    region: Region | None,
    language: Language,
    max_videos: int,
    api_key: str | None,
    logger: Logger,
    request_fn: RequestFn,
) -> SearchForScoringResult:
    """Two-step search + statistics, returning the raw total-result count.

    Same shape as `run_fetch_search` but surfaces `pageInfo.totalResults`
    so the application layer can compute the demand component of the
    niche score. The page-level slice (≤50) is not enough — the demand
    signal needs the unfiltered total YouTube reports.
    """
    if not api_key:
        raise YouTubeApiKeyMissingError()
    if max_videos < 1 or not query:
        return SearchForScoringResult(videos=(), total_results_youtube=0)

    requested = min(max_videos, PER_PAGE)
    logger.info(
        "youtube.fetch_search_for_scoring.start",
        query=query,
        region=region,
        language=language,
        max_results=requested,
    )

    payload = await _fetch_search_page(
        query=query,
        region=region,
        language=language,
        max_results=requested,
        published_after=None,
        published_before=None,
        video_duration=None,
        channel_id=None,
        order=None,
        video_category_id=None,
        api_key=api_key,
        request_fn=request_fn,
    )
    videos = parse_search_list_response(payload)
    total_results = _parse_total_results(payload)

    video_ids = [str(v.id) for v in videos]
    view_counts = await _fetch_statistics_page(
        video_ids, api_key=api_key, request_fn=request_fn, logger=logger
    )
    enriched = tuple(
        replace(v, view_count=view_counts.get(str(v.id), 0)) for v in videos
    )

    logger.info(
        "youtube.fetch_search_for_scoring.done",
        query=query,
        returned=len(enriched),
        total_results_youtube=total_results,
    )
    return SearchForScoringResult(
        videos=enriched, total_results_youtube=total_results
    )


__all__ = ["run_fetch_search", "run_fetch_search_for_scoring"]
