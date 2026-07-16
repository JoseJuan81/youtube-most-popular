"""Unit tests for the system clock adapter."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from freezegun import freeze_time

from youtube_trending.adapters.clock.system_clock import SystemClock


def test_now_returns_utc_aware_datetime() -> None:
    clock = SystemClock()
    now = clock.now()
    assert isinstance(now, datetime)
    assert now.tzinfo is not None
    assert now.utcoffset() == timedelta(0)


def test_now_advances_with_time() -> None:
    clock = SystemClock()
    with freeze_time("2026-01-15 12:00:00", tz_offset=0):
        first = clock.now()
    with freeze_time("2026-01-15 12:00:30", tz_offset=0):
        second = clock.now()
    assert (second - first).total_seconds() == 30.0


def test_now_matches_frozen_time() -> None:
    clock = SystemClock()
    with freeze_time("2026-07-16 09:30:00", tz_offset=0):
        now = clock.now()
    expected = datetime(2026, 7, 16, 9, 30, 0, tzinfo=UTC)
    assert now == expected
