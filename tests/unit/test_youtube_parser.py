"""Unit tests for the YouTube JSON → domain.Video parser."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from youtube_trending.adapters.youtube.parser import (
    parse_video_item,
    parse_video_list_response,
)
from youtube_trending.domain.errors import YouTubeParseError

# ── happy path ─────────────────────────────────────────────────────────────


def test_parses_fixture_response(youtube_trending_response: dict[str, Any]) -> None:
    videos = parse_video_list_response(youtube_trending_response)
    assert len(videos) == 2

    rick = videos[0]
    assert str(rick.id) == "dQw4w9WgXcQ"
    assert rick.title == "Rick Astley - Never Gonna Give You Up (Official Music Video)"
    assert rick.channel_title == "Rick Astley"
    assert str(rick.channel_id) == "UCuAXFkgsw1L7xaCfnd5JJOw"
    assert rick.view_count == 1_500_000_000
    assert rick.published_at == datetime(2009, 10, 25, 6, 57, 33, tzinfo=UTC)
    # Fixture has maxres absent, standard present → standard wins.
    assert rick.thumbnail.url.endswith("/sddefault.jpg")
    assert rick.thumbnail.width == 640
    assert rick.thumbnail.height == 480

    zoo = videos[1]
    assert str(zoo.id) == "jNQXAC9IVRw"
    assert zoo.view_count == 275_000_000
    assert zoo.published_at == datetime(2005, 4, 23, 22, 52, 7, tzinfo=UTC)
    # Fixture only has default + medium → medium wins.
    assert zoo.thumbnail.url.endswith("/mqdefault.jpg")


def test_parses_single_item_directly(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    video = parse_video_item(item)
    assert str(video.id) == "dQw4w9WgXcQ"
    assert video.view_count == 1_500_000_000


# ── payload shape ──────────────────────────────────────────────────────────


def test_non_dict_payload_rejected() -> None:
    with pytest.raises(YouTubeParseError, match="payload is not a dict"):
        parse_video_list_response("not a dict")


def test_missing_items_rejected() -> None:
    with pytest.raises(YouTubeParseError, match="'items' is missing"):
        parse_video_list_response({"kind": "youtube#videoListResponse"})


def test_items_not_list_rejected() -> None:
    with pytest.raises(YouTubeParseError, match="'items' is missing"):
        parse_video_list_response({"items": "nope"})


def test_empty_items_returns_empty_list() -> None:
    assert parse_video_list_response({"items": []}) == []


def test_item_not_dict_rejected() -> None:
    with pytest.raises(YouTubeParseError, match=r"item\[0\] is not a dict"):
        parse_video_list_response({"items": ["not a dict"]})


def test_missing_id_rejected() -> None:
    payload = {"items": [{"snippet": {}, "statistics": {"viewCount": "1"}}]}
    with pytest.raises(YouTubeParseError, match=r"item\[0\].id"):
        parse_video_list_response(payload)


# ── snippet errors ─────────────────────────────────────────────────────────


def test_missing_snippet_rejected(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    del item["snippet"]
    with pytest.raises(YouTubeParseError, match="snippet is missing"):
        parse_video_list_response(youtube_trending_response)


def test_missing_title_rejected(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    del item["snippet"]["title"]
    with pytest.raises(YouTubeParseError, match=r"snippet\.title is missing"):
        parse_video_list_response(youtube_trending_response)


def test_empty_title_rejected(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    item["snippet"]["title"] = ""
    with pytest.raises(YouTubeParseError, match=r"snippet\.title is missing"):
        parse_video_list_response(youtube_trending_response)


def test_missing_channel_id_rejected(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    del item["snippet"]["channelId"]
    with pytest.raises(YouTubeParseError, match=r"snippet\.channelId is missing"):
        parse_video_list_response(youtube_trending_response)


def test_missing_channel_title_rejected(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    del item["snippet"]["channelTitle"]
    with pytest.raises(YouTubeParseError, match=r"snippet\.channelTitle is missing"):
        parse_video_list_response(youtube_trending_response)


def test_invalid_published_at_rejected(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    item["snippet"]["publishedAt"] = "not a date"
    with pytest.raises(YouTubeParseError, match="publishedAt is not valid ISO 8601"):
        parse_video_list_response(youtube_trending_response)


def test_missing_published_at_rejected(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    del item["snippet"]["publishedAt"]
    with pytest.raises(YouTubeParseError, match=r"publishedAt is missing"):
        parse_video_list_response(youtube_trending_response)


def test_naive_published_at_assumed_utc(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    # ISO without offset
    item["snippet"]["publishedAt"] = "2009-10-25T06:57:33"
    video = parse_video_list_response(youtube_trending_response)[0]
    assert video.published_at.tzinfo is UTC
    assert video.published_at == datetime(2009, 10, 25, 6, 57, 33, tzinfo=UTC)


# ── statistics errors ──────────────────────────────────────────────────────


def test_missing_statistics_rejected(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    del item["statistics"]
    with pytest.raises(YouTubeParseError, match="statistics is missing"):
        parse_video_list_response(youtube_trending_response)


def test_missing_view_count_rejected(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    del item["statistics"]["viewCount"]
    with pytest.raises(YouTubeParseError, match="viewCount is missing"):
        parse_video_list_response(youtube_trending_response)


def test_non_numeric_view_count_rejected(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    item["statistics"]["viewCount"] = "not a number"
    with pytest.raises(YouTubeParseError, match="viewCount is missing"):
        parse_video_list_response(youtube_trending_response)


def test_int_view_count_accepted(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    item["statistics"]["viewCount"] = 42
    video = parse_video_list_response(youtube_trending_response)[0]
    assert video.view_count == 42


# ── thumbnail preference ───────────────────────────────────────────────────


def test_thumbnail_prefers_maxres(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    item["snippet"]["thumbnails"]["maxres"] = {
        "url": "https://i.ytimg.com/vi/dQw4w9WgXcQ/maxresdefault.jpg",
        "width": 1280,
        "height": 720,
    }
    video = parse_video_list_response(youtube_trending_response)[0]
    assert video.thumbnail.url.endswith("/maxresdefault.jpg")
    assert video.thumbnail.width == 1280


def test_thumbnail_skips_unusable_entries(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    item["snippet"]["thumbnails"] = {
        "default": {"url": "https://x/default.jpg", "width": 120, "height": 90},
        "high": {"url": "", "width": 480, "height": 360},  # empty URL
        "medium": {"width": 320, "height": 180},  # missing URL
    }
    video = parse_video_list_response(youtube_trending_response)[0]
    assert video.thumbnail.url == "https://x/default.jpg"


def test_thumbnail_missing_width_height(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    item["snippet"]["thumbnails"] = {
        "high": {"url": "https://x/hq.jpg"},
    }
    video = parse_video_list_response(youtube_trending_response)[0]
    assert video.thumbnail.url == "https://x/hq.jpg"
    assert video.thumbnail.width == 0
    assert video.thumbnail.height == 0


def test_missing_thumbnails_rejected(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    del item["snippet"]["thumbnails"]
    with pytest.raises(YouTubeParseError, match="thumbnails is missing"):
        parse_video_list_response(youtube_trending_response)


def test_thumbnails_with_no_usable_entry_rejected(
    youtube_trending_response: dict[str, Any],
) -> None:
    item = youtube_trending_response["items"][0]
    item["snippet"]["thumbnails"] = {"medium": {"width": 320}}  # no URL
    with pytest.raises(YouTubeParseError, match="no usable entry"):
        parse_video_list_response(youtube_trending_response)


def test_empty_thumbnails_rejected(youtube_trending_response: dict[str, Any]) -> None:
    item = youtube_trending_response["items"][0]
    item["snippet"]["thumbnails"] = {}
    with pytest.raises(YouTubeParseError, match="thumbnails is missing"):
        parse_video_list_response(youtube_trending_response)
