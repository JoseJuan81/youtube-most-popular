"""Parser for the YouTube `videos.list?part=statistics` follow-up response.

Used by `YouTubeHttpAdapter.fetch_search` to enrich search results, since
`search.list` does not include a `statistics` block.

`videos.list?part=statistics&id=...` returns the same top-level shape as
`videos.list?part=snippet,statistics` (`items[].id`, `items[].statistics`),
but we only need the view count. We deliberately do NOT reuse
`parser.parse_video_item` — that function requires a snippet block and
would raise on a statistics-only response.
"""

from __future__ import annotations

from typing import Any

from youtube_trending.domain.errors import YouTubeParseError


def parse_statistics_response(payload: Any) -> dict[str, int]:
    """Parse a YouTube `videos.list?part=statistics` response.

    Returns
    -------
    dict[str, int]
        Mapping of video id → view count for every usable item. Missing
        ids / malformed view counts are skipped — a partial response is
        still useful: the caller falls back to 0 for any id not in the map.

    Raises
    ------
    YouTubeParseError
        If the payload is not shaped like a videos.list response (no dict,
        missing/non-list `items`).
    """
    if not isinstance(payload, dict):
        raise YouTubeParseError(f"payload is not a dict: {type(payload).__name__}")
    items = payload.get("items")
    if not isinstance(items, list):
        raise YouTubeParseError("'items' is missing or not a list")

    result: dict[str, int] = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        video_id = item.get("id")
        if not isinstance(video_id, str) or not video_id:
            continue
        statistics = item.get("statistics")
        if not isinstance(statistics, dict):
            continue
        raw_views = statistics.get("viewCount")
        # Accept both int and digit-string; skip the item otherwise so a
        # single malformed entry doesn't blank the whole map.
        if isinstance(raw_views, int):
            result[video_id] = raw_views
        elif isinstance(raw_views, str) and raw_views.isdigit():
            result[video_id] = int(raw_views)
    return result


__all__ = ["parse_statistics_response"]
