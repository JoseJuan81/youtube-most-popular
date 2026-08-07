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

from youtube_trending.domain.channel_stats import ChannelStats
from youtube_trending.domain.models import (
    Channel,
    ChannelId,
    Language,
    Region,
    Thumbnail,
    Video,
    VideoId,
)
from youtube_trending.domain.niche import SearchForScoringResult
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


def _make_channel_id(stub: str) -> str:
    """Pad a short stub to a valid 24-char YouTube channel id starting with `UC`.

    Real channel ids look like `UC_x5XG1OV2P6uZZ5FSM9Ttw` (UC + 22 alphanumerics).
    Tests just need the shape to be parseable; we deterministically derive the
    id from the video id so different fixtures can never collide. Underscores
    in the stub are replaced so the result passes the parser's `isalnum` check.
    """
    cleaned = stub.replace("_", "X")
    suffix = cleaned.rjust(22, "X")
    return f"UC{suffix}"


SAMPLE_CHANNEL_IDS: dict[str, str] = {
    s.id: _make_channel_id(s.id) for s in SAMPLE_VIDEOS
}


class FakeVideoRepository:
    """Returns a fixed list of `Video` / `Channel` objects, in the order provided.

    Records every call so tests can assert how many times the repo was hit
    (i.e. whether the cache was used).
    """

    def __init__(
        self,
        videos: tuple[Video, ...] | None = None,
        channels: tuple[Channel, ...] | None = None,
        channel_stats: tuple[ChannelStats, ...] | None = None,
        total_search_results: int = 35_000,
    ) -> None:
        self.videos: tuple[Video, ...] = videos if videos is not None else self._default_videos()
        self.channels: tuple[Channel, ...] = (
            channels if channels is not None else self._default_channels()
        )
        self.channel_stats: tuple[ChannelStats, ...] = (
            channel_stats if channel_stats is not None else self._default_channel_stats()
        )
        self.total_search_results = total_search_results
        self.calls: list[tuple[Region, Language, int]] = []
        # Search-specific call log: (query, region, language, max_videos).
        # Stored separately so trending tests can stay oblivious to search.
        self.search_calls: list[tuple[str, Region, Language, int]] = []
        # Date params from `fetch_search` are recorded here (parallel to
        # `search_calls` by index) so date-filter tests can assert on them
        # without changing the 4-tuple shape that older tests unpack.
        self.search_date_calls: list[tuple[datetime | None, datetime | None]] = []
        # video_duration + channel_id params from `fetch_search` live in
        # their own parallel list so filter tests can introspect what the
        # route forwarded to the adapter without a 7-tuple unpacking dance.
        self.search_filter_calls: list[tuple[str | None, str | None]] = []
        # Native `order` + `video_category_id` forwarded to `fetch_search`,
        # parallel to `search_calls`. Kept separate so existing tests that
        # unpack `search_filter_calls` as 2-tuples stay intact.
        self.search_native_calls: list[tuple[str | None, int | None]] = []
        # `video_category_id` forwarded to `fetch_trending`, parallel to `calls`.
        self.trending_category_calls: list[int | None] = []
        self.channel_search_calls: list[tuple[str, Region, Language, int]] = []
        # topic_id params from `fetch_channels` — same trick as above.
        self.channel_search_topic_calls: list[str | None] = []
        self.channel_search_order_calls: list[str | None] = []
        self.channel_stats_calls: list[tuple[ChannelId, ...]] = []
        self.scoring_calls: list[tuple[str, Region | None, Language, int]] = []

    async def fetch_trending(
        self,
        region: Region,
        language: Language,
        max_videos: int,
        *,
        video_category_id: int | None = None,
    ) -> list[Video]:
        self.calls.append((region, language, max_videos))
        self.trending_category_calls.append(video_category_id)
        # Trim to max_videos to mirror the real adapter's behavior.
        return list(self.videos[:max_videos])

    async def fetch_search(
        self,
        query: str,
        region: Region,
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
        self.search_calls.append((query, region, language, max_videos))
        self.search_date_calls.append((published_after, published_before))
        self.search_filter_calls.append(
            (video_duration, str(channel_id) if channel_id is not None else None)
        )
        self.search_native_calls.append((order, video_category_id))
        # Trim to max_videos to mirror the real adapter's behavior. The
        # same fixture is used for trending + search — that's intentional:
        # it keeps the two surfaces independent in the test, while letting
        # us reuse the canonical sample videos.
        return list(self.videos[:max_videos])

    async def fetch_channels(
        self,
        query: str,
        region: Region,
        language: Language,
        max_results: int,
        *,
        topic_id: str | None = None,
        order: str | None = None,
    ) -> list[Channel]:
        self.channel_search_calls.append((query, region, language, max_results))
        self.channel_search_topic_calls.append(topic_id)
        self.channel_search_order_calls.append(order)
        return list(self.channels[:max_results])

    async def fetch_channel_stats(self, ids: list[ChannelId]) -> list[ChannelStats]:
        self.channel_stats_calls.append(tuple(ids))
        by_id = {item.id: item for item in self.channel_stats}
        return [by_id[channel_id] for channel_id in ids if channel_id in by_id]

    async def fetch_search_for_scoring(
        self,
        query: str,
        region: Region | None,
        language: Language,
        max_videos: int,
    ) -> SearchForScoringResult:
        self.scoring_calls.append((query, region, language, max_videos))
        return SearchForScoringResult(
            videos=self.videos[:max_videos],
            total_results_youtube=self.total_search_results,
        )

    @staticmethod
    def _default_channel_stats() -> tuple[ChannelStats, ...]:
        return tuple(
            ChannelStats(
                id=channel.id,
                title=channel.title,
                custom_url=channel.custom_url,
                thumbnail_url=channel.thumbnail.url,
                subscriber_count=channel.subscriber_count,
                video_count=channel.video_count or 0,
                view_count=(channel.subscriber_count or 0) * 10,
                hidden_subscriber_count=channel.subscriber_count is None,
                created_at=channel.published_at,
                country="ES",
                avg_views_per_video=(
                    (channel.subscriber_count or 0) * 10 / channel.video_count
                    if channel.video_count
                    else None
                ),
                views_per_subscriber=(
                    10.0 if channel.subscriber_count else None
                ),
            )
            for channel in FakeVideoRepository._default_channels()
        )

    @staticmethod
    def _default_videos() -> tuple[Video, ...]:
        return tuple(
            Video(
                id=VideoId(s.id),
                title=s.title,
                channel_title=f"channel_{s.id}",
                channel_id=ChannelId(SAMPLE_CHANNEL_IDS[s.id]),
                view_count=s.views,
                published_at=datetime(2024, 1, 1, tzinfo=UTC),
                thumbnail=Thumbnail(url=f"https://x/{s.id}.jpg", width=320, height=180),
            )
            for s in SAMPLE_VIDEOS
        )

    @staticmethod
    def _default_channels() -> tuple[Channel, ...]:
        # Channel ids MUST match the ones the default videos carry
        # (`SAMPLE_CHANNEL_IDS`) so enrichment flows like the niche-score
        # `channel_stats` lookup can resolve them. Without this alignment
        # the fake would return nothing for any query whose videos and
        # channels share a sample set, hiding wiring bugs.
        return tuple(
            Channel(
                id=ChannelId(SAMPLE_CHANNEL_IDS[s.id]),
                title=f"channel_{s.id}",
                description=f"description for {s.id}",
                thumbnail=Thumbnail(
                    url=f"https://x/{s.id}.jpg", width=320, height=180
                ),
                published_at=datetime(2024, 1, 1, tzinfo=UTC),
                subscriber_count=s.views,
                video_count=10,
                custom_url=f"@channel_{s.id}",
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
        channel_id=ChannelId(_make_channel_id(id_)),
        view_count=views,
        published_at=datetime(2024, 1, 1, tzinfo=UTC),
        thumbnail=Thumbnail(url=f"https://x/{id_}.jpg", width=320, height=180),
    )


def make_channel(*, stub: str, subscribers: int = 1000, videos: int = 10) -> Channel:
    """Convenience builder for tests that need a single Channel."""
    return Channel(
        id=ChannelId(_make_channel_id(stub)),
        title=f"channel_{stub}",
        description=f"description for {stub}",
        thumbnail=Thumbnail(url=f"https://x/{stub}.jpg", width=320, height=180),
        published_at=datetime(2024, 1, 1, tzinfo=UTC),
        subscriber_count=subscribers,
        video_count=videos,
        custom_url=f"@{stub}",
    )
