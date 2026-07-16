"""Shared pytest fixtures.

Phase 1: minimal config so `uv run pytest` runs (no tests yet, but
importing the package from conftest ensures the package itself is importable).

Phase 3+ adds: fake logger, fake clock, YouTube response fixture loader.
Phase 4+ will add: AsyncClient for FastAPI, mock repositories.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from fastapi.testclient import TestClient

from youtube_trending.main import create_app
from youtube_trending.ports.logger import Logger

if TYPE_CHECKING:
    from fastapi import FastAPI


FIXTURES_DIR = Path(__file__).parent / "fixtures"


# ── FastAPI ────────────────────────────────────────────────────────────────


@pytest.fixture
def app() -> FastAPI:
    """Build a fresh FastAPI app for tests."""
    return create_app()


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    """Synchronous test client for the FastAPI app."""
    return TestClient(app)


# ── Logger ─────────────────────────────────────────────────────────────────


@dataclass
class LogRecord:
    level: str
    message: str
    fields: dict[str, Any] = field(default_factory=dict)


class FakeLogger(Logger):
    """In-memory logger that captures every call. Used by unit tests."""

    def __init__(self) -> None:
        self.records: list[LogRecord] = []

    def debug(self, message: str, **fields: Any) -> None:
        self.records.append(LogRecord("debug", message, fields))

    def info(self, message: str, **fields: Any) -> None:
        self.records.append(LogRecord("info", message, fields))

    def warning(self, message: str, **fields: Any) -> None:
        self.records.append(LogRecord("warning", message, fields))

    def error(self, message: str, **fields: Any) -> None:
        self.records.append(LogRecord("error", message, fields))

    def by_level(self, level: str) -> list[LogRecord]:
        return [r for r in self.records if r.level == level]

    def clear(self) -> None:
        self.records.clear()


@pytest.fixture
def fake_logger() -> FakeLogger:
    return FakeLogger()


# ── YouTube response fixture ───────────────────────────────────────────────


@pytest.fixture
def youtube_trending_response() -> dict[str, Any]:
    """Load the captured YouTube `videos.list` response from disk."""
    path = FIXTURES_DIR / "youtube_trending_response.json"
    with path.open(encoding="utf-8") as f:
        result: dict[str, Any] = json.load(f)
        return result


@pytest.fixture
def youtube_trending_collector() -> Iterator[list[dict[str, Any]]]:
    """Helper: collects multiple YouTube response payloads for pagination tests."""
    payloads: list[dict[str, Any]] = []
    yield payloads
    # No teardown needed; the list is per-test.
