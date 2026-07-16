"""HTTP route modules — implemented in Phase 4."""

from __future__ import annotations

from youtube_trending.api.routes.cache import router as cache_router
from youtube_trending.api.routes.health import router as health_router
from youtube_trending.api.routes.videos import router as videos_router

__all__ = ["cache_router", "health_router", "videos_router"]
