"""FastAPI dependency providers.

Each `Depends(...)` returns one port or use case. Providers pull from
`request.app.state`, where the lifespan handler installs them at startup.
Tests can install a custom state via `app.dependency_overrides` or by
passing an already-built state into `create_app(state=...)`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from fastapi import Request

if TYPE_CHECKING:
    from youtube_trending.application.get_channel_stats import GetChannelStats
    from youtube_trending.application.list_trending_videos import ListTrendingVideos
    from youtube_trending.application.refresh_cache import RefreshCache
    from youtube_trending.application.score_niche import ScoreNiche
    from youtube_trending.application.search_channels import SearchChannels
    from youtube_trending.application.search_videos import SearchVideos
    from youtube_trending.config import Settings
    from youtube_trending.ports.cache import Cache
    from youtube_trending.ports.clock import Clock
    from youtube_trending.ports.logger import Logger
    from youtube_trending.ports.video_repository import VideoRepository


def get_settings(request: Request) -> Settings:
    return cast("Settings", request.app.state.settings)


def get_logger(request: Request) -> Logger:
    return cast("Logger", request.app.state.logger)


def get_clock(request: Request) -> Clock:
    return cast("Clock", request.app.state.clock)


def get_cache(request: Request) -> Cache:
    return cast("Cache", request.app.state.cache)


def get_video_repo(request: Request) -> VideoRepository:
    return cast("VideoRepository", request.app.state.repo)


def get_list_videos_uc(request: Request) -> ListTrendingVideos:
    return cast("ListTrendingVideos", request.app.state.list_videos_uc)


def get_refresh_cache_uc(request: Request) -> RefreshCache:
    return cast("RefreshCache", request.app.state.refresh_cache_uc)


def get_search_videos_uc(request: Request) -> SearchVideos:
    return cast("SearchVideos", request.app.state.search_videos_uc)


def get_search_channels_uc(request: Request) -> SearchChannels:
    return cast("SearchChannels", request.app.state.search_channels_uc)


def get_channel_stats_uc(request: Request) -> GetChannelStats:
    return cast("GetChannelStats", request.app.state.channel_stats_uc)


def get_score_niche_uc(request: Request) -> ScoreNiche:
    return cast("ScoreNiche", request.app.state.score_niche_uc)


__all__ = [
    "get_cache",
    "get_channel_stats_uc",
    "get_clock",
    "get_list_videos_uc",
    "get_logger",
    "get_refresh_cache_uc",
    "get_score_niche_uc",
    "get_search_channels_uc",
    "get_search_videos_uc",
    "get_settings",
    "get_video_repo",
]
