"""Standard error envelope used by every error response.

PRD §9.4 specifies:
    { "error": { "code": "...", "message": "...", "details": {...} } }
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from youtube_trending.domain.errors import DomainError


class ErrorBody(BaseModel):
    """The body of a single error response."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(description="Stable snake-case identifier, e.g. YOUTUBE_QUOTA_EXCEEDED.")
    message: str = Field(description="Human-readable message. Safe to display in the UI.")
    details: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional structured context (page, region, etc.).",
    )


class ErrorEnvelope(BaseModel):
    """Top-level wrapper for every non-2xx response."""

    model_config = ConfigDict(extra="forbid")

    error: ErrorBody

    @classmethod
    def from_domain(cls, exc: DomainError) -> ErrorEnvelope:
        """Build an envelope from any domain error."""
        return cls(error=ErrorBody(code=exc.code, message=exc.message, details=exc.details))


__all__ = ["ErrorBody", "ErrorEnvelope"]
