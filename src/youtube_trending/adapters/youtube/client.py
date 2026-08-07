"""YouTube Data API v3 HTTP client.

Async (httpx). Implements the `VideoRepository` port. Handles pagination
across multiple API pages, maps HTTP errors to domain errors, and uses
an `asyncio.Semaphore` for outbound concurrency control.

Heavy lifting for each endpoint lives in its own helper module to keep
this adapter at the 300 LOC cap:
  * `_channels_client.py` — `search.list?type=channel` + channel statistics.
  * `_search_client.py` — `search.list?type=video` + video statistics.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

import httpx

from youtube_trending.adapters.youtube._channels_client import (
    fetch_channel_stats,
    fetch_channels,
)
from youtube_trending.adapters.youtube._search_client import (
    run_fetch_search,
    run_fetch_search_for_scoring,
)
from youtube_trending.adapters.youtube.parser import parse_video_list_response
from youtube_trending.adapters.youtube.request import (
    PER_PAGE,
    VIDEOS_PATH,
    YOUTUBE_API_BASE,
    base_params,
    request_json,
)

# Re-export so existing tests can import `PER_PAGE` / `YOUTUBE_API_BASE` from
# this module. New code should import them from `request` directly.
__all__ = ["PER_PAGE", "YOUTUBE_API_BASE", "YouTubeHttpAdapter"]
from youtube_trending.domain.errors import (
    YouTubeApiKeyMissingError,
    YouTubeNetworkError,
    YouTubeParseError,
)
from youtube_trending.domain.niche import SearchForScoringResult

if TYPE_CHECKING:
    from datetime import datetime

    from youtube_trending.config import Settings
    from youtube_trending.domain.channel_stats import ChannelStats
    from youtube_trending.domain.models import (
        Channel,
        ChannelId,
        Language,
        Region,
        Video,
    )
    from youtube_trending.ports.logger import Logger


class YouTubeHttpAdapter:
    """Fetches trending videos from YouTube Data API v3.

    Holds an externally managed `httpx.AsyncClient` (the composition root
    decides its lifecycle). One semaphore gates concurrent page fetches
    so we never overwhelm the API.
    """

    def __init__(
        self,
        *,
        client: httpx.AsyncClient,
        settings: Settings,
        logger: Logger,
        semaphore: asyncio.Semaphore | None = None,
    ) -> None:
        self._client = client
        self._settings = settings
        self._logger = logger
        # At most a few concurrent in-flight requests to YouTube.
        self._semaphore = semaphore or asyncio.Semaphore(3)

    # ── public port surface ───────────────────────────────────────────────

    async def fetch_trending(
        self,
        region: Region | None,
        language: Language,
        max_videos: int,
        *,
        video_category_id: int | None = None,
    ) -> list[Video]:
        if not self._settings.youtube_api_key:
            raise YouTubeApiKeyMissingError()
        if max_videos < 1:
            return []

        pages_needed = (max_videos + PER_PAGE - 1) // PER_PAGE
        pages_to_try = min(pages_needed, self._settings.youtube_fetch_pages)
        self._logger.info(
            "youtube.fetch_trending.start",
            region=region,
            language=language,
            max_videos=max_videos,
            pages_to_try=pages_to_try,
        )

        collected: list[Video] = []
        page_token: str | None = None
        for _ in range(pages_to_try):
            try:
                payload = await self._fetch_page(
                    region, language, page_token, video_category_id
                )
            except YouTubeNetworkError as e:
                # YouTube 404s `chart=mostPopular` for category/region combos it
                # has no precomputed trending chart for (e.g. Travel & Events in
                # most regions). That's "zero trending videos here", not a
                # failure — surface an empty result instead of an error screen.
                if e.status_code == 404:
                    self._logger.info(
                        "youtube.fetch_trending.no_chart",
                        region=region,
                        video_category_id=video_category_id,
                    )
                    break
                raise
            try:
                batch = parse_video_list_response(payload)
            except YouTubeParseError as e:
                # Logging here gives the API layer a richer 502.
                self._logger.error("youtube.parse_error", reason=str(e))
                raise
            collected.extend(batch)
            if len(collected) >= max_videos:
                break
            page_token = payload.get("nextPageToken")
            if not isinstance(page_token, str) or not page_token:
                break

        result = collected[:max_videos]
        self._logger.info(
            "youtube.fetch_trending.done",
            region=region,
            language=language,
            returned=len(result),
        )
        return result

    async def fetch_search(
        self,
        query: str,
        region: Region | None,
        language: Language,
        max_videos: int,
        *,
        published_after: datetime | None = None,
        published_before: datetime | None = None,
        video_duration: str | None = None,
        channel_id: ChannelId | None = None,
        order: str | None = None,
        video_category_id: int | None = None,
    ) -> list[Video]:
        """Delegate the two-step video search to `_search_client.run_fetch_search`.

        See that module for the full request shape. Single page (no
        pagination) — YouTube's `search.list` is quota-heavy (100 units
        per call vs 1 unit for `videos.list`), and the typical search UI
        shows a single page of relevant hits.
        """
        return await run_fetch_search(
            query=query,
            region=region,
            language=language,
            max_videos=max_videos,
            published_after=published_after,
            published_before=published_before,
            video_duration=video_duration,
            channel_id=str(channel_id) if channel_id is not None else None,
            order=order,
            video_category_id=video_category_id,
            api_key=self._settings.youtube_api_key,
            logger=self._logger,
            request_fn=self._request,
        )

    async def fetch_channels(
        self,
        query: str,
        region: Region | None,
        language: Language,
        max_results: int,
        *,
        topic_id: str | None = None,
        order: str | None = None,
    ) -> list[Channel]:
        """Delegate to `_channels_client.fetch_channels`.

        See that module for the two-step search + statistics flow.
        """
        return await fetch_channels(
            query=query,
            region=region,
            language=language,
            max_results=max_results,
            topic_id=topic_id,
            order=order,
            settings=self._settings,
            logger=self._logger,
            request_fn=self._request,
        )

    async def fetch_channel_stats(
        self,
        ids: list[ChannelId],
    ) -> list[ChannelStats]:
        """Delegate to `_channels_client.fetch_channel_stats`.

        Issues `channels.list?part=snippet,statistics&id=...` in batches
        of 50 and computes the engagement ratios on the way back.
        """
        return await fetch_channel_stats(
            ids=ids,
            settings=self._settings,
            logger=self._logger,
            request_fn=self._request,
        )

    async def fetch_search_for_scoring(
        self,
        query: str,
        region: Region | None,
        language: Language,
        max_videos: int,
    ) -> SearchForScoringResult:
        """Delegate to `_search_client.run_fetch_search_for_scoring`.

        Same shape as `fetch_search` but also returns the raw
        `pageInfo.totalResults` count needed by the niche-score demand
        component.
        """
        return await run_fetch_search_for_scoring(
            query=query,
            region=region,
            language=language,
            max_videos=max_videos,
            api_key=self._settings.youtube_api_key,
            logger=self._logger,
            request_fn=self._request,
        )

    # ── private request builders ──────────────────────────────────────────

    async def _fetch_page(
        self,
        region: Region | None,
        language: Language,
        page_token: str | None,
        video_category_id: int | None = None,
    ) -> dict[str, Any]:
        # Note: `videos.list?chart=mostPopular` does NOT accept
        # `relevanceLanguage` (that is a `search.list` parameter and YouTube
        # silently ignores it here, which used to surface English videos no
        # matter what language the user picked). Language filtering for
        # trending happens AFTER the fetch, in the `ListTrendingVideos` use
        # case, using `snippet.defaultAudioLanguage`. The `language` param
        # stays on the signature so the upstream `fetch_trending` contract
        # is unchanged for callers that might still want to log it.
        params: dict[str, str | int] = {
            "part": "snippet,statistics,contentDetails",
            "chart": "mostPopular",
            "maxResults": PER_PAGE,
            **base_params(self._settings.youtube_api_key),
        }
        if region:
            params["regionCode"] = region
        if page_token:
            params["pageToken"] = page_token
        if video_category_id is not None:
            params["videoCategoryId"] = video_category_id
        return await self._request(VIDEOS_PATH, params)

    async def _request(self, path: str, params: dict[str, str | int]) -> dict[str, Any]:
        """Thin wrapper so the adapter stays free of httpx imports in tests."""
        return await request_json(
            client=self._client,
            path=path,
            params=params,
            semaphore=self._semaphore,
            logger=self._logger,
        )
