"""Shared pytest fixtures.

Phase 1: minimal config so `uv run pytest` runs (no tests yet, but
importing the package from conftest ensures the package itself is importable).

Phase 4+ will add: AsyncClient for FastAPI, mock repositories, fake clocks,
fake loggers, YouTube response fixtures.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from fastapi.testclient import TestClient

from youtube_trending.main import create_app

if TYPE_CHECKING:
    from fastapi import FastAPI


@pytest.fixture
def app() -> FastAPI:
    """Build a fresh FastAPI app for tests."""
    return create_app()


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    """Synchronous test client for the FastAPI app."""
    return TestClient(app)
