"""Unit tests for the `ListTrendingVideos` use case's language filter.

These tests pin down the post-fetch behaviour that compensates for YouTube's
`videos.list?chart=mostPopular` ignoring `relevanceLanguage`. The use case
must drop videos whose `defaultAudioLanguage` clearly contradicts the
requested language and keep videos with no tag (so we don't penalise older
uploads that lack the metadata).
"""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

from youtube_trending.application.list_trending_videos import ListTrendingVideos
from youtube_trending.domain.models import (
    ChannelId,
    Language,
    Region,
    Thumbnail,
    Video,
    VideoId,
)


def _video(
    *,
    vid: str = "abc",
    title: str = "T",
    lang: str | None = None,
) -> Video:
    """Minimal `Video` factory — only the fields the filter actually reads."""
    return Video(
        id=VideoId(vid),
        title=title,
        channel_title="C",
        channel_id=ChannelId("UC" + "x" * 22),
        view_count=0,
        published_at=datetime(2026, 1, 1, tzinfo=UTC),
        thumbnail=Thumbnail(url="https://i.ytimg.com/vi/abc/hqdefault.jpg", width=120, height=90),
        default_audio_language=lang,
    )


class _StaticDeps:
    """Bundle of deps the filter doesn't need — kept inline to avoid
    pulling the whole use-case wiring into a unit test."""

    def __init__(self) -> None:
        self.repo = SimpleNamespace(fetch_trending=None)
        self.cache = SimpleNamespace(get=lambda _k: None, set=lambda _k, _v: None)
        self.clock = SimpleNamespace(now=lambda: datetime(2026, 1, 1, tzinfo=UTC))


def test_filter_keeps_videos_without_audio_language_tag() -> None:
    """Unknown-language videos are kept (soft filter, not hard exclude)."""
    _ = _StaticDeps()  # noqa: F841 — referenced via type only
    videos = (_video(vid="a", lang=None), _video(vid="b", lang=None))
    out = ListTrendingVideos._filter_by_language(videos, Language("es"))
    assert [v.id for v in out] == [VideoId("a"), VideoId("b")]


def test_filter_keeps_videos_matching_prefix() -> None:
    """BCP-47 prefix match: `es` keeps `es`, `es-419`, `es-MX`."""
    videos = (
        _video(vid="a", lang="es"),
        _video(vid="b", lang="es-419"),
        _video(vid="c", lang="es-MX"),
    )
    out = ListTrendingVideos._filter_by_language(videos, Language("es"))
    assert [v.id for v in out] == [VideoId("a"), VideoId("b"), VideoId("c")]


def test_filter_drops_videos_with_wrong_audio_language() -> None:
    """Videos tagged with a different language are dropped."""
    videos = (
        _video(vid="a", lang="en"),  # wrong
        _video(vid="b", lang="zh-CN"),  # wrong
        _video(vid="c", lang="es"),  # right
        _video(vid="d", lang=None),  # unknown → kept
    )
    out = ListTrendingVideos._filter_by_language(videos, Language("es"))
    assert [v.id for v in out] == [VideoId("c"), VideoId("d")]


def test_filter_for_chinese_drops_english_videos() -> None:
    """Regression: user's bug — Chinese selection returned English videos."""
    videos = (
        _video(vid="en1", lang="en"),
        _video(vid="en2", lang="en-US"),
        _video(vid="zh1", lang="zh-CN"),
        _video(vid="zh2", lang="zh-TW"),
        _video(vid="unk", lang=None),
    )
    out = ListTrendingVideos._filter_by_language(videos, Language("zh"))
    assert {str(v.id) for v in out} == {"zh1", "zh2", "unk"}


def test_filter_is_case_insensitive() -> None:
    """YouTube returns BCP-47 in mixed case in some endpoints; normalise."""
    videos = (_video(vid="a", lang="EN"), _video(vid="b", lang="Zh-CN"))
    out = ListTrendingVideos._filter_by_language(videos, Language("en"))
    assert [v.id for v in out] == [VideoId("a")]
