"""Integration tests for `GET /api/v1/videos/search` filters.

Split out of `test_api_search.py` to keep that file under the soft 400
LOC cap. The two filters live together because they share the same
`FakeVideoRepository.search_filter_calls` recorder and the same
`/api/v1/videos/search` route surface:

  * `published_after` / `published_before` (date filter, RFC 3339).
  * `video_duration` (any / short / medium / long).
  * `channel_id` (YouTube-native search-within-channel) + the
    companion `in_channel` post-fetch filter.

These three filters all narrow the upstream YouTube `search.list` call;
they differ from the sort/pagination/cache tests, which work on the
caller-side response shape.
"""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi.testclient import TestClient

from tests.integration.conftest import FakeVideoRepository


# ── date filter ──────────────────────────────────────────────────────────


def test_search_with_published_after_filter_forwards_to_repo(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.get(
        "/api/v1/videos/search?q=pilates&published_after=2025-01-01T00:00:00Z"
    )
    assert response.status_code == 200
    body = response.json()
    assert body["metadata"]["query"] == "pilates"
    # The repo was called once with published_after set.
    assert len(fake_repo_from_app.search_date_calls) == 1
    published_after, published_before = fake_repo_from_app.search_date_calls[0]
    assert published_after == datetime(2025, 1, 1, tzinfo=UTC)
    assert published_before is None


def test_search_with_published_before_filter_forwards_to_repo(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.get(
        "/api/v1/videos/search?q=pilates&published_before=2025-12-31T23:59:59Z"
    )
    assert response.status_code == 200
    published_after, published_before = fake_repo_from_app.search_date_calls[0]
    assert published_after is None
    assert published_before == datetime(2025, 12, 31, 23, 59, 59, tzinfo=UTC)


def test_search_with_both_date_filters_forwards_both_to_repo(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.get(
        "/api/v1/videos/search?q=pilates"
        "&published_after=2025-01-01T00:00:00Z"
        "&published_before=2025-06-30T23:59:59Z"
    )
    assert response.status_code == 200
    published_after, published_before = fake_repo_from_app.search_date_calls[0]
    assert published_after == datetime(2025, 1, 1, tzinfo=UTC)
    assert published_before == datetime(2025, 6, 30, 23, 59, 59, tzinfo=UTC)


def test_search_with_inverted_date_range_returns_invalid_date_range(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """`published_after > published_before` → 400 INVALID_DATE_RANGE."""
    response = client.get(
        "/api/v1/videos/search?q=pilates"
        "&published_after=2025-12-31T00:00:00Z"
        "&published_before=2025-01-01T00:00:00Z"
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_DATE_RANGE"
    # The repo was NOT called — validation rejects before the network layer.
    assert len(fake_repo_from_app.search_calls) == 0


def test_search_with_invalid_datetime_format_returns_invalid_date_range(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """A non-ISO datetime is rejected by FastAPI's `datetime` parser as 422."""
    response = client.get("/api/v1/videos/search?q=pilates&published_after=banana")
    assert response.status_code == 422


def test_search_date_filters_use_separate_cache_buckets(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """Identical query + region + language but different date filter must
    hit separate cache buckets (the dates participate in the cache key)."""
    client.get("/api/v1/videos/search?q=pilates&published_after=2025-01-01T00:00:00Z")
    client.get("/api/v1/videos/search?q=pilates&published_after=2025-06-01T00:00:00Z")
    assert len(fake_repo_from_app.search_calls) == 2


def test_search_without_date_filter_does_not_participate_in_date_cache_key(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """A query with no date filter shares a bucket with another call with
    no date filter — date params do not appear in the cache key when absent."""
    client.get("/api/v1/videos/search?q=pilates")
    client.get("/api/v1/videos/search?q=pilates")
    assert len(fake_repo_from_app.search_calls) == 1


# ── video_duration filter ────────────────────────────────────────────────


def test_search_video_duration_short_forwards_to_repo(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """`?video_duration=short` reaches the adapter as `video_duration='short'`."""
    response = client.get("/api/v1/videos/search?q=pilates&video_duration=short")
    assert response.status_code == 200
    assert len(fake_repo_from_app.search_filter_calls) == 1
    duration, channel = fake_repo_from_app.search_filter_calls[0]
    assert duration == "short"
    assert channel is None


def test_search_video_duration_medium_forwards_to_repo(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.get("/api/v1/videos/search?q=pilates&video_duration=medium")
    assert response.status_code == 200
    duration, _ = fake_repo_from_app.search_filter_calls[0]
    assert duration == "medium"


def test_search_video_duration_long_forwards_to_repo(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.get("/api/v1/videos/search?q=pilates&video_duration=long")
    assert response.status_code == 200
    duration, _ = fake_repo_from_app.search_filter_calls[0]
    assert duration == "long"


def test_search_video_duration_any_does_not_forward_duration(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """`?video_duration=any` (or omitted) means no upstream filter — the
    adapter receives `None`, not the string `"any"`."""
    response = client.get("/api/v1/videos/search?q=pilates&video_duration=any")
    assert response.status_code == 200
    duration, _ = fake_repo_from_app.search_filter_calls[0]
    assert duration is None


def test_search_video_duration_default_is_any(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """Omitting `video_duration` → default `"any"` → no filter forwarded."""
    response = client.get("/api/v1/videos/search?q=pilates")
    assert response.status_code == 200
    duration, _ = fake_repo_from_app.search_filter_calls[0]
    assert duration is None


def test_search_video_duration_invalid_value_rejected(client: TestClient) -> None:
    """Any fifth value (outside the Literal) is rejected by FastAPI as 422."""
    response = client.get("/api/v1/videos/search?q=pilates&video_duration=tiny")
    assert response.status_code == 422


def test_search_video_duration_uses_separate_cache_buckets(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """Two queries that differ only in `video_duration` hit distinct cache
    buckets — the duration participates in the cache key."""
    client.get("/api/v1/videos/search?q=pilates&video_duration=short")
    client.get("/api/v1/videos/search?q=pilates&video_duration=long")
    assert len(fake_repo_from_app.search_calls) == 2


# ── channel_id (YouTube-native search-within-channel) ─────────────────────


def test_search_channel_id_forwards_to_repo(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """`?channel_id=UC...` is forwarded as the upstream `channelId` filter,
    NOT as the post-fetch `in_channel` filter — the fake repo sees it on
    `search_filter_calls[0][1]`."""
    from tests.integration.conftest import SAMPLE_CHANNEL_IDS

    target = SAMPLE_CHANNEL_IDS["vid_a"]
    response = client.get(f"/api/v1/videos/search?q=pilates&channel_id={target}")
    assert response.status_code == 200
    assert len(fake_repo_from_app.search_filter_calls) == 1
    duration, channel = fake_repo_from_app.search_filter_calls[0]
    assert duration is None
    assert channel == target


def test_search_channel_id_invalid_rejected_with_invalid_channel(
    client: TestClient,
) -> None:
    """A non-`UC` channel id fails the existing `parse_channel_id` shape
    check and is rejected as `INVALID_CHANNEL` — re-uses the existing
    error code rather than introducing a new one."""
    response = client.get("/api/v1/videos/search?q=pilates&channel_id=not-uc")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_CHANNEL"


def test_search_channel_id_uses_separate_cache_bucket_from_in_channel(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    """The two channel filters target distinct cache buckets because they
    answer different questions. Only `channel_id` triggers a real fetch."""
    from tests.integration.conftest import SAMPLE_CHANNEL_IDS

    target = SAMPLE_CHANNEL_IDS["vid_a"]
    # First call: no filters → one upstream fetch.
    client.get("/api/v1/videos/search?q=pilates")
    # Second call: post-fetch `in_channel` filter → same cache bucket, no
    # new fetch (just narrows the cached result set).
    client.get(f"/api/v1/videos/search?q=pilates&in_channel={target}")
    # Third call: YouTube-native `channel_id` filter → DIFFERENT cache
    # bucket, second upstream fetch.
    client.get(f"/api/v1/videos/search?q=pilates&channel_id={target}")
    assert len(fake_repo_from_app.search_calls) == 2
