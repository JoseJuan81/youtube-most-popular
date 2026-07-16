"""`GET /api/v1/health` route (PRD §RF-08 / §9.3)."""

from __future__ import annotations

import time

from fastapi import APIRouter

from youtube_trending import __version__
from youtube_trending.api.schemas import HealthResponse

router = APIRouter(tags=["meta"])

_STARTED_AT: float = time.monotonic()


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Liveness probe. Returns 200 unless the process is down."""
    return HealthResponse(
        status="ok",
        version=__version__,
        uptime_seconds=time.monotonic() - _STARTED_AT,
    )


__all__ = ["router"]
