"""HTTP API layer — FastAPI routes, Pydantic schemas, error handlers, DI."""

from __future__ import annotations

from youtube_trending.api import deps, error_handlers, routes, schemas

__all__ = ["deps", "error_handlers", "routes", "schemas"]
