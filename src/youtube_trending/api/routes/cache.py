"""`POST /api/v1/cache/refresh` route (PRD §RF-06 / §9.2)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from youtube_trending.api.deps import get_refresh_cache_uc
from youtube_trending.api.schemas import CacheRefreshResponse
from youtube_trending.application import CacheRefreshResult, RefreshCache

router = APIRouter(tags=["cache"])


@router.post(
    "/cache/refresh",
    response_model=CacheRefreshResponse,
    status_code=status.HTTP_200_OK,
)
async def cache_refresh(
    region: str | None = Query(default=None, description="ISO 3166-1 alpha-2 region code."),
    language: str | None = Query(default=None, description="ISO 639-1 language code."),
    uc: RefreshCache = Depends(get_refresh_cache_uc),
) -> CacheRefreshResponse:
    """Invalidate and re-fetch the trending cache for the given region/language."""
    result = await uc(region=region, language=language)
    return _to_response(result)


def _to_response(result: CacheRefreshResult) -> CacheRefreshResponse:
    return CacheRefreshResponse(
        items_refreshed=result.items_refreshed,
        fetched_at=result.fetched_at,
        region=result.region,
        language=result.language,
    )


__all__ = ["router"]
