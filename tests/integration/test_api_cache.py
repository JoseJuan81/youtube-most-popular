"""Integration tests for `POST /api/v1/cache/refresh`."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.integration.conftest import FakeVideoRepository


def test_refresh_returns_items_count_and_metadata(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.post("/api/v1/cache/refresh")
    assert response.status_code == 200
    body = response.json()
    assert body["items_refreshed"] == 3
    # No `region` query param ⇒ global (None), default language `es`.
    assert body["region"] is None
    assert body["language"] == "es"
    assert "fetched_at" in body
    # The repo received `None` as region.
    region, language, _ = fake_repo_from_app.calls[0]
    assert region is None
    assert language == "es"


def test_refresh_invalidates_cache(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    client.get("/api/v1/videos")
    assert len(fake_repo_from_app.calls) == 1
    response = client.post("/api/v1/cache/refresh")
    assert response.status_code == 200
    assert len(fake_repo_from_app.calls) == 2


def test_refresh_with_custom_region_language(
    client: TestClient, fake_repo_from_app: FakeVideoRepository
) -> None:
    response = client.post("/api/v1/cache/refresh?region=US&language=en")
    assert response.status_code == 200
    body = response.json()
    assert body["region"] == "US"
    assert body["language"] == "en"
    region, language, _ = fake_repo_from_app.calls[0]
    assert region == "US"
    assert language == "en"


def test_refresh_invalid_region_returns_400(client: TestClient) -> None:
    response = client.post("/api/v1/cache/refresh?region=ZZZ")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_REGION"
