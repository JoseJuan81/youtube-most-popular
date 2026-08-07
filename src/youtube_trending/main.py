"""FastAPI application factory — composition root.

Wires settings → adapters → use cases → routes. The lifespan owns the
`httpx.AsyncClient` so the YouTube adapter can make real HTTP calls.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from youtube_trending import __version__
from youtube_trending.adapters.cache.memory_cache import MemoryCacheAdapter
from youtube_trending.adapters.clock.system_clock import SystemClock
from youtube_trending.adapters.logger.structlog_logger import (
    StructlogLogger,
    configure_structlog,
)
from youtube_trending.adapters.youtube.client import YouTubeHttpAdapter
from youtube_trending.api.error_handlers import register_error_handlers
from youtube_trending.api.routes import (
    cache_router,
    channel_stats_router,
    channels_router,
    health_router,
    niches_router,
    search_router,
    videos_router,
)
from youtube_trending.application import (
    GetChannelStats,
    ListTrendingVideos,
    RefreshCache,
    ScoreNiche,
    SearchChannels,
    SearchVideos,
)
from youtube_trending.config import Settings, get_settings

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

# Cap channel search results to one YouTube `search.list` page (≤50).
_CHANNEL_MAX_RESULTS: int = 50


def create_app(
    settings: Settings | None = None,
    *,
    state: dict[str, Any] | None = None,
) -> FastAPI:
    """Build a fully configured FastAPI app.

    Parameters
    ----------
    settings:
        Override the process-wide settings. If `None`, calls `get_settings()`.
    state:
        Pre-populated `app.state` overrides. Used by tests to inject fakes.
    """
    cfg = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_structlog(cfg.log_level)
        logger = StructlogLogger("youtube_trending")
        clock = SystemClock()
        cache = MemoryCacheAdapter()

        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0)) as client:
            real_repo = YouTubeHttpAdapter(client=client, settings=cfg, logger=logger)
            app.state.settings = cfg
            app.state.logger = logger
            app.state.clock = clock
            app.state.cache = cache
            # Defaults; `state` overrides may swap them before use cases are built.
            app.state.repo = real_repo
            # Apply test overrides (or any caller-supplied wiring) BEFORE the
            # use cases are constructed, so they bind to the swapped `repo`.
            if state:
                for key, value in state.items():
                    setattr(app.state, key, value)

            repo = app.state.repo
            # Built first so the video use cases can reuse it to enrich each
            # result with channel subscriber counts (the outlier signal).
            app.state.channel_stats_uc = GetChannelStats(
                repo=repo,
                cache=cache,
                clock=clock,
                logger=logger,
                cache_ttl_seconds=24 * 60 * 60,
            )
            app.state.list_videos_uc = ListTrendingVideos(
                repo=repo,
                cache=cache,
                clock=clock,
                logger=logger,
                cache_ttl_seconds=cfg.cache_ttl_seconds,
                youtube_fetch_pages=cfg.youtube_fetch_pages,
                youtube_language=cfg.youtube_language,
                get_channel_stats=app.state.channel_stats_uc,
            )
            app.state.refresh_cache_uc = RefreshCache(
                repo=repo,
                cache=cache,
                clock=clock,
                logger=logger,
                cache_ttl_seconds=cfg.cache_ttl_seconds,
                youtube_fetch_pages=cfg.youtube_fetch_pages,
                youtube_language=cfg.youtube_language,
            )
            app.state.search_videos_uc = SearchVideos(
                repo=repo,
                cache=cache,
                clock=clock,
                logger=logger,
                cache_ttl_seconds=cfg.youtube_search_ttl_seconds,
                youtube_fetch_pages=cfg.youtube_fetch_pages,
                youtube_language=cfg.youtube_language,
                get_channel_stats=app.state.channel_stats_uc,
            )
            app.state.search_channels_uc = SearchChannels(
                repo=repo,
                cache=cache,
                clock=clock,
                logger=logger,
                cache_ttl_seconds=cfg.youtube_search_ttl_seconds,
                max_results=_CHANNEL_MAX_RESULTS,
                youtube_language=cfg.youtube_language,
            )
            app.state.score_niche_uc = ScoreNiche(
                repo=repo,
                cache=cache,
                clock=clock,
                logger=logger,
                # Shared with the /channels/stats endpoint so a niche query
                # that overlaps with another one (or with the on-demand
                # channel stats endpoint) hits the same cache bucket.
                channel_stats_uc=app.state.channel_stats_uc,
                youtube_language=cfg.youtube_language,
            )
            yield

    app = FastAPI(
        title="YouTube Trending",
        version=__version__,
        description="Local viewer for YouTube trending videos, reordered by view count.",
        docs_url="/api/v1/docs",
        redoc_url="/api/v1/redoc",
        openapi_url="/api/v1/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[cfg.frontend_origin],
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    # Error handlers need the logger, so we install them after lifespan begins.
    # We attach a noop logger for the brief startup window — the real one is
    # attached via the same hook on the first request. To keep things simple,
    # we install a default logger here and let lifespan swap it.
    bootstrap_logger = StructlogLogger("youtube_trending.bootstrap")
    register_error_handlers(app, bootstrap_logger)

    api_prefix = "/api/v1"
    app.include_router(health_router, prefix=api_prefix)
    app.include_router(videos_router, prefix=api_prefix)
    app.include_router(search_router, prefix=api_prefix)
    app.include_router(channels_router, prefix=api_prefix)
    app.include_router(channel_stats_router, prefix=api_prefix)
    app.include_router(niches_router, prefix=api_prefix)
    app.include_router(cache_router, prefix=api_prefix)

    return app


# Module-level app for `uv run fastapi dev src/youtube_trending/main.py`.
app = create_app()
