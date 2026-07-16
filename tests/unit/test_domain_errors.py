"""Unit tests for domain/errors.py.

Each error subclass: code, http_status, message, details.
"""

from __future__ import annotations

import pytest

from youtube_trending.domain.errors import (
    INTERNAL_ERROR,
    INVALID_LANGUAGE,
    INVALID_PAGE,
    INVALID_REGION,
    YOUTUBE_API_KEY_MISSING,
    YOUTUBE_NETWORK_ERROR,
    YOUTUBE_PARSE_ERROR,
    YOUTUBE_QUOTA_EXCEEDED,
    DomainError,
    InvalidLanguageError,
    InvalidPageError,
    InvalidRegionError,
    YouTubeApiKeyMissingError,
    YouTubeNetworkError,
    YouTubeParseError,
    YouTubeQuotaExceededError,
)


def test_base_domain_error_str() -> None:
    err = DomainError("boom")
    assert str(err) == "[INTERNAL_ERROR] boom"
    assert err.details == {}


def test_base_domain_error_with_details() -> None:
    err = DomainError("x", details={"a": 1})
    assert err.details == {"a": 1}


def test_base_domain_error_default_code() -> None:
    err = DomainError("x")
    assert err.code == INTERNAL_ERROR
    assert err.http_status == 500


# ── 400 validation errors ──────────────────────────────────────────────────


def test_invalid_region_error() -> None:
    err = InvalidRegionError("XX")
    assert err.code == INVALID_REGION
    assert err.http_status == 400
    assert "XX" in err.message
    assert err.details["value"] == "XX"
    assert isinstance(err, DomainError)


def test_invalid_language_error() -> None:
    err = InvalidLanguageError("zz")
    assert err.code == INVALID_LANGUAGE
    assert err.http_status == 400
    assert err.details["value"] == "zz"
    assert isinstance(err, DomainError)


def test_invalid_page_error() -> None:
    err = InvalidPageError(page=0, page_size=100, page_size_max=50)
    assert err.code == INVALID_PAGE
    assert err.http_status == 400
    assert err.details == {"page": 0, "page_size": 100, "page_size_max": 50}
    assert "0" in err.message and "100" in err.message


# ── 502/503 YouTube errors ────────────────────────────────────────────────


def test_youtube_api_key_missing_error() -> None:
    err = YouTubeApiKeyMissingError()
    assert err.code == YOUTUBE_API_KEY_MISSING
    assert err.http_status == 503
    assert "YOUTUBE_API_KEY" in err.message


def test_youtube_quota_exceeded_error() -> None:
    err = YouTubeQuotaExceededError()
    assert err.code == YOUTUBE_QUOTA_EXCEEDED
    assert err.http_status == 503
    assert "quota" in err.message.lower()


def test_youtube_network_error() -> None:
    err = YouTubeNetworkError("timeout after 5s")
    assert err.code == YOUTUBE_NETWORK_ERROR
    assert err.http_status == 502
    assert "timeout" in err.message
    assert err.details["cause"] == "timeout after 5s"


def test_youtube_parse_error() -> None:
    err = YouTubeParseError("missing 'items' key")
    assert err.code == YOUTUBE_PARSE_ERROR
    assert err.http_status == 502
    assert "items" in err.message
    assert err.details["reason"] == "missing 'items' key"


# ── raise + except round-trip ─────────────────────────────────────────────


def test_can_raise_and_catch_as_domain_error() -> None:
    with pytest.raises(DomainError) as exc_info:
        raise InvalidRegionError("XX")
    assert exc_info.value.code == INVALID_REGION


def test_all_codes_are_unique() -> None:
    codes = {
        INTERNAL_ERROR,
        INVALID_REGION,
        INVALID_LANGUAGE,
        INVALID_PAGE,
        YOUTUBE_API_KEY_MISSING,
        YOUTUBE_QUOTA_EXCEEDED,
        YOUTUBE_NETWORK_ERROR,
        YOUTUBE_PARSE_ERROR,
    }
    assert len(codes) == 8
