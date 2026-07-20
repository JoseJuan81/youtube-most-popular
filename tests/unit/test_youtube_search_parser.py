"""Unit tests for the YouTube `search.list` JSON → domain.Video parser."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from youtube_trending.adapters.youtube.parser import parse_search_list_response
from youtube_trending.domain.errors import YouTubeParseError


def _build_item(
    *,
    video_id: str = "abc12345678",
    kind: str = "youtube#video",
    title: str = "Pilates for Beginners",
    channel_id: str = "UC" + "x" * 22,
    channel_title: str = "Pilates Channel",
    published_at: str = "2024-05-01T10:00:00Z",
    thumbnails: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if thumbnails is None:
        thumbnails = {
            "high": {"url": "https://i.ytimg.com/vi/abc12345678/hqdefault.jpg", "width": 480, "height": 360},
        }
    return {
        "id": {"kind": kind, "videoId": video_id},
        "snippet": {
            "title": title,
            "channelId": channel_id,
            "channelTitle": channel_title,
            "publishedAt": published_at,
            "thumbnails": thumbnails,
        },
    }


# ── happy path ─────────────────────────────────────────────────────────────


def test_parses_single_video_item() -> None:
    payload = {"items": [_build_item()]}
    videos = parse_search_list_response(payload)
    assert len(videos) == 1
    v = videos[0]
    assert str(v.id) == "abc12345678"
    assert v.title == "Pilates for Beginners"
    assert str(v.channel_id) == "UCxxxxxxxxxxxxxxxxxxxxxx"
    assert v.channel_title == "Pilates Channel"
    # search.list has no statistics → view_count is 0.
    assert v.view_count == 0
    assert v.published_at == datetime(2024, 5, 1, 10, 0, 0, tzinfo=UTC)
    assert v.thumbnail.url.endswith("/hqdefault.jpg")


def test_parses_multiple_items_in_order() -> None:
    payload = {"items": [_build_item(video_id="vid_one11111"), _build_item(video_id="vid_two22222")]}
    videos = parse_search_list_response(payload)
    assert [str(v.id) for v in videos] == ["vid_one11111", "vid_two22222"]


def test_thumbnail_prefers_maxres() -> None:
    item = _build_item(
        thumbnails={
            "maxres": {"url": "https://i.ytimg.com/vi/abc12345678/maxresdefault.jpg", "width": 1280, "height": 720},
            "high": {"url": "https://i.ytimg.com/vi/abc12345678/hqdefault.jpg", "width": 480, "height": 360},
        }
    )
    video = parse_search_list_response({"items": [item]})[0]
    assert video.thumbnail.url.endswith("/maxresdefault.jpg")
    assert video.thumbnail.width == 1280


# ── defensive coercions ────────────────────────────────────────────────────


def test_missing_channel_title_coerced_to_empty_string() -> None:
    item = _build_item()
    del item["snippet"]["channelTitle"]
    video = parse_search_list_response({"items": [item]})[0]
    assert video.channel_title == ""


def test_non_string_channel_title_coerced_to_empty_string() -> None:
    item = _build_item()
    item["snippet"]["channelTitle"] = 42  # type: ignore[assignment]
    video = parse_search_list_response({"items": [item]})[0]
    assert video.channel_title == ""


def test_non_string_title_coerced_to_empty_string() -> None:
    item = _build_item()
    item["snippet"]["title"] = None  # type: ignore[assignment]
    video = parse_search_list_response({"items": [item]})[0]
    assert video.title == ""


def test_missing_thumbnails_returns_empty_thumbnail() -> None:
    item = _build_item()
    del item["snippet"]["thumbnails"]
    video = parse_search_list_response({"items": [item]})[0]
    assert video.thumbnail.url == ""
    assert video.thumbnail.width == 0
    assert video.thumbnail.height == 0


def test_thumbnails_with_no_usable_entry_returns_empty_thumbnail() -> None:
    item = _build_item(thumbnails={"medium": {"width": 320}})  # no URL
    video = parse_search_list_response({"items": [item]})[0]
    assert video.thumbnail.url == ""


def test_missing_published_at_rejected() -> None:
    item = _build_item()
    del item["snippet"]["publishedAt"]
    with pytest.raises(YouTubeParseError, match="publishedAt is missing"):
        parse_search_list_response({"items": [item]})


def test_invalid_published_at_rejected() -> None:
    item = _build_item(published_at="not a date")
    with pytest.raises(YouTubeParseError, match="not valid ISO 8601"):
        parse_search_list_response({"items": [item]})


# ── skipped items (not failures) ───────────────────────────────────────────


def test_non_video_items_are_skipped() -> None:
    """A mixed response (channel + playlist + video) yields only videos."""
    payload = {
        "items": [
            _build_item(video_id="chanXXXXXXX1", kind="youtube#channel"),
            _build_item(video_id="playXXXXXXX1", kind="youtube#playlist"),
            _build_item(video_id="vid__XXXXXX01"),  # the only video result
        ]
    }
    videos = parse_search_list_response(payload)
    assert len(videos) == 1
    assert str(videos[0].id) == "vid__XXXXXX01"


def test_item_without_id_is_skipped() -> None:
    """A search hit with no usable id is dropped, not raised."""
    payload = {
        "items": [
            {"id": {"kind": "youtube#video"}, "snippet": {}},  # no videoId
            _build_item(video_id="vid__XXXXXX02"),
        ]
    }
    videos = parse_search_list_response(payload)
    assert len(videos) == 1
    assert str(videos[0].id) == "vid__XXXXXX02"


def test_item_without_snippet_is_skipped() -> None:
    payload = {
        "items": [
            {"id": {"kind": "youtube#video", "videoId": "abc12345678"}},  # no snippet
            _build_item(video_id="vid__XXXXXX03"),
        ]
    }
    videos = parse_search_list_response(payload)
    assert len(videos) == 1
    assert str(videos[0].id) == "vid__XXXXXX03"


def test_item_with_malformed_channel_id_is_skipped() -> None:
    """Channel ids must be 24 chars + `UC` prefix — bad shapes are skipped,
    not raised, so one weird hit doesn't poison the whole batch."""
    item = _build_item()
    item["snippet"]["channelId"] = "not-a-channel-id"
    payload = {
        "items": [
            item,
            _build_item(video_id="vid__XXXXXX04"),
        ]
    }
    videos = parse_search_list_response(payload)
    assert len(videos) == 1
    assert str(videos[0].id) == "vid__XXXXXX04"


def test_item_missing_channel_id_is_skipped() -> None:
    item = _build_item()
    del item["snippet"]["channelId"]
    payload = {
        "items": [
            item,
            _build_item(video_id="vid__XXXXXX05"),
        ]
    }
    videos = parse_search_list_response(payload)
    assert len(videos) == 1
    assert str(videos[0].id) == "vid__XXXXXX05"


# ── payload-level errors ───────────────────────────────────────────────────


def test_non_dict_payload_rejected() -> None:
    with pytest.raises(YouTubeParseError, match="payload is not a dict"):
        parse_search_list_response("not a dict")


def test_missing_items_rejected() -> None:
    with pytest.raises(YouTubeParseError, match="'items' is missing"):
        parse_search_list_response({"kind": "youtube#searchListResponse"})


def test_items_not_list_rejected() -> None:
    with pytest.raises(YouTubeParseError, match="'items' is missing"):
        parse_search_list_response({"items": "nope"})


def test_empty_items_returns_empty_list() -> None:
    assert parse_search_list_response({"items": []}) == []


def test_item_not_dict_rejected() -> None:
    with pytest.raises(YouTubeParseError, match=r"item\[0\] is not a dict"):
        parse_search_list_response({"items": ["not a dict"]})
