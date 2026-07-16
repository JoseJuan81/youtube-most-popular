"""Integration-test fixtures.

Builds a FastAPI app with a `FakeVideoRepository` injected — so the tests
exercise the full route → use case → cache path without ever touching the
network. `MemoryCacheAdapter` is the real adapter (in-memory, no I/O).
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from youtube_trending.domain.models import (
    ChannelId,
    Language,
    Region,
    Thumbnail,
    Video,
    VideoId,
)
from youtube_trending.main import create_app


@dataclass(frozen=True, slots=True)
class _SampleVideo:
    """Helper for building canned videos."""

    id: str
    title: str
    views: int


SAMPLE_VIDEOS: tuple[_SampleVideo, ...] = (
    _SampleVideo("vid_a", "Top video", 1_000_000),
    _SampleVideo("vid_b", "Mid video", 500_000),
    _SampleVideo("vid_c", "Low video", 100_000),
)


class FakeVideoRepository:
    """Returns a fixed list of `Video` objects, in the order provided.

    Records every call so tests can assert how many times the repo was hit
    (i.e. whether the cache was used).
    """

    def __init__(self, videos: tuple[Video, ...] | None = None) -> None:
        self.videos: tuple[Video, ...] = videos if videos is not None else self._default()
        self.calls: list[tuple[Region, Language, int]] = []

    async def fetch_trending(
        self,
        region: Region,
        language: Language,
        max_videos: int,
    ) -> list[Video]:
        self.calls.append((region, language, max_videos))
        # Trim to max_videos to mirror the real adapter's behavior.
        return list(self.videos[:max_videos])

    @staticmethod
    def _default() -> tuple[Video, ...]:
        return tuple(
            Video(
                id=VideoId(s.id),
                title=s.title,
                channel_title=f"channel_{s.id}",
                channel_id=ChannelId(f"UC_{s.id}"),
                view_count=s.views,
                published_at=datetime(2024, 1, 1, tzinfo=UTC),
                thumbnail=Thumbnail(url=f"https://x/{s.id}.jpg", width=320, height=180),
            )
            for s in SAMPLE_VIDEOS
        )


@pytest.fixture
def fake_repo() -> FakeVideoRepository:
    return FakeVideoRepository()


@pytest.fixture
def app(fake_repo: FakeVideoRepository) -> Iterator[tuple[TestClient, FastAPI, FakeVideoRepository]]:
    """Build a FastAPI app whose repo is the fake, everything else is real."""
    application = create_app(state={"repo": fake_repo})
    with TestClient(application) as client:
        yield client, application, fake_repo


@pytest.fixture
def client(app: tuple[TestClient, FastAPI, FakeVideoRepository]) -> TestClient:
    return app[0]


@pytest.fixture
def fake_repo_from_app(
    app: tuple[TestClient, FastAPI, FakeVideoRepository],
) -> FakeVideoRepository:
    return app[2]


@pytest.fixture
def fastapi_app(app: tuple[TestClient, FastAPI, FakeVideoRepository]) -> FastAPI:
    return app[1]


def make_video(*, id_: str, views: int) -> Video:
    """Convenience builder for tests that need a single Video."""
    return Video(
        id=VideoId(id_),
        title=f"title_{id_}",
        channel_title=f"ch_{id_}",
        channel_id=ChannelId(f"UC_{id_}"),
        view_count=views,
        published_at=datetime(2024, 1, 1, tzinfo=UTC),
        thumbnail=Thumbnail(url=f"https://x/{id_}.jpg", width=320, height=180),
    )
