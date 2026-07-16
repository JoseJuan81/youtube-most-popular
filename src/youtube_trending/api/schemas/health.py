"""Health endpoint response."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    """PRD §RF-08 / §9.3.

    Returned by `GET /api/v1/health`. Always 200 unless the process is down.
    """

    model_config = ConfigDict(extra="forbid")

    status: str = Field(description="'ok' if the process is up.")
    version: str = Field(description="Application version (from package metadata).")
    uptime_seconds: float = Field(description="Seconds since the server started.")


__all__ = ["HealthResponse"]
