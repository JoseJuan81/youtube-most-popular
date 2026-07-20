"""HTTP route modules — implemented in Phase 4."""

from __future__ import annotations

from youtube_trending.api.routes.cache import router as cache_router
from youtube_trending.api.routes.channel_stats import router as channel_stats_router
from youtube_trending.api.routes.channels import router as channels_router
from youtube_trending.api.routes.health import router as health_router
from youtube_trending.api.routes.niches import router as niches_router
from youtube_trending.api.routes.search import router as search_router
from youtube_trending.api.routes.videos import router as videos_router

__all__ = [
    "cache_router",
    "channel_stats_router",
    "channels_router",
    "health_router",
    "niches_router",
    "search_router",
    "videos_router",
]
