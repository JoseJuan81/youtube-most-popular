"""FastAPI application factory.

Phase 1: minimal app exposing only /api/v1/health.
Phase 4: full route registration, error handlers, middleware.
"""

from __future__ import annotations

from fastapi import FastAPI

from youtube_trending import __version__


def create_app() -> FastAPI:
    """Build the FastAPI application.

    Wires routes, error handlers, and startup/shutdown events.
    Returns a fully configured FastAPI instance.
    """
    app = FastAPI(
        title="YouTube Trending",
        version=__version__,
        description="Local viewer for YouTube trending videos, reordered by view count.",
        docs_url="/api/v1/docs",
        redoc_url="/api/v1/redoc",
        openapi_url="/api/v1/openapi.json",
    )

    @app.get("/api/v1/health", tags=["meta"])
    def health() -> dict[str, str]:
        """Liveness probe. Always returns ok if the process is up."""
        return {"status": "ok", "version": __version__}

    return app


app = create_app()
