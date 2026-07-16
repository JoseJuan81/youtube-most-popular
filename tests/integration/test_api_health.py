"""Integration tests for `GET /api/v1/health`."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_returns_ok_with_version(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "version" in body
    assert body["uptime_seconds"] >= 0


def test_health_uptime_is_monotonic(client: TestClient) -> None:
    first = client.get("/api/v1/health").json()["uptime_seconds"]
    second = client.get("/api/v1/health").json()["uptime_seconds"]
    assert second >= first
