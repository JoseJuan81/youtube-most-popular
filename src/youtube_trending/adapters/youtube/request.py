"""HTTP request plumbing shared by the YouTube adapter.

Extracted from `client.py` so the adapter class stays focused on the
public fetch_* API surface. Owns the `_request_json` primitive that maps
every failure mode (network, quota, status, JSON decode) to a domain
error, and exposes the API base + path constants used by every call.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import httpx

from youtube_trending.adapters.youtube._helpers import is_quota_exceeded
from youtube_trending.domain.errors import (
    YouTubeNetworkError,
    YouTubeParseError,
    YouTubeQuotaExceededError,
)

if TYPE_CHECKING:
    from asyncio import Semaphore

    from youtube_trending.ports.logger import Logger

YOUTUBE_API_BASE: str = "https://www.googleapis.com/youtube/v3"
VIDEOS_PATH: str = "/videos"
SEARCH_PATH: str = "/search"
CHANNELS_PATH: str = "/channels"
PER_PAGE: int = 50
# YouTube caps `*.list?part=statistics&id=...` at 50 ids per call.
STATISTICS_BATCH_SIZE: int = 50


async def request_json(
    *,
    client: httpx.AsyncClient,
    path: str,
    params: dict[str, str | int],
    semaphore: Semaphore,
    logger: Logger,
) -> dict[str, Any]:
    """GET `path` with `params`, return the JSON body as a dict.

    Maps every failure mode (network, quota, status, JSON decode) to a
    domain error — used by every public YouTube call so error semantics
    stay consistent across endpoints.
    """
    async with semaphore:
        try:
            response = await client.get(f"{YOUTUBE_API_BASE}{path}", params=params)
        except httpx.HTTPError as e:
            logger.warning("youtube.network_error", error=str(e))
            raise YouTubeNetworkError(str(e)) from e

    if response.status_code == 403:
        if is_quota_exceeded(response):
            logger.warning("youtube.quota_exceeded")
            raise YouTubeQuotaExceededError
        raise YouTubeNetworkError(f"HTTP 403: {response.text[:200]}", status_code=403)

    if response.status_code >= 500:
        raise YouTubeNetworkError(f"HTTP {response.status_code}", status_code=response.status_code)

    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as e:
        raise YouTubeNetworkError(
            f"HTTP {e.response.status_code}", status_code=e.response.status_code
        ) from e

    try:
        payload: Any = response.json()
    except Exception as e:  # JSON decode errors
        raise YouTubeParseError(f"response is not valid JSON: {e}") from e

    if not isinstance(payload, dict):
        raise YouTubeParseError("response is not a JSON object")
    return payload


def base_params(api_key: str | None) -> dict[str, str | int]:
    """Build the base params shared by every YouTube call (key only)."""
    return {"key": api_key or ""}


__all__ = [
    "CHANNELS_PATH",
    "PER_PAGE",
    "SEARCH_PATH",
    "STATISTICS_BATCH_SIZE",
    "VIDEOS_PATH",
    "YOUTUBE_API_BASE",
    "base_params",
    "request_json",
]
