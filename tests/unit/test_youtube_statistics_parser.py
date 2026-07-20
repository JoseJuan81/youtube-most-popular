"""Unit tests for the YouTube `videos.list?part=statistics` parser.

This parser is intentionally narrow — it only needs the view count. The
full `videos.list` parser would raise on a statistics-only response because
it requires a snippet block.
"""

from __future__ import annotations

from typing import Any

import pytest

from youtube_trending.adapters.youtube.statistics_parser import (
    parse_statistics_response,
)
from youtube_trending.domain.errors import YouTubeParseError


def _build_item(*, video_id: str, view_count: Any = "100") -> dict[str, Any]:
    return {"id": video_id, "statistics": {"viewCount": view_count}}


# ── happy path ─────────────────────────────────────────────────────────────


def test_parses_single_item_string_view_count() -> None:
    payload = {"items": [_build_item(video_id="abc123", view_count="12345")]}
    assert parse_statistics_response(payload) == {"abc123": 12345}


def test_parses_single_item_int_view_count() -> None:
    """Some endpoints return viewCount as an int (defensive acceptance)."""
    payload = {"items": [_build_item(video_id="abc123", view_count=999)]}
    assert parse_statistics_response(payload) == {"abc123": 999}


def test_parses_multiple_items_in_order() -> None:
    payload = {
        "items": [
            _build_item(video_id="aaa111", view_count="10"),
            _build_item(video_id="bbb222", view_count="200"),
            _build_item(video_id="ccc333", view_count="3000"),
        ]
    }
    result = parse_statistics_response(payload)
    assert result == {"aaa111": 10, "bbb222": 200, "ccc333": 3000}


def test_empty_items_returns_empty_map() -> None:
    assert parse_statistics_response({"items": []}) == {}


# ── defensive coercions (partial response is still useful) ────────────────


def test_item_missing_view_count_is_skipped() -> None:
    """An item without a view count is dropped, not raised — partial data
    is better than no data because the caller falls back to 0 for the id."""
    payload = {
        "items": [
            _build_item(video_id="aaa111", view_count="10"),
            {"id": "bbb222"},  # no statistics
            _build_item(video_id="ccc333", view_count="3000"),
        ]
    }
    assert parse_statistics_response(payload) == {"aaa111": 10, "ccc333": 3000}


def test_item_with_non_digit_view_count_is_skipped() -> None:
    payload = {
        "items": [
            _build_item(video_id="aaa111", view_count="not-a-number"),
            _build_item(video_id="bbb222", view_count="42"),
        ]
    }
    assert parse_statistics_response(payload) == {"bbb222": 42}


def test_item_missing_id_is_skipped() -> None:
    payload = {
        "items": [
            {"statistics": {"viewCount": "10"}},  # no id
            _build_item(video_id="bbb222", view_count="20"),
        ]
    }
    assert parse_statistics_response(payload) == {"bbb222": 20}


def test_non_dict_item_is_skipped() -> None:
    payload = {
        "items": [
            "not a dict",
            _build_item(video_id="bbb222", view_count="20"),
        ]
    }
    assert parse_statistics_response(payload) == {"bbb222": 20}


def test_statistics_not_dict_is_skipped() -> None:
    payload = {
        "items": [
            {"id": "aaa111", "statistics": "garbage"},
            _build_item(video_id="bbb222", view_count="20"),
        ]
    }
    assert parse_statistics_response(payload) == {"bbb222": 20}


# ── payload-level errors ───────────────────────────────────────────────────


def test_non_dict_payload_rejected() -> None:
    with pytest.raises(YouTubeParseError, match="payload is not a dict"):
        parse_statistics_response("not a dict")


def test_missing_items_rejected() -> None:
    with pytest.raises(YouTubeParseError, match="'items' is missing"):
        parse_statistics_response({"kind": "youtube#videoListResponse"})


def test_items_not_list_rejected() -> None:
    with pytest.raises(YouTubeParseError, match="'items' is missing"):
        parse_statistics_response({"items": "nope"})
