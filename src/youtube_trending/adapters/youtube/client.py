"""YouTube Data API v3 HTTP client.

Async (httpx). Implements the `VideoRepository` port. Handles pagination
across multiple API pages, maps HTTP errors to domain errors, and uses
an `asyncio.Semaphore` for outbound concurrency control.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

import httpx

from youtube_trending.adapters.youtube.parser import parse_video_list_response
from youtube_trending.domain.errors import (
    YouTubeApiKeyMissingError,
    YouTubeNetworkError,
    YouTubeParseError,
    YouTubeQuotaExceededError,
)

if TYPE_CHECKING:
    from youtube_trending.config import Settings
    from youtube_trending.domain.models import Language, Region, Video
    from youtube_trending.ports.logger import Logger

YOUTUBE_API_BASE: str = "https://www.googleapis.com/youtube/v3"
VIDEOS_PATH: str = "/videos"
PER_PAGE: int = 50
QUOTA_ERROR_REASON: str = "quotaExceeded"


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

    async def fetch_trending(
        self,
        region: Region,
        language: Language,
        max_videos: int,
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
            payload = await self._fetch_page(region, language, page_token)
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

    # ── internals ─────────────────────────────────────────────────────────

    async def _fetch_page(
        self,
        region: Region,
        language: Language,
        page_token: str | None,
    ) -> dict[str, Any]:
        params: dict[str, str | int] = {
            "part": "snippet,statistics",
            "chart": "mostPopular",
            "regionCode": region,
            "relevanceLanguage": language,
            "maxResults": PER_PAGE,
            "key": self._settings.youtube_api_key or "",
        }
        if page_token:
            params["pageToken"] = page_token

        async with self._semaphore:
            try:
                response = await self._client.get(
                    f"{YOUTUBE_API_BASE}{VIDEOS_PATH}", params=params
                )
            except httpx.HTTPError as e:
                self._logger.warning("youtube.network_error", error=str(e))
                raise YouTubeNetworkError(str(e)) from e

        if response.status_code == 403:
            if _is_quota_exceeded(response):
                self._logger.warning("youtube.quota_exceeded")
                raise YouTubeQuotaExceededError
            raise YouTubeNetworkError(f"HTTP 403: {response.text[:200]}")

        if response.status_code >= 500:
            raise YouTubeNetworkError(f"HTTP {response.status_code}")

        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            raise YouTubeNetworkError(f"HTTP {e.response.status_code}") from e

        try:
            payload: Any = response.json()
        except Exception as e:  # JSON decode errors
            raise YouTubeParseError(f"response is not valid JSON: {e}") from e

        if not isinstance(payload, dict):
            raise YouTubeParseError("response is not a JSON object")
        return payload


def _is_quota_exceeded(response: httpx.Response) -> bool:
    """Return True if the 403 body indicates the daily quota is exhausted."""
    try:
        body: Any = response.json()
    except Exception:
        return False
    if not isinstance(body, dict):
        return False
    errors = body.get("error", {}).get("errors", []) if isinstance(body.get("error"), dict) else []
    if not isinstance(errors, list):
        return False
    return any(
        isinstance(e, dict) and e.get("reason") == QUOTA_ERROR_REASON for e in errors
    )
